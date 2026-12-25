"""Put changed pictures back into STR.D files, BG.D and B.D, and the marker pictures of build.py --marker.

A source is the part of a script/graphics id before its line number: STR2000@3c0f3 = FEY block at 0x3C0F3 of STR.D file
2000, STR102 = the 120x16 plate block of scene 102, STR2002 = the whole raw file, BG85 = BG.D slot 85, BD@8e00 = B.D block.
Layouts: docs/re/graphics.md.

    python -X utf8 tools/gfx.py [OUT]     the Japanese pictures as OUT/SOURCE.png (work/gfx/ja)
The build puts every work/gfx/en/SOURCE.png (tools/letter.py draws them) in place of its picture (english()): same size, any
colours, each changed pixel gets the nearest colour the picture has.
"""
import hashlib
import os
import re
import struct
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import fey  # noqa: E402
import gfxdump  # noqa: E402
import subfont  # noqa: E402
import transcript  # noqa: E402

CLEAR = (255, 0, 255)  # how a see-through pixel looks in the PNGs, and what to paint where there should be nothing
PLATE = 120 * 16
SLOT = 0x10000  # BG.D
# pixels a row, by file or by source; the other raw files are 256, the other blocks are guessed
WIDTH = {2000: 160, 2005: 152, 9999: 128, 3001: 256, "STR2000@e100": 256, "STR2000@fff0": 256, "STR2000@4193d": 144,
         **dict.fromkeys(range(1001, 1008), 216), **dict.fromkeys(range(1011, 1018), 176), **dict.fromkeys(range(3010, 3014), 224)}
BD_LABELS = 176  # B.D blocks: 256 a row, then attack names 176 wide from byte 95 x 256 (block 0x600) or 350 x 256


PREVIEWS = {f"STR{n}" for n in (213, 315, 416, 515, 722)}  # the same picture as STR116, which has the row


# files of several pictures, 3001 read off video memory: {file: (depth, {name: [(first byte, width, rows), side by side ..]})}
SHEETS = {3001: (8, {"a": [(0, 180, 256)], "b": [(59904, 70, 240)], "c": [(76704, 256, 256)], "d": [(142240, 256, 256)],
                     "e": [(207776, 256, 256)], "f": [(273312, 256, 256)],
                     "g": [(338848, 60, 240), (353248, 60, 240), (367648, 60, 240), (382048, 70, 240)],
                     "h": [(398848, 256, 256)], "i": [(464384, 152, 112)]}),
          8000: (4, {"a": [(32, 256, 256)], "b": [(32800, 208, 96)]}),
          9999: (15, {"a": [(0, 64, 24)], "b": [(7168, 64, 40)]})}


def pictures():
    """sources() as the names of PNGs"""
    names = {s: [f"{s}@{k}" for k in SHEETS[fid_of(s)][1]] if s[:3] == "STR" and fid_of(s) in SHEETS else [s] for s in sources() if s != "MET"}
    return sorted({n for v in names.values() for n in v} - PREVIEWS | {"BD@600t", "STR2000@fff0"})  # t: 信頼; fff0: HUD names


def sources():
    return sorted(PREVIEWS | {r["id"].rsplit("_", 1)[0] for p in (discdata.ROOT / "script/graphics").glob("*.tsv")
                              for r in transcript.read(p)})


def packed(data, pack):
    """pack(data), kept in work/cache between builds: a large block takes seconds"""
    code = Path(fey.__file__).read_bytes() + pack.__name__.encode()
    path = discdata.ROOT / "work/cache" / hashlib.sha1(code + data).hexdigest()
    if path.exists():
        return path.read_bytes()
    out = pack(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}")
    tmp.write_bytes(out)
    os.replace(tmp, path)
    return out


def table_spec(fid):
    """(table offset, entries, data base, RAM budget) for files whose FEY blocks are indexed by an offset table."""
    if fid == 2000:
        return 0xE000, 64, 0xE100, 0x50000
    if isinstance(fid, int) and 101 <= fid <= 799:
        return 0x2000, 128, 0x2800, 0xA6000
    return None


