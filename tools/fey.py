"""The game's "FEY" compression: b"FEY" + type (1 = byte-pair, 2 = LZSS) + u32 size + data.

decompress() handles both; the game's loader (80037740) accepts either type for any block. compress_pairs() writes type 1,
compress() type 2.
"""
import struct
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

MAX_DEPTH = 16  # of nested pairs; the game unpacks them on a small stack
STEP, SPLITS = 512, (1, 2, 3, 4, 5, 6, 8, 10, 14, 20, 32, 62)  # compress_tight's block ends; up to 32 KB, as in the game


def decompress(b, pos=0):
    """(data, end offset of the block)"""
    if b[pos:pos + 3] != b"FEY" or b[pos + 3] not in (1, 2):
        raise ValueError(f"no FEY block at {pos:#x}")
    size = struct.unpack_from("<I", b, pos + 4)[0]
    return (_pairs if b[pos + 3] == 1 else _lzss)(b, pos + 8, size)


def _pairs(b, p, size):
    out = bytearray()
    while len(out) < size:
        left, right = list(range(256)), [0] * 256
        i, n = 0, b[p]
        p += 1
        while True:
            if n >= 0x80:
                i += n - 0x7F
                n = 0
            if i == 256:
                break
            for _ in range(n + 1):
                left[i] = b[p]
                p += 1
                if left[i] != i:
                    right[i] = b[p]
                    p += 1
                i += 1
            if i == 256:
                break
            n = b[p]
            p += 1
        end = p + 2 + (b[p] << 8 | b[p + 1])
        p += 2
        full = {}

        def expand(c):
            if c not in full:
                full[c] = bytes((c,)) if left[c] == c else expand(left[c]) + expand(right[c])
            return full[c]
        out += b"".join(map(expand, b[p:end]))
        p = end
    if len(out) != size:
        raise ValueError(f"size {len(out)}, header says {size}")
    return bytes(out), p


def _lzss(b, p, size):
    out = bytearray(0x1000)     # the empty 4 KB window, then the data; the game's window starts to fill at 0xFEE
    end = size + 0x1000
    while True:
        flags = b[p]
        p += 1
        for bit in range(8):
            if flags >> bit & 1:
                out.append(b[p])
                p += 1
            else:
                src, n = b[p] | (b[p + 1] & 0xF0) << 4, (b[p + 1] & 15) + 3
                p += 2
                back = (0xFEE + len(out) - src) & 0xFFF or 0x1000
                at = len(out) - back
                if back >= n:
                    out += out[at:at + n]
                else:
                    out += (out[at:] * n)[:n]
            if len(out) >= end:
                return bytes(out[0x1000:end]), p


def _pair_block(block):
    """one self-contained block: pair table, u16 big-endian size, codes; or None if it uses every byte value"""
    left, right, depth = list(range(256)), [0] * 256, [0] * 256
    free = sorted(set(range(256)) - set(block))
    while free:
        # non-overlapping counts: "aaaa" holds two pairs aa, not three
        pairs = Counter(zip(block, block[1:]))
        for (a, b), n in pairs.most_common(8):
            if a == b:
                pairs[a, b] = block.count(bytes((a, b)))
        pairs = [(n, p) for p, n in pairs.most_common(8) if max(depth[p[0]], depth[p[1]]) < MAX_DEPTH]
        if not pairs or max(pairs)[0] < 4:  # a table entry costs up to three bytes
            break
        (a, b), c = max(pairs)[1], free.pop()
        left[c], right[c], depth[c] = a, b, max(depth[a], depth[b]) + 1
        block = block.replace(bytes((a, b)), bytes((c,)))
    if not free and len(set(block)) == 256 and left == list(range(256)):
        return None
    out, c = bytearray(), 0
    while c < 256:
        n = 0
        if left[c] == c:
            while n < 128 and c < 256 and left[c] == c:
                n, c = n + 1, c + 1
            out.append(n + 127)
            if c == 256:
                break
            n = 1
        else:
            while n < 128 and c + n < 256 and left[c + n] != c + n:
                n += 1
            out.append(n - 1)
        for _ in range(n):
            out.append(left[c])
            if left[c] != c:
                out.append(right[c])
            c += 1
    return bytes(out) + struct.pack(">H", len(block)) + block


def compress_pairs(data):
    """type 1, the game's own choice for nearly every picture and a fifth smaller than compress()"""
    out, i = bytearray(b"FEY\x01" + struct.pack("<I", len(data))), 0
    while i < len(data):
        tries = []
        for size in (1500, 3000, 5000, 8000, 14000):
            block = data[i:i + size]
            packed = _pair_block(block)
            if packed:
                tries.append((len(packed) / len(block), -len(block), packed))
            if len(block) < size:
                break
        _, used, packed = min(tries)
        out += packed
        i -= used
    return bytes(out)


def compress_tight(data):
    """type 1 with the best split into blocks: 3-8% smaller than the game's own files, 40 CPU seconds for 111 KB"""
    starts = range(0, len(data), STEP)
    ends = {i: sorted({min(i + n * STEP, len(data)) for n in SPLITS}) for i in starts}
    jobs = [(i, j) for i in starts for j in ends[i]]
    with ProcessPoolExecutor() as pool:
        packed = dict(zip(jobs, pool.map(_pair_block, [data[i:j] for i, j in jobs], chunksize=16)))
    best = {len(data): (0, len(data))}  # (packed size of data[i:], end of its first block)
    for i in reversed(starts):
        best[i] = min((len(packed[i, j]) + best[j][0], j) for j in ends[i] if packed[i, j])
    out, i = bytearray(b"FEY\x01" + struct.pack("<I", len(data))), 0
    while i < len(data):
        j = best[i][1]
        out += packed[i, j]
        i = j
    return bytes(out)


def compress(data):
    out = bytearray(b"FEY\x02" + struct.pack("<I", len(data)))
    heads, i = {}, 0
    while i < len(data):
        at, flags = len(out), 0
        out.append(0)
        for bit in range(8):
            if i >= len(data):
                break
            best, src = 0, 0
            for j in reversed(heads.get(data[i:i + 3], [])[-64:]):
                if i - j > 0xFFF - 18:
                    break
                n = 3
                while n < 18 and i + n < len(data) and data[j + n] == data[i + n]:
                    n += 1
                if n > best:
                    best, src = n, j
                    if n == 18:
                        break
            if best >= 3:
                s = (src + 0xFEE) & 0xFFF
                out += bytes((s & 0xFF, s >> 4 & 0xF0 | best - 3))
            else:
                flags |= 1 << bit
                out.append(data[i])
                best = 1
            for k in range(i, i + best):
                heads.setdefault(data[k:k + 3], []).append(k)
            i += best
        out[at] = flags
    return bytes(out)
