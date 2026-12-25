"""Put changed pictures back into STR.D files, BG.D and B.D, and the marker pictures of build.py --marker.

A source is the part of a script/graphics id before its line number: STR2000@3c0f3 = FEY block at 0x3C0F3 of STR.D file
2000, STR102 = the 120x16 plate block of scene 102, STR2002 = the whole raw file, BG85 = BG.D slot 85, BD@8e00 = B.D block.
Layouts: docs/re/graphics.md.
"""
import hashlib
import os
import re
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import fey  # noqa: E402
import gfxdump  # noqa: E402
import subfont  # noqa: E402
import transcript  # noqa: E402

PLATE = 120 * 16
SLOT = 0x10000  # BG.D
# pixels a row, by file or by source; the other raw files are 256, the other blocks are guessed
WIDTH = {2000: 160, 2005: 152, 9999: 128, 3001: 256, "STR2000@e100": 256, "STR2000@4193d": 144,
         **dict.fromkeys(range(1001, 1008), 72), **dict.fromkeys(range(1011, 1018), 176), **dict.fromkeys(range(3010, 3014), 224)}
BD_LABELS = 176  # B.D blocks: 256 a row, then attack names 176 wide from byte 95 x 256 (block 0x600) or 350 x 256


PREVIEWS = {f"STR{n}" for n in (213, 315, 416, 515, 722)}  # the same picture as STR116, which has the row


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


def replace(b, at, data):
    """file b with the FEY block at `at` holding `data` instead; the block must not outgrow its place"""
    old, end = fey.decompress(b, at)
    if len(data) != len(old):
        raise ValueError(f"block {at:#x}: {len(data)} bytes, was {len(old)}")
    new = packed(data, fey.compress_pairs)
    if len(new) > end - at:
        new = packed(data, fey.compress_tight)
    if len(new) > end - at:
        raise ValueError(f"block {at:#x}: packs to {len(new)}, place for {end - at}")
    return b[:at] + new + bytes(end - at - len(new)) + b[end:]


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
