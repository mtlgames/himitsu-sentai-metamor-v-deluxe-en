"""Draw the English of script/graphics/*.tsv into the game's pictures.

    python -X utf8 tools/letter.py [SOURCE ..]     work/gfx/en/SOURCE.png, all or only those named; build.py runs it
Each picture starts from the Japanese one on the disc (gfx.picture), so nothing of the game's art is kept in git.
Text too wide for its place is squeezed, never cut; below MIN_SQUEEZE it is an error: shorten the text.
Fonts: docs/fonts.md. Layouts: docs/re/graphics.md.
"""
import hashlib
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import transcript  # noqa: E402

ROOT = gfx.discdata.ROOT
OUT = ROOT / "work/gfx/en"
TIGHT, ROUND, HEAVY = "BarlowCondensed-SemiBold", "MPLUSRounded1c-Bold", "MPLUSRounded1c-ExtraBold"
BIG = 8  # letters are drawn this many times larger, then averaged down
MIN_SQUEEZE = .55
WHITE, BLACK, SHADE = (246, 246, 246), (0, 0, 0), (24, 32, 24)
CLEAR = np.array(gfx.CLEAR, float)


@lru_cache(1)
def script():
    """{source: {line number: English, or the Japanese where it needs none}}"""
    out = {}
    for path in (ROOT / "script/graphics").glob("*.tsv"):
        for r in transcript.read(path):
            source, _, n = r["id"].rpartition("_")
            out.setdefault(source, {})[int(n)] = (r["en"] or unicodedata.normalize("NFKC", r["ja"])).replace("*", "★")
    return out


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), round(size * BIG))


def width(text, name, size):
    return font(name, size).getlength(text.replace("★", "**")) / BIG


@lru_cache(None)
def letters(text, name, size, room=None):
    """(coverage 0..1, baseline row) of one line, squeezed to at most `room` pixels"""
    f, w = font(name, size), width(text, name, size)
    squeeze = min(1, room / w) if room else 1
    if squeeze < MIN_SQUEEZE:
        raise ValueError(f"{text!r}: {w:.0f} pixels, room for {room}")
    base, h = round(size * 1.1), round(size * 1.5)
    big = Image.new("L", (int(w * BIG) + BIG, h * BIG))
    d, x = ImageDraw.Draw(big), 0
    for part in re.split("(★)", text):
        if part == "★":                            # the fonts have no star
            side = f.getlength("**")
            c, r = (x + side / 2, (base - size * .36) * BIG), side * .5
            spikes = [(c[0] + np.sin(a) * q, c[1] - np.cos(a) * q)
                      for k in range(10) for a, q in [(k * np.pi / 5, r if k % 2 == 0 else r * .42)]]
            d.polygon(spikes, fill=255)
            x += side
        else:
            d.text((x, base * BIG), part, font=f, fill=255, anchor="ls")
            x += f.getlength(part)
    a = big.resize((max(1, round(big.width * squeeze / BIG)), h), Image.BOX)
    return np.minimum(1, np.asarray(a) / 255 * 1.25), base


def paste(img, a, x, y, colour, soft=True):
    """colour over img where a is set; not soft = all or nothing, for see-through surroundings"""
    h, w = a.shape
    y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + h, img.shape[0]), min(x + w, img.shape[1])
    if y1 <= y0 or x1 <= x0:
        return
    a = a[y0 - y:y1 - y, x0 - x:x1 - x, None]
    part = img[y0:y1, x0:x1]
    part[:] = part * (1 - a) + np.asarray(colour, float) * a if soft else np.where(a > .35, np.asarray(colour, float), part)


def put(img, text, x0, x1, base, name=TIGHT, size=13, ink=WHITE, align="c", shade=SHADE, edge=None, thick=1):
    """one line between x0 and x1 with its baseline on row `base`; returns where it ends.
    shade = colour of the shadow right and below; edge = colour of the outline, `thick` pixels wide"""
    if not text:
        return x0
    a, up = letters(text, name, size, x1 - x0 - (2 * thick if edge is not None else 0))
    a = np.pad(a, thick + 1)
    w = a.shape[1] - 2 * (thick + 1)
    x = {"l": x0 + (thick if edge is not None else 0), "c": round((x0 + x1 - w) / 2), "r": x1 - w - (thick if edge is not None else 0)}[align]
    X, Y = x - thick - 1, base - up - thick - 1
    if edge is not None:
        around = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * thick + 1,) * 2))
        paste(img, around, X, Y, edge, soft=False)
    elif shade is not None:
        paste(img, a * .85, X + 1, Y + 1, shade)
    paste(img, a, X, Y, ink)
    return x + w


def flat(img, x0, y0, x1, y1):
    """clear a part of a one-coloured plate"""
    part = img[y0:y1, x0:x1]
    colours, counts = np.unique(part.reshape(-1, 3), axis=0, return_counts=True)
    part[:] = colours[counts.argmax()]


def grain(img, x0, y0, x1, y1, spread=26, sample=None):
    """clear text off a noisy surface: whatever is far from its usual colour is replaced by the surface's own pixels"""
    part = img[y0:y1, x0:x1]
    paper = (img[sample[1]:sample[3], sample[0]:sample[2]] if sample else part).reshape(-1, 3)
    paper = paper[(paper != CLEAR).any(1)]
    mid = np.median(paper, axis=0)
    clean = paper[abs(paper - mid).max(1) < spread]
    bad = ((abs(part - mid).max(-1) >= spread) & (part != CLEAR).any(-1)).astype(np.uint8)
    bad = cv2.dilate(bad, np.ones((3, 3), np.uint8)).astype(bool) & (part != CLEAR).any(-1)
    part[bad] = clean[np.random.default_rng(1).integers(0, len(clean), bad.sum())]


def heal(img, mask, radius=3):
    """fill the masked pixels from what is around them"""
    out = cv2.inpaint(img.clip(0, 255).astype(np.uint8), mask.astype(np.uint8), radius, cv2.INPAINT_TELEA)
    img[mask] = out[mask]


def inside(img, corners):
    return cv2.fillPoly(np.zeros(img.shape[:2], np.uint8), [np.int32(corners)], 1).astype(bool)


def wipe(img, corners, test, grow=3, radius=3):
    """heal the pixels of a four-cornered (or any) place for which test(red, green, blue) holds"""
    mask = inside(img, corners) & test(*np.moveaxis(img, -1, 0))
    heal(img, cv2.dilate(mask.astype(np.uint8), np.ones((grow, grow), np.uint8)).astype(bool), radius)