def replace(b, at, data, fid=None):
    """file b with the FEY block at `at` holding `data` instead; grows indexed files and updates their offset table"""
    old, end = fey.decompress(b, at)
    if len(data) != len(old):
        raise ValueError(f"block {at:#x}: {len(data)} bytes, was {len(old)}")
    new = packed(data, fey.compress_pairs)
    if len(new) > end - at:
        new = packed(data, fey.compress_tight)
    if len(new) <= end - at:
        return b[:at] + new + bytes(end - at - len(new)) + b[end:]
    spec = table_spec(fid)
    if spec is None:
        raise ValueError(f"block {at:#x}: packs to {len(new)}, place for {end - at}")
    tbl_off, count, base, limit = spec
    entries = list(struct.unpack_from(f"<{count}I", b, tbl_off))
    n = next((i for i in range(1, count) if entries[i] == 0), count)
    if any(entries[n:]):
        raise ValueError(f"file {fid}: unexpected non-zero entry after {n}")
    if not any(at in (base + o, base + o + 0x200) for o in entries[:n]):
        raise ValueError(f"file {fid}: block {at:#x} is not in its offset table")
    last_off = base + entries[n - 1]
    last_blk = last_off if b[last_off:last_off + 3] == b"FEY" else last_off + 0x200
    _, last_end = fey.decompress(b, last_blk)
    if any(b[last_end:]):
        raise ValueError(f"file {fid}: non-zero data after last block at {last_end:#x}")
    delta = len(new) - (end - at)
    for i in range(n):
        if base + entries[i] >= end:
            entries[i] += delta
    out = bytearray(b[:at] + new + b[end:])
    struct.pack_into(f"<{count}I", out, tbl_off, *entries)
    trim = min(delta, len(b) - last_end)
    if trim:
        del out[len(out) - trim:]
    out += bytes(-len(out) % 2048)
    if len(out) > limit:
        raise ValueError(f"file {fid}: grew to {len(out):#x}, RAM limit {limit:#x}")
    return bytes(out)


def label(img, text, ink, paper, step=24):
    """text over every 24th row of a 2-D image, each with its row number, to show which part lands where"""
    h, w = img.shape
    for y in range(0, max(h - subfont.ROWS, 0) + 1, step):
        line, x = f"{text}:{y}", 1
        n = min(subfont.width(line), w)
        box = img[y:y + subfont.ROWS, :n]
        box[:] = paper
        for c in line:
            adv, g = subfont.glyphs()[c]
            part = box[:, x - 1:x - 1 + subfont.CELL]
            part[g[:part.shape[0], :part.shape[1]] == 3] = ink
            x += adv


def two_inks(v):
    """the commonest value, and the commonest one far from it (palettes run in shades, so far means another colour)"""
    values, counts = np.unique(v, return_counts=True)
    order = values[np.argsort(-counts)]
    paper = order[0] or (order[1] if len(order) > 1 else 1)  # 0 is see-through
    far = [x for x in order if x and abs(int(x) - int(paper)) > 40]
    return (far or [int(paper) ^ 0x55])[0], paper


def mark8(data, name, width, start=0, rows=None):
    v = np.frombuffer(data, np.uint8).copy()
    part = v[start:]
    rows = rows or len(part) // width
    img = part[:rows * width].reshape(-1, width)
    label(img, name, *two_inks(img), 16 if width in (72, 224) else 24)
    return v.tobytes()


