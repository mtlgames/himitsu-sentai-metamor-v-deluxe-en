"""The game's "FEY" compression: b"FEY" + type (1 = byte-pair, 2 = LZSS) + u32 size + data.

decompress() handles both; compress() writes type 2, which the game's loader (80037740) accepts for any block.
"""
import struct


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
        stack = []
        while stack or p < end:
            if stack:
                c = stack.pop()
            else:
                c = b[p]
                p += 1
            if left[c] == c:
                out.append(c)
            else:
                stack += (right[c], left[c])
    if len(out) != size:
        raise ValueError(f"size {len(out)}, header says {size}")
    return bytes(out), p


def _lzss(b, p, size):
    ring, r, out = bytearray(0x1000), 0xFEE, bytearray()
    while True:
        flags = b[p]
        p += 1
        for bit in range(8):
            if flags >> bit & 1:
                run = b[p:p + 1]
                p += 1
                src = None
            else:
                src, n = b[p] | (b[p + 1] & 0xF0) << 4, (b[p + 1] & 15) + 3
                p += 2
            for k in range(1 if src is None else n):
                c = run[0] if src is None else ring[(src + k) & 0xFFF]
                out.append(c)
                ring[r] = c
                r = (r + 1) & 0xFFF
                if len(out) == size:
                    return bytes(out), p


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