def slanted(img, text, quad, name=TIGHT, ink=WHITE, size=40, shade=None, fill=.95):
    """text stretched into a four-cornered place: corners top left, top right, bottom right, bottom left of its line"""
    a, up = letters(text, name, size)
    a = a[up - round(size * .74):up + round(size * .2)]
    if fill < 1:
        a = np.pad(a, ((0, 0), (round(a.shape[1] * (1 - fill) / 2),) * 2))
    h, w = a.shape
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad) * 4)
    big = cv2.warpPerspective(a.astype(np.float32), m, (img.shape[1] * 4, img.shape[0] * 4), flags=cv2.INTER_AREA)
    a = np.minimum(1, cv2.resize(big, img.shape[1::-1], interpolation=cv2.INTER_AREA) * 1.3)
    if shade is not None:
        paste(img, a * .85, 1, 1, shade)
    paste(img, a, 0, 0, ink)


# ---- plates and lists ------------------------------------------------------------------------------------------------

def music(img, t, source):
    for k in range(12):
        y = 16 * k
        flat(img, 34, y + 2, 214, y + 14)
        put(img, t[k + 1], 36, 214, y + 12, size=14)


def keywords(img, t, source):
    for k in range(12):
        x, y = k % 3 * 72, k // 3 * 16
        flat(img, x + 4, y + 2, x + 68, y + 14)
        sz = 12 if len(t[k + 1]) > 14 else 14
        put(img, t[k + 1], x + 7, x + 65, y + 12, size=sz)


def attacks(img, t, source):
    tops = {1: 0, 2: 48, 3: 72, 4: 96} if source != "BD@600" else {k + 1: 10 + 24 * k for k in range(10)}
    for n, y in tops.items():
        flat(img, 9, y + 3, 167, y + 21)
        ink =(107, 107, 107) if t[n] == t.get(1) and source != "BD@600" else WHITE
        put(img, t[n], 11, 165, y + 17, size=18, ink=ink)


def flashing(img, t, source):
    """the attack plates in their second set of colours: dark letters on white"""
    for n, y in {1: 0, 2: 24, 3: 48, 4: 96}.items():
        flat(img, 9, y + 3, 167, y + 21)
        put(img, t[n], 11, 165, y + 17, size=18, ink=(24, 49, 90), shade=(200, 205, 220))


def trust(img, t, source):
    # Digit "0" starts at x=61 in BD@600t; keep x>=60 untouched so battle HUD counters are never clipped.
    part = img[117:132, 35:60]
    back, body = part[0, 0].copy(), (57, 107, 180)
    part[:] = back
    put(img, script()["BD@600"][11], 35, 60, 129, TIGHT, 12, ink=body, edge=BLACK)


def place(img, t, source):
    ink, edge = np.array(WHITE), (41, 41, 41)
    img[:] = CLEAR
    put(img, t[1], 1, 119, 12, size=15, ink=ink, edge=edge)


def choice(img, t, source):
    text = (img != CLEAR).any(-1)
    ink, edge = WHITE, (82, 82, 82)
    if source.endswith("3bdea"):                   # two lines, one above and one below the keyword's plate
        img[:] = CLEAR
        put(img, t[1], 0, 160, 12, ROUND, 13, ink, edge=edge)
        put(img, t[2], 0, 160, 28, ROUND, 13, ink, edge=edge)
        return
    line = np.concatenate([img[:16], img[16:]], 1)
    x = np.flatnonzero(np.concatenate([text[:16], text[16:]], 1).any(0))[0]
    line[:] = CLEAR
    if re.search(r"[A-Z]", t[1][0]):
        put(line, t[1], 8, 312, 12, ROUND, 13, ink, edge=edge)
    else:                                          # the partner's name goes before it
        put(line, t[1], x + 2, 316, 12, ROUND, 13, ink, "l", edge=edge)
    img[:16], img[16:] = line[:, :160], line[:, 160:]


# ---- menus -----------------------------------------------------------------------------------------------------------

def title_menu(img, t, source):
    ovals = [(168, 28 * k) for k in range(1, 9)] + [(80, 124 + 28 * k) for k in range(3)]
    stack = np.stack([img[y:y + 28, x:x + 88] for x, y in ovals])
    pink = np.median(stack[:, 9:19, 14:74].reshape(-1, 3), axis=0)
    blank = np.median(stack, axis=0)
    near = abs(stack - pink).sum(-1).argmin(0)[None, ..., None]  # at each place the oval without a letter there
    blank[7:21, 13:75] = np.take_along_axis(stack, near, 0)[0][7:21, 13:75]
    for (x, y), n in zip(ovals, (7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17)):
        part = img[y:y + 28, x:x + 88]
        inside = (blank != CLEAR).any(-1) & (part != CLEAR).any(-1)
        part[inside] = blank[inside]
        put(img, t[n], x + 13, x + 75, y + 18, size=16)
    for n, x0, x1, y in ((1, 82, 125, 0), (2, 82, 125, 16), (5, 8, 74, 124), (6, 8, 74, 140)):
        flat(img, x0, y + 2, x1, y + 14)
        put(img, t[n], x0, x1, y + 12, size=14)
    grain(img, 4, 93, 96, 105)
    grain(img, 15, 105, 96, 119)
    put(img, t[3], 4, 92, 103, size=13, align="c")
    put(img, t[4].removeprefix("O "), 16, 92, 116, size=13, align="l")
    for n, y in ((18, 212), (19, 228), (20, 244)):
        grain(img, 1, y, 63, y + 12, 18)
        text = t[n].replace(" ♪", "")
        end = put(img, text, 12, 62, y + 9, size=13, align="l")
        if text != t[n]:                           # a note
            for a, b, c, d in ((end + 3, y + 7, end + 6, y + 9), (end + 5, y + 1, end + 6, y + 8), (end + 6, y + 1, end + 8, y + 3)):
                img[b:d, a:c] = WHITE
    grain(img, 64, 225, 88, 239)
    put(img, t[21], 64, 88, y - 7, size=13)


BOARD = (0, 170, 6, 214)                           # a clean part of the cork in 2003