def mark15(data, name, width):
    v = np.frombuffer(data, "<u2").copy()
    img = v[:len(v) // width * width].reshape(-1, width)
    label(img, name, 0xFFFF, 0x8000)
    return v.tobytes()


def mark4(data, name, width):
    b = np.frombuffer(data, np.uint8)
    v = np.stack([b & 15, b >> 4], 1).reshape(-1).copy()
    img = v[64:][:len(v[64:]) // width * width].reshape(-1, width)  # the palette comes first
    label(img, name, 1, 2)
    return (v[::2] | v[1::2] << 4).astype(np.uint8).tobytes()


unpack = lru_cache(256)(fey.decompress)  # (file bytes, offset) -> (data, end)


@dataclass
class Piece:
    """a rectangle of pixels in one file: `at` = its FEY block or None, `start` = first byte in the unpacked data"""
    file: object        # STR.D file id, "BG" or "BD"
    at: int | None
    start: int
    width: int
    rows: int
    stride: int = 0     # pixels from one row to the next, if not `width`


@dataclass
class Picture:
    source: str
    depth: int          # 15 = direct colour, else bits an index
    img: np.ndarray     # rows x width of colours or indexes, the pieces side by side
    pieces: list
    pal: np.ndarray | None  # colour of each index, None = not known: shown as grey, index = brightness


def pieces(source, files, bd):
    """(depth, [Piece ..])"""
    name, _, at = source.partition("@")
    if name.startswith("BG"):
        n = int(name[2:])
        if n < 85:
            return 8, [Piece("BG", None, (n - 1) * SLOT, 256, 256)]
        n -= (n - 85) % 3
        if n in (106, 109):
            return 8, [Piece("BG", None, (n - 1) * SLOT, 256, 240), Piece("BG", None, n * SLOT, 64, 240, 256)]
        # the last slot holds rows of 64 pixels, or the left half of rows of 128
        half = any(original()[1][(n + 1) * SLOT + 0x7800:(n + 2) * SLOT])
        return 15, [Piece("BG", None, (n - 1 + i) * SLOT, 128, 240) for i in (0, 1)] + [
            Piece("BG", None, (n + 1) * SLOT, 64, 240, 128 if half else 0)]
    if name == "BD":
        p = int(at.rstrip("t"), 16)
        if at.endswith("t"):
            return 8, [Piece("BD", p, 0, 170, 134)]
        start, rows = (22816, 266) if p == 0x600 else (90112, 120)
        return 8, [Piece("BD", p, start, BD_LABELS, rows)]
    fid = fid_of(source)
    b = files[fid]
    if fid in SHEETS:
        depth, sheets = SHEETS[fid]
        return depth, [Piece(fid, 0 if b[:3] == b"FEY" else None, start, w, rows) for start, w, rows in sheets[at]]
    if 4000 <= fid < 5000 or fid == 5001:
        return 15, [Piece(fid + i, None, 0, w, 240) for i, w in enumerate((128, 128, 64))]
    if fid == 5004:
        rows = min(len(files[fid + i]) // 2 // w for i, w in enumerate((128, 104)))
        return 15, [Piece(fid + i, None, 0, w, rows) for i, w in enumerate((128, 104))]
    if 6001 <= fid <= 6036:
        return 8, [Piece(fid, None, 0, 256, 240), Piece(fid, None, 256 * 240, 64, 240)]
    if not at and fid < 1000:
        for p, d in gfxdump.blocks(b):
            if len(d) == 264 * 50 * 2:
                return 15, [Piece(fid, p, 0, 264, 50)]
        p = next(m.start() for m in re.finditer(b"FEY[\x01\x02]" + re.escape(PLATE.to_bytes(4, "little")), b))
    elif at or b[:3] == b"FEY":
        p = int(at or "0", 16)
    else:
        w = WIDTH.get(fid, 256)
        return 8, [Piece(fid, None, 0, w, len(b) // w)]
    data, _ = fey.decompress(b, p)
    w = 120 if len(data) == PLATE else (credit_width(data) if fid == 6999 else
                                        WIDTH.get(source) or WIDTH.get(fid) or gfxdump.guess_width(data))
    return 8, [Piece(fid, p, 0, w, len(data) // w)]


def palette(source, files, bd):
    """256 colours as bytes, None if not known. Places found with tools/debug/findpal.py."""
    name, _, at = source.partition("@")
    fid, off = 2000, None
    if name == "BD" or re.fullmatch(r"STR101\d", source):
        return bd[0x200:0x400]
    if name.startswith("BG"):
        n = int(name[2:])
        off = 0x3400 + (n - 1) * 512 if n < 85 else 0xDC00 + (n - 106) // 3 * 512
    elif re.match(r"STR3\d\d\d", source):
        if at == "i":
            return files[2000][0x2400:0x2600]
        start = 58368 if at in ("", "a", "b") else 59392 if at in "de" else 57856 if at == "f" else 58880
        return fey.decompress(files[3001], 0)[0][start:start + 512]
    elif at and fid_of(source) < 1000:
        b, fid = files[fid_of(source)], fid_of(source)
        off = next(q for q in sorted((q for q, _ in gfxdump.blocks(b) if q <= int(at, 16)), reverse=True)
                   if gfxdump.looks_like_palette(b[max(0, q - 512):q])) - 512
    elif re.match(r"STR60\d\d$", source):          # the guests' stills 6034-6036 come after the cast's, before the staff's
        n = fid_of(source)
        fid, off = 6000, (n - 6001 if n < 6011 else n - 6024 if n > 6033 else n - 5998) * 512
    elif name == "STR6999":      # after those of 6001-6036
        fid, off = 6000, (36 + [p for p, _ in gfxdump.blocks(files[6999])].index(int(at, 16))) * 512
    else:
        off = {"STR2002": 0x2200, "STR2003": 0x2400, "STR2005": 0x2400}.get(name, 0)
        if name == "STR2000" and at != "e100":
            off = 0x200 if at == "fff0" else 0x2600 if at == "4193d" else 0x1E00
    return None if off is None else files[fid][off:off + 512]


def fid_of(source):
    return int(source[3:].partition("@")[0])


def credit_width(data):
    """credits blocks are 90 to 256 wide: the width at which neighbouring rows agree best"""
    v = np.frombuffer(data, np.uint8)
    return min((w for w in range(90, 257, 2) if len(v) % w == 0), key=lambda w: (v[w:] != v[:-w]).mean())


def pixels(piece, depth, files, bg, bd):
    b = {"BG": bg, "BD": bd}.get(piece.file) or files[piece.file]
    data = b if piece.at is None else unpack(b, piece.at)[0]
    if depth == 15:
        stride = piece.stride or piece.width
        n = piece.rows * stride
        return np.frombuffer(data, "<u2", n, piece.start).reshape(piece.rows, stride)[:, :piece.width]
    if depth == 4:
        v = np.frombuffer(data, np.uint8, piece.rows * piece.width // 2, piece.start)
        return np.stack([v & 15, v >> 4], 1).reshape(piece.rows, piece.width)
    stride = piece.stride or piece.width
    return np.frombuffer(data, np.uint8, piece.rows * stride, piece.start).reshape(piece.rows, stride)[:, :piece.width]


@lru_cache(1)
def original():
    """({file id: bytes} of both discs, BG.D, B.D)"""
    return (discdata.str_files(2) | discdata.str_files(1), *((discdata.tree(1) / n).read_bytes() for n in ("BG.D", "B.D")))


def picture(source):
    """the Japanese picture of one of pictures()"""
    files, bg, bd = original()
    depth, parts = pieces(source, files, bd)
    img = np.concatenate([pixels(p, depth, files, bg, bd) for p in parts], 1)
    raw = {4: files[8000][:32], 15: None}.get(depth, 0)
    raw = palette(source, files, bd) if raw == 0 else raw
    colours = None
    if raw:
        colours = gfxdump.rgb15(raw)
        colours[np.frombuffer(raw, "<u2") == 0] = CLEAR
    return Picture(source, depth, img, parts, colours)


def to_rgb(pic):
    if pic.depth == 15:
        return gfxdump.rgb15(pic.img.astype("<u2").tobytes()).reshape(*pic.img.shape, 3)
    return (gfxdump.GREY if pic.pal is None else pic.pal)[pic.img]


def from_rgb(pic, rgb):
    """native pixels of an English picture: whatever still has the Japanese picture's colour keeps its value"""
    if rgb.shape != (*pic.img.shape, 3):
        raise ValueError(f"{pic.source}: {rgb.shape[1]}x{rgb.shape[0]}, must be {pic.img.shape[1]}x{pic.img.shape[0]}")
    new, changed = pic.img.copy(), (rgb != to_rgb(pic)).any(-1)
    want = rgb[changed].astype(int)
    if pic.depth == 15:
        r, g, b = ((want + 4) * 31 // 255).clip(0, 31).T
        black = 0 if (pic.img == 0).sum() > (pic.img == 0x8000).sum() else 0x8000  # 0 is see-through
        new[changed] = (r | g << 5 | b << 10) | 0x8000 & int(np.median(pic.img)) | (r | g | b == 0) * black
        return new
    pal = (gfxdump.GREY if pic.pal is None else pic.pal).astype(int)
    used = np.unique(pic.img)                    # only indexes the picture uses already: others may be animated or unset
    clear = (pal[used] == CLEAR).all(1)
    colours, back = np.unique(want, axis=0, return_inverse=True)
    near = [used[(((pal[used] - c) ** 2).sum(1) + (clear & (c != CLEAR).any()) * (1 << 20)).argmin()] for c in colours]
    new[changed] = np.array(near, new.dtype)[back.reshape(-1)] if len(colours) else 0
    return new


def english(files, bg, bd):
    """({changed file id: bytes}, BG.D, B.D) with every picture of work/gfx/en/ in place of the Japanese one"""
    out, bg, fey_jobs = {}, bytearray(bg), {}
    for path in sorted((discdata.ROOT / "work/gfx/en").glob("*.png")):
        pic = picture(path.stem)
        new = from_rgb(pic, np.asarray(Image.open(path).convert("RGB")))
        targets = [pic.pieces]
        if path.stem == "STR116":
            targets += [pieces(s, files, bd)[1] for s in sorted(PREVIEWS)]
        for parts in targets:
            x = 0
            for p in parts:
                v, x = new[:, x:x + p.width], x + p.width
                if pic.depth == 4:
                    v = v.reshape(-1, 2)
                    v = v[:, 0] | v[:, 1] << 4
                raw = v.astype("<u2" if pic.depth == 15 else np.uint8).tobytes()
                if p.stride:
                    n = len(raw) // p.rows           # bytes a row
                    for y in range(p.rows):
                        o = p.start + y * p.stride * n // p.width
                        bg[o:o + n] = raw[y * n:(y + 1) * n]
                    continue
                if p.file == "BG":
                    bg[p.start:p.start + len(raw)] = raw
                    continue
                if p.at is None:
                    b = bd if p.file == "BD" else out.get(p.file, files.get(p.file))
                    b = b[:p.start] + raw + b[p.start + len(raw):]
                    if p.file == "BD":
                        bd = b
                    else:
                        out[p.file] = b
                else:
                    src = bd if p.file == "BD" else files[p.file]
                    old, _ = fey.decompress(src, p.at)
                    # a plate can be in its scene more than once; resolve twins on the original file before any shifts
                    twins = [q for q, d in gfxdump.blocks(src) if d == old] if len(old) == PLATE else [p.at]
                    for q in twins:
                        fey_jobs.setdefault((p.file, q), []).append((p.start, raw))
    # descending offset order per file: growing a later FEY block never shifts an earlier block's original offset
    for (fid, q), patches in sorted(fey_jobs.items(), key=lambda item: (str(item[0][0]), -item[0][1])):
        b = bd if fid == "BD" else out.get(fid, files[fid])
        old, _ = fey.decompress(b, q)
        data = bytearray(old)
        for start, raw in patches:
            data[start:start + len(raw)] = raw
        b = replace(b, q, bytes(data), fid)
        if fid == "BD":
            bd = b
        else:
            out[fid] = b
    return out, bytes(bg), bd


def dump(out):
    """the Japanese pictures as PNGs named by source, the base to draw the English on"""
    Path(out).mkdir(parents=True, exist_ok=True)
    for s in pictures():
        Image.fromarray(to_rgb(picture(s)).astype(np.uint8)).save(Path(out) / f"{s}.png")


def marker(files, bg, bd):
    """({changed file id: bytes}, BG.D, B.D) with every surveyed picture showing its own source name"""
    out, bg, blocked = {}, bytearray(bg), []
    for s in sources():
        name, _, at = s.partition("@")
        if name == "MET":
            continue
        if name.startswith("BG"):
            n = int(name[2:])
            off, wide = (n - 1) * SLOT, n > 84 and n not in (106, 109)
            old = bytes(bg[off:off + SLOT])
            bg[off:off + SLOT] = (mark15(old, s, 128) if wide else mark8(old, s, 256))
            continue
        if name == "BD":
            b, fid = bd, None
        else:
            fid = int(name[3:])
            b = out.get(fid, files.get(fid))
        if b is None:                       # a file of the other disc
            continue
        text = s.replace("STR", "")
        if not at and fid < 1000:
            hits = [m.start() for m in re.finditer(b"FEY[\x01\x02]" + re.escape(PLATE.to_bytes(4, "little")), b)]
            if not hits:                    # the preview heading: 264x50, 15-bit
                hits = [p for p, d in gfxdump.blocks(b) if len(d) == 264 * 50 * 2]
        elif at or b[:3] == b"FEY":
            hits = [int(at or "0", 16)]
        else:
            hits = []
            wide = 4000 <= fid < 6000
            b = (mark4(b, text, 256) if fid == 8000 else mark15(b, text, 128) if wide
                 else mark8(b, text, WIDTH.get(fid, 256)))
        for p in hits:
            data, _ = fey.decompress(b, p)
            width = 120 if len(data) == PLATE else WIDTH.get(s) or WIDTH.get(fid) or gfxdump.guess_width(data)
            start, end = 0, len(data)
            if fid is None:
                width, first, rows = (BD_LABELS, 95, 240) if p == 0x600 else (BD_LABELS, 350, 84)
                start = first * 256
                end = start + rows * width
            preview = len(data) == 264 * 50 * 2

            def mark(d):
                return mark15(d, text, 264) if preview else mark8(d, text, width, start, (end - start) // width)
            try:
                b = replace(b, p, mark(data))
            except ValueError:              # the picture under the label leaves no room: plain paper instead
                flat = 0 if preview else int(two_inks(np.frombuffer(data[start:end], np.uint8))[1])
                try:
                    b = replace(b, p, mark(data[:start] + bytes([flat]) * (end - start) + data[end:]))
                except ValueError as e:
                    blocked.append(f"{s}: {e}")
        if name == "BD":
            bd = b
        else:
            out[fid] = b
    if blocked:
        raise ValueError("\n".join(blocked))
    return out, bytes(bg), bd


if __name__ == "__main__":
    dump(sys.argv[1] if len(sys.argv) > 1 else discdata.ROOT / "work/gfx/ja")
