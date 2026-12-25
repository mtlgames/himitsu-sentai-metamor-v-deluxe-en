"""The subtitle font: fonts/fusion-pixel-12px-latin.bdf with a black outline and a shadow baked in.

    python -X utf8 tools/subfont.py --write BDF     cut the full BDF down to the characters used (once)
    python -X utf8 tools/subfont.py --sheet OUT.png every glyph, zoomed
A pixel is 0 (clear), 1 (outline) or 3 (letter): neighbouring glyphs are OR-ed together and the letter wins.
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BDF = ROOT / "fonts/fusion-pixel-12px-latin.bdf"
CHARS = "".join(map(chr, range(0x20, 0x7F))) + "éñ♪…"  # code in the game = 0x20 + position
ROWS, CELL = 15, 16  # rows kept per glyph; widest cell in pixels
BASELINE = 11        # row of the baseline: 9 px capitals + outline above, 3 px descenders + outline + shadow below
EDGE = 1             # outline columns left of the letter


def parse(text):
    """{code point: (advance, x offset, rows of bits as text, top row above the baseline)}"""
    out = {}
    for ch in text.split("STARTCHAR")[1:]:
        f = {ln.split()[0]: ln.split()[1:] for ln in ch.splitlines() if ln.strip()}
        w, h, x, y = map(int, f["BBX"])
        bits = ch.split("BITMAP\n")[1].split("ENDCHAR")[0].split()
        out[int(f["ENCODING"][0])] = int(f["DWIDTH"][0]), x, [bin(int(b, 16) | 1 << len(b) * 4)[3:][:w] for b in bits], y + h
    return out


@lru_cache
def glyphs():
    """{character: (advance, ROWS x CELL array)}"""
    font, out = parse(BDF.read_text(encoding="utf-8")), {}
    for c in CHARS:
        adv, x, rows, top = font[ord(c)]
        body = np.zeros((ROWS, CELL), bool)
        for r, bits in enumerate(rows):
            for i, b in enumerate(bits):
                if b == "1":
                    body[BASELINE - top + r, EDGE + x + i] = True  # IndexError here = a glyph too big for the cell
        edge = np.zeros_like(body)
        for r, i in zip(*np.nonzero(body)):
            edge[max(r - 1, 0):r + 3, max(i - 1, 0):i + 3] = True  # one pixel all round, two below and to the right
            if r == 0 or r + 1 >= ROWS or i == 0 or i + 1 >= CELL:
                raise ValueError(f"{c!r}: no room for the outline")
        out[c] = adv, np.where(body, 3, edge.astype(int)).astype(np.uint8)
    return out


def width(s):
    """pixels a line takes, outline included"""
    return sum(glyphs()[c][0] for c in s) + 2


def encode(s):
    return bytes(0x20 + CHARS.index(c) for c in s)


def table():
    """for the game: per glyph, advance byte ... then 15 rows of 16 pixels, 4 bits each"""
    adv = bytes(glyphs()[c][0] for c in CHARS)
    rows = b"".join(struct.pack("<Q", sum(int(p) << i * 4 for i, p in enumerate(row)))
                    for c in CHARS for row in glyphs()[c][1])
    return adv + bytes(-len(adv) % 4), rows


def draw(lines, size=(320, 240), bottom=226):
    """preview with the game's own layout: palette indices 0, 1, 3"""
    out = np.zeros((size[1], size[0]), np.uint8)
    for n, line in enumerate(lines):
        x, y = (size[0] - width(line)) // 2, bottom - ROWS * (len(lines) - n)
        for c in line:
            adv, g = glyphs()[c]
            out[y:y + ROWS, x:x + CELL] |= g[:, :size[0] - x]
            x += adv
    return out


def main(args):
    if args[0] == "--write":
        text = Path(args[1]).read_text(encoding="utf-8")
        parts = text.split("STARTCHAR")
        keep = [p for p in parts[1:] if chr(int(p.split("ENCODING")[1].split()[0])) in CHARS]
        BDF.parent.mkdir(exist_ok=True)
        BDF.write_text("STARTCHAR".join([parts[0].split("CHARS ")[0] + f"CHARS {len(keep)}\n", *keep]) +
                       ("" if keep[-1].rstrip().endswith("ENDFONT") else "ENDFONT\n"), encoding="utf-8", newline="\n")
        missing = set(CHARS) - {chr(k) for k in parse(BDF.read_text(encoding="utf-8"))}
        print(len(keep), "glyphs, missing:", missing or "none")
    else:
        from PIL import Image
        cells = [np.pad(glyphs()[c][1], 1) for c in CHARS]
        cells += [np.zeros_like(cells[0])] * (-len(cells) % 20)
        a = np.vstack([np.hstack(cells[i:i + 20]) for i in range(0, len(cells), 20)])
        Image.fromarray(np.array([110, 0, 0, 255], np.uint8)[a]).resize((a.shape[1] * 3, a.shape[0] * 3), 0).save(args[1])


if __name__ == "__main__":
    main(sys.argv[1:])