def save_menu(img, t, source):
    # The game made a slot's episode of three cells: 第, the number, 話. asm/subs.asm makes that "Episode" from the first
    # 48 columns and a digit from the row's own 0-9.
    img[0:16, 8:136] = np.median(img[0:16, 1:7], axis=1, keepdims=True)
    put(img, t[1].split()[0], 2, 45, 12, size=14, align="r")
    for n, x0, y, x1 in ((2, 208, 81, 256), (3, 2, 16, 52), (4, 56, 16, 81), (5, 152, 129, 176), (7, 78, 48, 140), (8, 150, 48, 212)):
        if n == 2:                                 # its dense letters outnumber the plate's own green
            img[y - 1:y + 15, x0:x1] = img[0:16, 1:2]
        elif n == 5:                               # clear the dakuten above セーブ
            flat(img, x0, y, x1, y + 14)
        else:
            flat(img, x0, y + 2, x1, y + 14)
        put(img, t[n], x0 + 1, x1 - 1, y + 12, size=14)
    flat(img, 2, 34, 150, 46)
    put(img, t[9], 4, 148, 44, size=14, ink=(230, 230, 0))
    sheet = np.full((32, 136, 3), CLEAR)           # "checking" is cut in two on the sheet
    sheet[:, :56], sheet[:, 56:] = img[97:129, 200:256], img[129:161, 176:256]
    boxes = [(img, (10, 152, 32), 160, 249, "c"), (img, (11, 64, 12), 2, 206, "c"), (img, (13, 97, 14), 2, 198, "c"), (sheet, (15, 0, 16), 2, 134, "c"),
             (img, (17, 129, 18), 2, 150, "c"), (img, (19, 170, 20, 21), 2, 134, "c")]
    for where, spec, x0, x1, align in boxes:
        if spec[0] == 10:
            grain(img, 152, 32, 256, 48, 18, sample=BOARD)
            put(img, t[10], x0, x1, 43, size=14)
            continue
        first, y, *rest = spec
        lines = [t[first], *(t[n] for n in rest)]
        step = 14
        grain(where, x0 - 2, y, x1 + 2, min(y + step * len(lines) + 4, where.shape[0]), sample=None if where is sheet else BOARD)
        for k, line in enumerate(lines):
            put(where, line, x0, x1, y + 12 + step * k, size=14)
    img[97:129, 200:256], img[129:161, 176:256] = sheet[:, :56], sheet[:, 56:]
    for k, n in enumerate((22, 23, 24, 25)):
        grain(img, 137, 168 + 12 * k, 240, 180 + 12 * k, sample=BOARD)
        put(img, t[n], 140, 238, 177 + 12 * k, size=13)
    for n, x0, x1, y in ((26, 0, 200, 216), (27, 0, 200, 228), (28, 200, 248, 216)):
        grain(img, x0, y, x1, y + 12, sample=BOARD)
        put(img, t[n], x0 + 1, x1 - 1, y + 9, size=13)
    grain(img, 200, 228, 224, 240, sample=BOARD)
    put(img, t[6], 201, 223, 236, size=11)


def format_card(img, t, source):
    t = script()["STR2005"]                        # 3001 has the same sheet once more
    grain(img, 0, 0, 152, 112)
    for n, x1, y in ((1, 150, 12), (2, 150, 26), (3, 150, 40), (4, 150, 60), (5, 118, 77), (6, 118, 91), (7, 134, 108)):
        put(img, t[n], 2, x1, y, size=14)


def clear_save(img, t, source):
    ink = dict(size=13, shade=None)
    if source.endswith("b"):
        img[(img != CLEAR).any(-1)] = BLACK
        for n, x1, y in ((20, 142, 11), (21, 206, 27), (22, 142, 43), (23, 206, 59)):
            put(img, t[n], 2, x1, y, **ink)
        put(img, t[24], 44, 80, 82, **ink)
        put(img, t[25], 110, 160, 82, **ink)
        return
    img[(img != CLEAR).any(-1)] = BLACK
    for n, x0, y in ((1, 3, 10), (2, 3, 22), (3, 3, 36), (6, 1, 73), (7, 1, 85), (8, 1, 97), (9, 1, 113), (10, 1, 125), (11, 1, 137),
                     (12, 1, 149), (13, 1, 161), (14, 5, 178), (15, 5, 190), (16, 5, 202), (17, 5, 214), (18, 3, 227), (19, 3, 243)):
        put(img, t[n], x0, 206 if n == 3 else 158 if n == 18 else 142 if n == 19 else 222, y, align="l", **ink)
    put(img, t[4], 44, 82, 58, **ink)
    put(img, t[5], 110, 162, 58, **ink)


def boot(img, t, source):
    if source.endswith("a"):
        img[:] = BLACK
        put(img, t[2], 0, 64, 16, size=17, shade=None)
        return
    strip = np.zeros((16, 160, 3))
    put(strip, t[1], 0, 160, 12, size=15, shade=None)
    img[:16], img[16:32] = strip[:, :64], strip[:, 64:128]
    img[32:, :32], img[32:, 32:] = strip[:8, 128:], strip[8:, 128:]


def swap(img, t, source):
    box = np.s_[24:52, 40:280]
    mask = np.zeros(img.shape[:2], bool)
    part = img[box]
    white = part.min(-1) > 215
    dark = part.max(-1) < 60
    near = cv2.dilate(white.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    mask[box] = cv2.dilate((white | dark & near).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    heal(img, mask)
    put(img, t[1], 20, 300, 46, HEAVY, 25, shade=None, edge=BLACK, thick=2)


def swap_text(img, t, source):
    """The panel's picture is on the sheet several times; where one has letters another is clean. The digit 1 stays in its
    place: on disc 1 the game puts a 2 over it."""
    old = img.copy()
    white = old.min(-1) > 135
    dark = old.max(-1) < 10
    near = cv2.dilate(white.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    mask = cv2.dilate((white | dark & near).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    red = (old[..., 0] > 150) & (old[..., 1] < 110)
    red[:, :8] = red[:, 60:] = False
    ring = cv2.dilate(red.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    mask |= ring
    frame = (old[..., 0] > 100) & (old[..., 2] < 60) & ~ring
    keep = np.zeros_like(mask)
    keep[4:18, 92:106] = keep[86:100, 110:124] = keep[190:, 214:] = True
    mask &= ~keep & ~frame
    mask[:, :3] = mask[:, 229:] = False
    heal(img, mask, 2)
    style = dict(name=ROUND, size=12)

    def button(text, top, x, base):
        """a line with the ring of the original in place of the letter O"""
        before, after = text.split(" O ")
        ys, xs = np.nonzero(red[top:top + 16])
        ring_w = xs.max() - xs.min()
        if x is None:
            total = width(before, ROUND, 12) + 4 + ring_w + 4 + width(after, ROUND, 12)
            x = round((232 - total) / 2)
        x = put(img, before, x, 226, base, align="l", **style) + 4
        img[ys - ys.min() + base - 10, xs - xs.min() + x] = old[top:top + 16][ys, xs]
        put(img, after, x + ring_w + 4, 226, base, align="l", **style)
    a, b = t[1].split("1"), t[5].split("1")
    put(img, a[0].strip(), 8, 92, 16, align="r", **style)
    put(img, a[1].strip(), 107, 200, 16, align="l", **style)
    button(t[2], 19, None, 31)
    put(img, t[3], 8, 224, 50, **style)
    put(img, t[4], 8, 224, 72, **style)
    put(img, b[0].strip(), 8, 110, 98, align="r", **style)
    put(img, b[1].strip(), 121, 200, 98, align="l", **style)
    put(img, t[6], 20, 226, 113, align="l", **style)
    button(t[7], 114, 20, 128)
    put(img, t[8], 8, 224, 170, **style)
    put(img, t[9], 8, 212, 207, **style)
    put(img, t[10], 8, 212, 221, **style)


def headings(img, t, source):
    t = script()["STR3001"]
    part = source[-1]
    if part == "c":
        cork = (110, 28, 250, 40)
        wipe(img, [(29, 19), (76, 19), (76, 36), (29, 36)], lambda r, g, b: (r < 120) | (g > 150) & (b > 150), 3, 2)
        put(img, script()["STR2002"][7], 26, 80, 32, size=17)
        grain(img, 66, 40, 230, 56, 26, cork)
        put(img, t[4], 40, 250, 51, ROUND, 14)
        grain(img, 120, 171, 224, 187, 26, cork)
        put(img, t[5].split(": ")[1].capitalize(), 126, 224, 183, size=15, align="l")
        a, b = (s.split(": ")[1].capitalize() for s in t[6].split(" / "))
        cross = img[191:206, 193:208].copy()
        grain(img, 96, 188, 248, 206, 26, cork)
        put(img, a, 100, 126, 200, size=15, align="l")
        img[191:206, 140:155] = cross
        put(img, f"{b} (while stopped)", 157, 250, 200, size=15, align="l")
    else:
        box = np.s_[14:40, 96:226]
        v = img[box]
        white, red = v.min(-1) > 175, (v[..., 0] > 120) & (v[..., 1] < 65) & (v[..., 2] < 95)
        dark = v.max(-1) < 85
        near = cv2.dilate(red.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        mask = np.zeros(img.shape[:2], bool)
        mask[box] = cv2.dilate(((white | dark) & near | red).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        heal(img, mask)
        put(img, t[3], 80, 236, 33, HEAVY, 18, edge=(180, 16, 50), thick=2)


def talk_sheet(img, t, source):
    for k, n in enumerate((6, 8, 7, 9)):           # the four names, 40 pixels each, then the rest of the choice
        img[230:250, 40 * k:40 * k + 40] = CLEAR
        put(img, t[n], 40 * k, 40 * k + 40, 244, ROUND, 13, WHITE, "r", edge=(82, 82, 82))
    for k, n in enumerate((2, 3, 4, 5)):
        y = 172 + 8 * k
        flat(img, 208, y + 1, 239, y + 7)
        put(img, t[n], 208, 238, y + 7, size=9, shade=None)
    flat(img, 170, 175, 203, 188)
    put(img, t[1], 169, 204, 186, size=15)
    start, menu = t[10].split(": ")
    flat(img, 174, 217, 234, 246)
    put(img, start, 173, 235, 230, size=16)
    put(img, menu.capitalize(), 173, 235, 244, size=16)


def hud_frame(img, t, source):
    """STR2000@fff0: the four friends' names under the hearts on the story HUD"""
    names = script()["STR2000@e100"]
    for n, ybase, x0, x1, y0, y1 in (
        (6, 112, 16, 54, 138, 154), (7, 112, 89, 128, 138, 154),
        (8, 168, 4, 42, 194, 210), (9, 168, 77, 116, 194, 210),
    ):
        for y in range(y0, y1):
            img[y, x0:x1] = img[ybase + (y - ybase) % 16, x0:x1]
        put(img, names[n], x0, x1 - 1, y1 - 3, TIGHT, 14, WHITE, "r", edge=CREDIT_EDGE)


def forge(img, t, source):
    grain(img, 6, 159, 118, 179, 20, sample=(50, 184, 130, 203))
    put(img, t[2], 8, 84, 175, size=15)            # the game writes the number at 86
    a, b = t[3].split()
    grain(img, 1, 182, 40, 204, 20, sample=(50, 184, 130, 203))
    put(img, a, 2, 40, 192, size=11, align="l")    # the bar on screen ends above the piece's last rows
    put(img, b, 2, 40, 201, size=11, align="l")
    flat(img, 6, 206, 66, 217)
    put(img, t[1], 6, 66, 217, size=15)


# ---- captions --------------------------------------------------------------------------------------------------------

def cast(img, t, source):
    """scene 101: the name in its colour and the voice under it, above the rows the subtitles use"""
    seen = img[(img != CLEAR).any(-1)]
    dark_edge = source.endswith("751e")
    v = img[60:84]
    v = v[(v != CLEAR).any(-1)]
    bright = v[(v.max(1) - v.min(1)) >= np.percentile(v.max(1) - v.min(1), 80)] if not dark_edge else v[v.min(1) > 150]
    name = np.median(bright, axis=0) if len(bright) else seen.max(0)
    old_x = np.flatnonzero((img != CLEAR).any(-1).any(0))
    x0, x1 = max(old_x[0] - 30, 8), min(old_x[-1] + 30, img.shape[1] - 8)
    img[:] = CLEAR
    edge, ink = (BLACK, WHITE) if dark_edge else (WHITE, (16, 16, 24))
    put(img, t[1], x0, x1, 62, HEAVY, 17, name, edge=edge, thick=2)
    put(img, t[2], x0, x1, 84, ROUND, 14, ink, edge=edge, thick=2)


# STR6999 blocks with the role on the left and the names on the right: {source: first column of the names}
NAMES_X = {f"STR6999@{k}": x for k, x in {
    "10143": 82, "10b49": 50, "127cc": 47, "141d2": 76, "15a17": 107, "17533": 104, "1a58c": 75, "1d0ef": 74, "1ff55": 74, "22463": 59,
    "24fb6": 56, "26e72": 41, "297e5": 71, "2b8a0": 50, "a581": 119, "b70e": 129, "beeb": 112, "c8c7": 55, "d07c": 91, "daf0": 95,
    "e53c": 104, "f0be": 105, "f949": 105, "2ee85": 48, "30528": 45}.items()}
CREDIT_EDGE = (74, 82, 82)


def lines_of(text):
    """boxes [x0, y0, x1, y1] of the lines of a credits block, top to bottom"""
    near = cv2.dilate(text.astype(np.uint8), np.ones((1, 31), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(near, connectivity=8)
    boxes = []
    for x, y, w, h, _ in stats[1:n]:
        ys, xs = np.nonzero(text[y:y + h, x:x + w])
        boxes.append([x + xs.min(), y + ys.min(), x + xs.max() + 1, y + ys.max() + 1])
    return sorted(boxes, key=lambda b: ((b[1] + b[3]) // 2 // 9, b[0]))


def credits(img, t, source):
    text, texts = gfx.picture(source).img != 0, list(t.values())
    img[:] = CLEAR
    nx, w, top = NAMES_X.get(source), img.shape[1], 0
    if source.endswith("@2b8a0"):                  # the two songs first, across both columns
        for k, y in enumerate((14, 34)):
            put(img, texts.pop(0), 0, w, y, size=15, edge=CREDIT_EDGE)
        top = 42
    if nx is None:
        boxes = lines_of(text)
        if len(boxes) != len(texts):
            raise ValueError(f"{source}: {len(boxes)} lines found, {len(texts)} texts: {boxes}")
        for (x0, y0, x1, y1), line in zip(boxes, texts):
            big = y1 - y0 > 19
            put(img, line, 0, w, (y0 + y1) // 2 + (6 if big else 5), size=19 if big else 15, edge=CREDIT_EDGE)
        return
    roles, names = [], []
    for box in lines_of(text[top:, :nx]):
        if roles and box[1] - roles[-1][3] < 5:    # a role in two lines
            roles[-1][3] = box[3]
        else:
            roles.append(box)
    for y0, y1 in rows_of(text[top:, nx:]):
        names.append([nx, y0, w, y1])
    if len(roles) + len(names) != len(texts):
        raise ValueError(f"{source}: {len(roles)} roles, {len(names)} names, {len(texts)} texts")
    for k, (x0, y0, x1, y1) in enumerate(roles):
        low = roles[k + 1][1] - 3 if k + 1 < len(roles) else 999
        mine = [b for b in names if (b[1] + b[3]) / 2 < low]
        names = names[len(mine):]
        role, mid = texts.pop(0), (y0 + y1) // 2 + top
        cut = role.rfind(" ", 0, len(role) * 2 // 3 + 1)
        if width(role, TIGHT, 14) > nx - 4 and cut > 0:
            y = min(max(mid - 1, 11), img.shape[0] - 16)
            put(img, role[:cut], 0, nx - 2, y, size=14, align="l", edge=CREDIT_EDGE)
            put(img, role[cut + 1:], 0, nx - 2, y + 12, size=14, align="l", edge=CREDIT_EDGE)
        else:
            if len(texts) == 1:                    # a single name can stand further right
                nx = max(nx, min(round(width(role, TIGHT, 14)) + 8, w - round(width(texts[0], TIGHT, 19)) - 2))
            put(img, role, 0, nx - 2, mid + 5, size=14, align="l", edge=CREDIT_EDGE)
        for _, a, _, b in mine:
            big = b - a > 19
            put(img, texts.pop(0), nx, w, (a + b) // 2 + top + (6 if big else 5), size=19 if big else 15, align="l", edge=CREDIT_EDGE)


def rows_of(text):
    """(first, after last) of each line of letters"""
    full = np.concatenate([[0], text.any(1), [0]]).astype(int)
    edges = np.flatnonzero(np.diff(full))
    out = []
    for a, b in zip(edges[::2], edges[1::2]):
        while b - a > 40:                          # names that touch
            out.append((a, a + 25))
            a += 25
        out.append((a, b))
    return out


# ---- profiles --------------------------------------------------------------------------------------------------------

@lru_cache(1)
def cards():
    """all 21 cards, and the panel without text: per channel a darker-than-middle card, past text and its shadow"""
    pics = np.stack([gfx.to_rgb(gfx.picture(f"STR4{i:02d}0")).astype(float) for i in range(1, 22)])
    return pics, np.sort(pics, axis=0)[3]


def profile(img, t, source):
    _, empty = cards()
    x0, x1, y0, y1 = 140, 306, 38, 184              # the panel starts at 136; some names at 145
    if source in PROPS_Y:
        y1 = PROPS_Y[source]
    part, base = img[y0:y1, x0:x1], empty[y0:y1, x0:x1]
    tint = np.median(part - base, axis=(0, 1))     # some panels are red or blue
    diff = part - base - tint
    mask = (diff.max(-1) > 24) | (np.ptp(diff, axis=-1) > 32)  # dim coloured edges of the old letters
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    if source == "STR4210":                          # Gamman's head and a tentacle reach into the panel
        for spot in (np.s_[:, :146 - x0], np.s_[160 - y0:, :170 - x0]):
            mask[spot] &= part[spot][..., 1] - part[spot][..., 0] < 30
    if source in DOODLES:
        a, b, c, d = DOODLES[source]
        spot = np.s_[b - y0:d - y0, a - x0:c - x0]
        mask[spot] &= part[spot].max(-1) - part[spot].min(-1) > 48  # the drawing is white, the text over it is not
    was = part.copy()
    part[mask] = (base + tint)[mask].clip(0, 255)
    name = was[8:19, 8:90]
    far = (name - (base + tint)[8:19, 8:90]).max(-1)
    accent = np.median(name[far >= np.percentile(far, 95)], axis=0)
    put(img, t[1], 152, 243, 55, ROUND, 15, accent, "l")
    put(img, t[2], 250, 288, 54, size=13)
    start = 150
    for k, n in enumerate(sorted(t)[2:]):
        y = 72 + 15 * k
        label, colon, value = t[n].partition(": ")
        white = source in WHITE_VALUES
        if colon:
            start = put(img, label + ":", 150, 230, y, size=13, align="l") + 3
            end = DOODLES[source][0] - 4 if n == 10 and source in DOODLES else 290
            put(img, value, start, end, y, size=13, align="l", ink=WHITE if white else accent)
        elif n in MORE.get(source, ()):            # goes on from the value above
            put(img, t[n], start, 290, y, size=13, align="l", ink=WHITE if white else accent)
        else:
            put(img, t[n], 150, 290, y, size=13, align="l")


WHITE_VALUES = {f"STR4{n}0" for n in ("07", "08", "09", "10", "11", "16")}
MORE = {"STR4060": (8,), "STR4070": (6, 7), "STR4080": (6, 7), "STR4090": (6, 7), "STR4100": (6, 7), "STR4110": (6, 7), "STR4120": (8, 9, 10),
        "STR4130": (10,), "STR4170": (7, 8), "STR4190": (8,), "STR4200": (10,)}
PROPS_Y = {f"STR4{n}0": 153 for n in ("07", "08", "09", "10", "11")}  # the weapon is drawn below this row
PROPS_Y["STR4150"] = 198                           # its note has one more row
DOODLES = {"STR4010": (240, 171, 300, 205), "STR4030": (253, 150, 306, 210), "STR4040": (255, 165, 306, 212)}


# ---- title cards and stills ------------------------------------------------------------------------------------------

CARDS = {  # source: (coloured words, their colours, text rows as (top, bottom, right end) in the Japanese card)
    "BG85": ("Red", [(255, 90, 90)], [(34, 58, 90), (70, 112, 194), (114, 158, 212), (162, 208, 236)]),
    "BG88": ("Blue", [(74, 107, 230)], [(34, 58, 90), (70, 112, 194), (114, 158, 164), (162, 204, 254)]),
    "BG91": ("Purple", [(165, 107, 222)], [(34, 58, 90), (70, 112, 194), (114, 158, 200), (162, 204, 240)]),
    "BG94": ("Black", [(82, 107, 82)], [(34, 58, 90), (80, 122, 194), (138, 180, 212)]),
    "BG97": ("Yellow", [(247, 189, 57)], [(34, 58, 90), (80, 122, 230), (138, 180, 246)]),
    "BG100": ("Victory in Five Colors", [(255, 82, 90), (66, 107, 239), (247, 198, 74), (82, 107, 74), (173, 107, 247)],
              [(34, 58, 90), (70, 112, 242), (114, 158, 238), (162, 204, 170)]),
    "BG103": ("Silver", [(140, 140, 140)], [(34, 58, 96), (70, 112, 221), (114, 158, 208), (162, 204, 243)])}
INK = (49, 49, 49)


def title_card(img, t, source):
    word, colours, rows = CARDS[source]
    mask = np.zeros(img.shape[:2], bool)
    for k, (top, bottom, right) in enumerate(rows):
        top -= 8
        part = img[top:bottom, 10:right]
        lo, hi = part.min(-1), part.max(-1)
        ink = (hi < 105) & (hi - lo < 26)
        for _ in range(2):                         # their soft edges, and the strokes that let the ribbon shine through
            ink |= cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (hi < 160) & (hi - lo < 70)
        if k == 1 or source == "BG103" and k == 0:  # the coloured words stand on white
            n = 200 if source == "BG100" else 80 if source != "BG97" else 118
            ink[:, :n] |= lo[:, :n] < 215
        cover = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8))
        cover[3:, 3:] |= cover[:-3, :-3]           # the shadow
        mask[top:bottom, 10:right] |= cover.astype(bool)
    heal(img, mask)
    patch = ROOT / "gfx/patches" / f"{source}.png"
    if patch.exists():
        rgba = np.asarray(Image.open(patch).convert("RGBA"), float)
        a = rgba[..., 3:4] / 255
        img[:] = img * (1 - a) + rgba[..., :3] * a
    size, most = (22, 226) if source in ("BG94", "BG97", "BG100", "BG103") else (27, 226)
    lines = []
    for n in sorted(t)[1:]:
        line = ""
        for w in t[n].split():
            if line and width(f"{line} {w}", HEAVY, size) > most:
                lines.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        lines.append(line)
    red = colours[0] if source == "BG103" else INK
    shadowed(img, t[1], 20, 53, 20, (239, 74, 57) if source == "BG103" else INK if red is INK else INK)
    step = min(36, 128 // len(lines))
    if len(lines) >= 4:
        size = min(size, 22)
    left = list(word.replace(" ", ""))
    total, base = len(left), 74 + step - 8
    for line in lines:
        x = 16
        for w in line.split():
            bare = w.rstrip("!")
            if left and "".join(left).startswith(bare):
                for c in bare:
                    x = shadowed(img, c, x, base, size, colours[(total - len(left)) * len(colours) // total])
                    left.pop(0)
                x = shadowed(img, w[len(bare):], x, base, size, INK)
            else:
                x = shadowed(img, w, x, base, size, INK)
            x += round(size * .28)
        base += step


def shadowed(img, text, x, base, size, ink):
    """title-card letters: white rim, grey shadow; returns the next letter's place"""
    if not text:
        return x
    a, up = letters(text, HEAVY, size)
    a = np.pad(a, 3)
    X, Y = round(x) - 3, base - up - 3
    paste(img, np.minimum(1, cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3))), (3, 3), 0)) * .8, X, Y, (255, 255, 255))
    paste(img, a * .6, X + 2, Y + 2, (148, 148, 148))
    paste(img, a, X, Y, ink)
    return x + width(text, HEAVY, size)


def preview(img, t, source):
    img[:] = 0
    # The original 次回予告 sits at x=60..259 (centred on screen x=160); keep strictly < 256 so nothing wraps to x=263.
    put(img, t[1], 64, 255, 35, HEAVY, 27, shade=None)


def end_card(img, t, source):
    """また みてね in five colours under the logo"""
    y0, y1, x0, x1 = 201, 225, 192, 301
    part = img[y0:y1, x0:x1]
    white = part.min(-1) > 205
    sat = (part.max(-1) - part.min(-1)) > 55
    mask = np.zeros(img.shape[:2], bool)
    mask[y0:y1, x0:x1] = cv2.dilate((white | sat).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    mask[:204, 232:262] = False                    # preserve the bottom edge of the logo's heart
    heal(img, mask, 2)
    cv2.fillPoly(img, [np.int32([(234, 201), (260, 201), (247, 209)])], (239, 74, 99))  # the tip of the logo's heart
    colours = [(240, 80, 90), (80, 110, 230), (240, 180, 40), (90, 180, 110), (170, 100, 230)]
    size, n, k, spots = 14, len(t[1].replace(" ", "")), 0, []
    first, rest = t[1].rsplit(" ", 2)[0], " ".join(t[1].rsplit(" ", 2)[1:])
    for line, base in ((first, 216), (rest, 230)):
        x = 246 - width(line, HEAVY, size) / 2
        for c in line:
            if c != " ":
                spots.append((letters(c, HEAVY, size), round(x), base, colours[k * 5 // n]))
                k += 1
            x += width(c, HEAVY, size)
    for (g, up), x, base, _ in spots:
        paste(img, cv2.dilate(np.pad(g, 3), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), x - 3, base - up - 3, (255, 255, 255))
    for (g, up), x, base, ink in spots:
        paste(img, g, x, base - up, ink)


# ---- text on things in the pictures ----------------------------------------------------------------------------------

def board(img, corners):
    """paint a four-cornered board in its usual colour"""
    mask = inside(img, corners)
    img[mask] = np.median(img[mask], axis=0)


def downward(x0, y0, x1, y1, thick):
    """corners for `slanted`: a line that runs down from (x0, y0) to (x1, y1), its letters' feet to the left"""
    return [(x0 + thick, y0), (x1 + thick, y1), (x1, y1), (x0, y0)]


def joined(img, f, *args):
    """work on a still whose right 64 columns are kept in two parts under the rest"""
    whole = np.zeros((160, 320, 3))
    parts = [(np.s_[:, :256], np.s_[:160, :256]), (np.s_[:96, 256:], np.s_[160:256, :64]), (np.s_[96:, 256:], np.s_[160:224, 64:128])]
    for a, b in parts:
        whole[a] = img[b]
    f(whole, *args)
    for a, b in parts:
        img[b] = whole[a]


def school_sign(img, x0, y0, x1, y1, lean):
    """かもめ第三小学校 on the gate"""
    mask = inside(img, [(x0, y0), (x1, y0), (x1 - lean, y1), (x0 - lean, y1)])
    dark = np.median(img[mask & (img.max(-1) < 90)], axis=0)
    img[mask] = dark + np.random.default_rng(1).integers(-4, 5, (mask.sum(), 1))
    a, b = script()["STR6032"][1].rsplit(" ", 1)
    half = (x1 - x0) / 2
    for text, x in ((a, x0 + half), (b, x0)):
        slanted(img, text, downward(x, y0 + 1, x - lean, y1 - 1, half), ink=(176, 180, 116), size=20, fill=.98)


def gate(img, t, source):
    if source == "STR6032":
        school_sign(img, 275, 81, 290, 145, 1)
    else:
        joined(img, school_sign, 244, 43, 258, 100, 1)


def newspaper(img, t, source):
    joined(img, front_page, t)


def front_page(img, t):
    red = (208, 78, 78)
    wipe(img, [(126, 0), (214, 0), (212, 10), (128, 26)], lambda r, g, b: r > b - 10, 3)
    slanted(img, t[1].upper(), [(140, 5), (196, -6), (199, 8), (143, 19)], HEAVY, red)
    ink = lambda r, g, b: r < 205  # noqa: E731
    wipe(img, [(222, 22), (234, 22), (248, 124), (230, 124)], ink, 3)
    wipe(img, [(145, 72), (156, 72), (174, 160), (152, 160), (138, 92)], ink, 3)
    wipe(img, [(244, 14), (283, 14), (320, 100), (320, 160), (274, 160), (248, 60)], lambda r, g, b: r < 190, 5, 5)
    grey = (70, 74, 84)
    slanted(img, t[2], downward(252, 16, 279, 165, 26), HEAVY, grey)
    slanted(img, t[3], downward(224, 24, 239, 122, 11), ROUND, grey)
    slanted(img, t[4], downward(149, 73, 163, 159, 10), ROUND, grey)
    slanted(img, t[5], downward(138, 74, 152, 159, 10), ROUND, grey)


def street(img, t, source):
    joined(img, street_signs, t)


def street_signs(img, t):
    """BG19: the banner, and the three signs that can be read; the others are blurs in the original, too"""
    red = (116, 74, 84)
    wipe(img, [(165, 60), (244, 54), (246, 64), (232, 70), (204, 72), (165, 70)], lambda r, g, b: r > b - 8, 3)
    a = sum(width(c, HEAVY, 11) for c in t[1])
    x = 205 - a / 2
    for c in t[1]:
        w = width(c, HEAVY, 11)
        base = np.interp(x + w / 2, (165, 195, 215, 245), (69.5, 71, 70, 65.5))  # the cloth hangs
        g, up = letters(c, HEAVY, 11)
        paste(img, g, round(x), round(base) - up, red)
        x += w
    wipe(img, [(288, 118), (306, 118), (306, 138), (288, 138)], lambda r, g, b: b > 112, 3)
    put(img, t[2], 289, 306, 135, HEAVY, 20, (86, 110, 154), shade=None)
    wipe(img, [(113, 82), (125, 82), (125, 92), (113, 92)], lambda r, g, b: r < 70, 3)
    put(img, t[3], 112, 126, 90, TIGHT, 9, (42, 58, 62), shade=None)
    wipe(img, [(20, 48), (50, 51), (50, 62), (20, 60)], lambda r, g, b: r > g + 14, 3)
    slanted(img, t[4], [(22, 50), (49, 52), (49, 61), (22, 59)], HEAVY, (148, 78, 84))


def timetable(img, t, source):
    joined(img, week, t)


def week(img, t):
    """BG20: the days over the columns, six pixels each: initials, as on any English timetable"""
    wipe(img, [(232, 2), (268, 2), (268, 8), (232, 8)], lambda r, g, b: g < 200, 3, 2)
    for c, x in zip(t[1].split(), (234, 240, 246, 253, 259, 265)):
        put(img, c, x - 4, x + 5, 7, TIGHT, 7, (140, 100, 70), shade=None)


def textbook(img, t, source):
    wipe(img, [(78, 158), (143, 150), (143, 176), (110, 176), (82, 184)], lambda r, g, b: r > g + 15, 5)
    slanted(img, t[1], [(84, 161), (138, 153), (141, 172), (88, 181)], HEAVY, (222, 66, 74), shade=(40, 40, 44))


def headline(img, t, source):
    pale = (222, 226, 200)
    if source == "STR703@35ebd":
        board(img, [(5, 36), (55, 7), (62, 5), (73, 24), (20, 53)])
        slanted(img, t[1], [(10, 39), (62, 10), (69, 23), (19, 50)], HEAVY, (250, 224, 100), shade=(40, 70, 100))
    elif source == "STR703@4604a":
        board(img, [(0, 14), (88, 0), (88, 24), (0, 38)])
        slanted(img, t[1], [(2, 17), (86, 3), (86, 21), (2, 35)], HEAVY, pale)
    else:
        board(img, [(0, 0), (30, 0), (88, 7), (88, 35), (0, 24)])
        slanted(img, t[1], [(2, 5), (86, 14), (86, 30), (2, 20)], HEAVY, pale)


def visiting_card(img, t, source):
    img[inside(img, [(20, 2), (73, 4), (68, 78), (14, 75)])] = (250, 250, 250)
    put(img, t[1], 19, 71, 24, size=11, ink=(60, 60, 66), shade=None)
    put(img, t[2], 18, 70, 43, HEAVY, 11, ink=(20, 20, 26), shade=None)
    for y, w in ((56, 34), (61, 40), (66, 28)):    # the address is too small to read in the original, too
        img[y, 43 - w // 2:43 + w // 2:2] = (150, 150, 156)


def film_poster(img, t, source):
    red = lambda r, g, b: (r > 200) & (g < 150) & (b < 160)  # noqa: E731
    wipe(img, [(4, 0), (18, 0), (18, 46), (4, 46)], red, 5, 4)
    wipe(img, [(4, 44), (18, 44), (18, 80), (4, 80)], lambda r, g, b: (r < 130) | (r + g + b > 600), 3, 4)
    wipe(img, [(72, 5), (86, 5), (86, 29), (72, 29)], lambda r, g, b: abs(r - b) < 45, 5, 4)
    wipe(img, [(72, 27), (86, 27), (86, 80), (72, 80)], lambda r, g, b: (r > 190) & (g < r - 40), 5, 4)
    star, name = t[1].split(" ", 1)
    put(img, t[2], 1, 87, 11, HEAVY, 10, (255, 240, 120), edge=(120, 20, 40))
    put(img, star, 1, 87, 63, ROUND, 8, WHITE, edge=(60, 40, 80))
    put(img, name, 1, 87, 75, HEAVY, 10, (255, 170, 250), edge=(70, 30, 80))


def heading(img, t, source):
    """キャスト and スタッフ: white letters with a dark rim over the picture"""
    x0, y0, x1, y1 = (120, 136, 204, 165) if source == "STR6001" else (115, 110, 203, 138)
    part = img[y0:y1, x0:x1]
    white = part.min(-1) > 232 if source == "STR6001" else (part.min(-1) > 200) & (part.max(-1) - part.min(-1) < 25)
    mask = np.zeros(img.shape[:2], np.uint8)
    mask[y0:y1, x0:x1] = white
    heal(img, cv2.dilate(mask, np.ones((5, 5), np.uint8)).astype(bool), 3)
    a, up = letters(t[1], HEAVY, 32)
    a = np.pad(a, 4)
    x, y = (x0 + x1 - a.shape[1]) // 2, y1 - 4 - up - 4
    paste(img, np.minimum(1, cv2.GaussianBlur(cv2.dilate(a, np.ones((5, 5))), (3, 3), 0)) * .7, x, y, (60, 60, 60))
    paste(img, a, x, y, (255, 255, 255))


STRIPES = [(255, 99, 99), (99, 115, 255), (255, 231, 107), (132, 140, 123), (198, 165, 255)]


def metamor_land(img, t, source):
    """BG118: the park's name in striped letters and the line above it"""
    old = img.copy()
    pink = (img[..., 0] > 200) & (img[..., 2] > 150) & (img[..., 1] < 225)
    mask = np.zeros(img.shape[:2], bool)
    mask[20:40, 38:284] = pink[20:40, 38:284]
    heal(img, cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool), 3)
    heart = np.array((255, 90, 123))
    img[inside(img, [(105, 46), (214, 46), (215, 66), (208, 79), (200, 87), (120, 87), (111, 79), (104, 66)])] = heart
    letters_at = [[(34, 78), (64, 78), (64, 100), (54, 103), (45, 109), (36, 119)],
                  [(66, 60), (86, 66), (95, 75), (98, 80), (98, 88), (88, 92), (80, 97), (70, 104)],
                  [(219, 81), (225, 74), (234, 65), (258, 68), (258, 86), (235, 97), (224, 94), (216, 88)],
                  [(262, 78), (294, 78), (294, 98), (286, 108), (273, 109), (271, 95), (265, 87)]]
    taken = np.zeros(img.shape[:2], bool)
    for p in letters_at:
        taken |= inside(img, p)
    # mint (104, 238, 188), white, or a mix of the two where the squares meet
    plain = (old[..., 1] > 228) & (abs((255 - old[..., 0]) * 67 / 151 - (255 - old[..., 2])) < 14) & ~taken
    for y, x in zip(*np.nonzero(taken)):           # the squares repeat every 16 pixels in a row
        row = [c for k in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6) if 0 <= (c := x + 16 * k) < 320 and plain[y, c] and abs(c - 160) > 60]
        if row:
            img[y, x] = np.median(old[y, row], axis=0)
    rest = (old.max(-1) - old.min(-1) < 30) & (old.min(-1) > 225) | (old[..., 2] < 140) & (old[..., 0] > 225) | (old[..., 2] > 225) & (old[..., 1] < 130)
    spots = np.zeros(img.shape[:2], np.uint8)
    for a, b, c, d in ((36, 100, 60, 120), (258, 86, 274, 114)):
        spots[b:d, a:c] = rest[b:d, a:c]
    heal(img, cv2.dilate(spots, np.ones((5, 5), np.uint8)).astype(bool) & ~taken, 3)
    # the edges that the letters hid: both wings, and the hair of the girl on the right
    for points, thick, ink in (([(88, 64), (96, 74)], 14, (66, 66, 66)), ([(231, 64), (223, 74)], 14, (66, 66, 66)),
                               ([(261, 87), (267, 92), (270, 99), (270, 107)], 5, (74, 57, 90))):
        line = cv2.polylines(np.zeros((960, 1280), np.uint8), [np.int32(points) * 4], False, 255, thick)
        paste(img, cv2.resize(line, (320, 240), interpolation=cv2.INTER_AREA) / 255, 0, 0, ink)
    put(img, t[1], 40, 280, 37, HEAVY, 15, (255, 235, 255), edge=(247, 57, 189), thick=2)
    for text, size, base in zip(t[2].split(), (28, 24), (67, 90)):
        a, up = letters(text, HEAVY, size, 104)
        a = np.pad(a, 3)
        x, y = round(160 - a.shape[1] / 2), base - up - 3
        paste(img, a * .8, x + 2, y + 2, (74, 24, 33))
        paste(img, cv2.dilate(a, np.ones((3, 3))), x, y, (255, 255, 255))
        ys = np.flatnonzero(a.any(1))
        rows = np.array([STRIPES[min(4, max(0, int((r - ys[0]) * 5 / len(ys))))] for r in range(len(a))], float)
        paste(img, a, x, y, np.repeat(rows[:, None], a.shape[1], 1))


KINDS = [
    (r"STR116$", preview), (r"BG118$", metamor_land), (r"BG139$", textbook), (r"BG50$", newspaper), (r"BG7$|STR6032", gate),
    (r"BG19$", street), (r"BG20$", timetable),
    (r"STR60[01]1$", heading), (r"STR703@", headline), (r"STR707@", visiting_card), (r"STR105@", film_poster),
    (r"STR301\d", music), (r"STR100\d", keywords), (r"BD@600t", trust), (r"BD@", attacks), (r"STR101\d$", flashing), (r"STR\d{3}$", place),
    (r"STR2000@(3|40|41250)", choice), (r"STR2000@e100", talk_sheet), (r"STR2000@fff0", hud_frame), (r"STR2000@4193d", forge), (r"STR2002", title_menu),
    (r"STR2003", save_menu), (r"STR2005|STR3001@i", format_card), (r"STR8000", clear_save), (r"STR9999", boot), (r"STR5001", swap),
    (r"STR5004", swap_text), (r"STR3001@[cd]", headings), (r"STR101@", cast), (r"STR6999", credits), (r"STR4\d\d0", profile),
    (r"BG(85|88|9\d|10[03])$", title_card), (r"BG10[69]$", end_card),
]


def draw(source):
    """the English picture, or None if the source has no text to change"""
    f = next((f for p, f in KINDS if re.match(p, source)), None)
    t = script().get(source.partition("@")[0] if source.startswith(("STR3001", "STR8000", "STR9999")) else source)
    if f is None:
        return None
    img = gfx.to_rgb(gfx.picture(source)).astype(float)
    f(img, t, source)
    return img.round().clip(0, 255).astype(np.uint8)


def stamp():
    h = hashlib.sha1()
    files = [Path(__file__), Path(gfx.__file__), Path(gfx.gfxdump.__file__), Path(gfx.fey.__file__),
             Path(transcript.__file__), *sorted((ROOT / "script/graphics").glob("*.tsv")),
             *sorted((ROOT / "fonts").glob("*.ttf")), *sorted((ROOT / "gfx/patches").glob("*.png"))]
    for p in files:
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def main(names=(), force=False):
    """draws everything (or `names`); returns the sources nothing draws"""
    OUT.mkdir(parents=True, exist_ok=True)
    mark = OUT / "stamp"
    if not names and not force and mark.exists():
        head, *saved = mark.read_text(encoding="utf-8").splitlines()
        if head == stamp() and all((OUT / f"{s}.png").exists() for s in set(gfx.pictures()) - set(saved)):
            return saved
    missing = []
    if not names:
        mark.unlink(missing_ok=True)
        for old in OUT.glob("*.png"):
            old.unlink()
    for s in names or gfx.pictures():
        img = draw(s)
        if img is None:
            missing.append(s)
        else:
            Image.fromarray(img).save(OUT / f"{s}.png")
    if not names:
        mark.write_text("\n".join([stamp(), *missing]), encoding="utf-8", newline="\n")
    return missing


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--force"]
    print("not drawn:", *main(args, "--force" in sys.argv[1:]))
