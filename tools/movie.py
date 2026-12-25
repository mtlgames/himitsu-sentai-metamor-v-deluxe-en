"""Put the English credits and song lines into the opening movie (MET.1, the same file on both discs).

    python -X utf8 tools/movie.py            -> work/movie/MET.1 (about a minute; does nothing if it is up to date)
    python -X utf8 tools/movie.py --draw     only the changed frames, as work/movie/en/ITEM/NUMBER.png
The movie is 24-bit, so the subtitle hook cannot draw on it. Texts: MET_* of script/graphics/credits.tsv, met_* of
script/voice/movies.tsv. jPSXdec 2.0 (tools/jpsxdec) unpacks the frames and re-encodes the ones that change.
"""
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import letter  # noqa: E402
import transcript  # noqa: E402
from letter import HEAVY, TIGHT, letters, paste, width  # noqa: E402

ROOT = discdata.ROOT
WORK = ROOT / "work/movie"
JAR = ROOT / "tools/jpsxdec/jpsxdec_v2.0/jpsxdec.jar"
ITEMS = {0: (0, 30), 2: (2848, 15), 4: (16832, 15)}  # jPSXdec's number of each film: its first sector, frames a second
SECTOR = 2336
WHITE = 245

# Film 2: still pictures. (first frame, last, a frame of the same picture without text, column of the names,
#                         [(row of credits.tsv, middle of its first line)], rows from name to name)
STILLS = [
    (38, 127, 37, 122, [(2, 120)], 24),
    (139, 263, 37, 130, [(3, 39), (4, 63), (5, 87), (6, 111), (7, 135)], 24),
    (288, 379, 287, 142, [(8, 39), (9, 87), (10, 111), (11, 135), (12, 159), (13, 183)], 24),
    (405, 484, 404, 92, [(14, 39)], 24),
    (513, 580, 512, 177, [(15, 39)], 24),
    (609, 720, 608, 126, [(16, 39), (17, 87), (18, 135)], 24),
    (737, 826, 736, 112, [(19, 27), (20, 111), (21, 132), (22, 153), (23, 174)], 21),
    (844, 934, 843, 150, [(24, 39), (25, 87), (26, 135)], 24),
    (955, 1048, 954, 90, [(27, 108)], 24),
    (1067, 1140, 1066, 148, [(28, 120)], 24),
    (1276, 1386, 1275, 124, [(29, 108)], 24)]
FADE = 1376                                        # from here film 2 goes dark

# Film 4: moving pictures. (row, first and last frame that can have the text, box of the Japanese, names' column, first name's middle, step)
MOVING = [
    (30, 49, 88, (28, 104, 262, 138), 144, 120, 24), (32, 281, 316, (24, 102, 282, 136), 175, 120, 24),
    (33, 362, 402, (36, 100, 262, 160), 137, 117, 26), (34, 401, 424, (36, 74, 270, 160), 143, 90, 26),
    (40, 666, 697, (60, 104, 268, 136), 148, 120, 24), (41, 1054, 1079, (30, 106, 296, 138), 148, 121, 24),
    (42, 1201, 1228, (54, 104, 292, 138), 120, 121, 24), (43, 1261, 1294, (54, 104, 272, 138), 122, 120, 24),
    (44, 1408, 1455, (36, 104, 286, 138), 106, 121, 24)]
# the five girls: (row, first, last, box of the Japanese)
# each range stops before the next picture cuts in: past it the fade guess draws the name on the wrong girl
GIRLS = [(35, 443, 460, (146, 146, 300, 214)), (36, 463, 484, (28, 146, 182, 214)), (37, 485, 510, (132, 146, 304, 214)),
         (38, 515, 548, (26, 146, 194, 214)), (39, 555, 593, (136, 146, 308, 214))]


def jpsxdec(*args):
    r = subprocess.run(["java", "-jar", str(JAR), *map(str, args)], cwd=WORK, capture_output=True, text=True, errors="replace")
    log = r.stdout + r.stderr
    if r.returncode or "does not fit" in log or "too detailed" in log or "Error" in log:
        (WORK / "jpsxdec.log").write_text(log, encoding="utf-8")
        raise SystemExit(f"jPSXdec failed: {log[-600:]}")
    return log


def unpack():
    """the frames of the original as PNG"""
    if (WORK / "ja/done").exists():
        return
    shutil.rmtree(WORK / "ja", ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    jpsxdec("-f", discdata.tree(1) / "MET.1", "-x", "ja.idx")
    for i in ITEMS:
        jpsxdec("-x", "ja.idx", "-i", i, "-dir", f"ja/{i}", "-vf", "png", "-quality", "high", "-noaud")
    (WORK / "ja/done").write_text("")


def frame(item, k):
    path = next((WORK / f"ja/{item}").glob(f"*[[]{k:0{3 if item == 0 else 4}d}].png"))
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)[..., ::-1].astype(float)


def soft(img, text, x, base, size, alpha=1.0, name=TIGHT, ink=WHITE, room=None):
    """white letters with a soft dark rim, as in the original"""
    a, up = letters(text, name, size, room)
    a = np.pad(a, 4)
    x, y = round(x) - 4, base - up - 4
    rim = np.minimum(1, cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3))), (5, 5), 0) * 1.1)
    paste(img, rim * .75 * alpha, x, y, (16, 16, 20))
    paste(img, a * alpha, x, y, (ink,) * 3)


def credit(img, row, nx, middle, step, alpha=1.0):
    """`Role: Name, Name` with the role left of column nx and the names below each other"""
    role, _, names = letter.script()["MET"][row].partition(": ")
    names = names.split(", ")
    room, lines = nx - 8 - 18, [role]
    if width(role, TIGHT, 15) > room and " " in role:
        cut = min((k for k, c in enumerate(role) if c == " "), key=lambda k: abs(k - len(role) / 2))
        lines = [role[:cut], role[cut + 1:]]
    at = middle + (step * (len(names) - 1) // 2 if row in (33, 34) else 0)
    for k, line in enumerate(lines):
        w = min(room, width(line, TIGHT, 15))
        soft(img, line, nx - 8 - w, at + 5 + 13 * k - (6 if len(lines) == 2 else 0), 15, alpha, room=room)
    for k, name in enumerate(names):
        soft(img, name, nx, middle + 7 + step * k, 21, alpha, room=306 - nx)


def still(k):
    """frame k of film 2 in English, or None"""
    for first, last, clean, nx, rows, step in STILLS:
        if first <= k <= last:
            img = frame(2, clean)
            for row, middle in rows:
                credit(img, row, nx, middle, step)
            if k > FADE:
                img *= frame(2, k)[16:60, 16:200].mean() / frame(2, FADE)[16:60, 16:200].mean()
            return img
    return None


# how bright a letter stays at its darkest: low on dark scenes, above the grey ground (170) and the still pictures on others
BRIGHT = {30: 80, 42: 110, 43: 110, 40: 195, 41: 150, 44: 110}


def japanese(row, first, last, box):
    """the letters of a caption: what stays white while the picture behind it moves"""
    x0, y0, x1, y1 = box
    n = last - first
    middle = range(first + round(n * .3), first + round(n * .7) + 1)
    low = np.min([frame(4, k)[y0:y1, x0:x1].min(-1) for k in middle], axis=0)
    out = np.zeros((240, 320), np.uint8)
    out[y0:y1, x0:x1] = low > BRIGHT.get(row, 195)
    return out


def erase(img, mask):
    """(picture without the letters, how strongly they were there: 0 to 1)"""
    if not mask.any():
        return img, 0
    clean = cv2.inpaint(img.round().clip(0, 255).astype(np.uint8), cv2.dilate(mask, np.ones((7, 7), np.uint8)), 3, cv2.INPAINT_TELEA).astype(float)
    core = cv2.erode(mask, np.ones((2, 2), np.uint8)).astype(bool)
    behind, seen = clean[core].min(-1), img[core].min(-1)
    dark = behind < 190                            # white behind white says nothing
    if dark.sum() < 20:
        return clean, 1
    alpha = float(np.median((seen[dark] - behind[dark]) / (WHITE - behind[dark])))
    return (clean, 1.0 if alpha > .8 else alpha) if alpha > .07 else (img, 0)


def moving(task):
    """[(number, picture)] of film 4 for one caption or, where two follow each other closely, for a group of them"""
    done = {}
    for row, first, last, box, *place in task:
        mask = japanese(row, first, last, box)
        found = {k: erase(done.get(k, (frame(4, k), []))[0], mask) for k in range(first, last + 1)}
        full = [k for k, (_, alpha) in found.items() if alpha == 1]
        for k, (img, alpha) in found.items():
            if full and full[0] < k < full[-1]:    # it fades in and out once
                alpha = 1
            if alpha:
                done[k] = (img, done.get(k, (None, []))[1] + [(row, box, place, alpha)])
    for k, (img, texts) in done.items():
        for row, box, place, alpha in texts:
            if place:
                credit(img, row, *place, alpha)
                continue
            role, name = letter.script()["MET"][row].split(": ")
            x0, x1 = box[0], box[2]
            for text, base, size in ((role, 162, 16), (name, 187, 23)):
                w = min(x1 - x0, width(text, HEAVY, size))
                soft(img, text, (x0 + x1 - w) / 2, base, size, alpha, HEAVY, 252, x1 - x0)
    return [(4, k, img) for k, (img, _) in done.items()]


def company(k):
    """the publisher's name under its logo, in film 0"""
    img = frame(0, k)
    paper = np.median(img[160:200, 100:220].reshape(-1, 3), axis=0)
    if paper.max() < 6:
        return None
    img[129:156, 28:292] = paper
    a, up = letters(letter.script()["MET"][1], HEAVY, 21, 254)
    paste(img, a, 160 - a.shape[1] // 2, 150 - up, (0, 0, 0))
    return img


def song():
    """{(film, frame): lines of the song}"""
    out = {}
    for r in transcript.read(ROOT / "script/voice/movies.tsv"):
        if not r["id"].startswith("met_") or not r["en"]:
            continue
        start, end = float(r["start"]), float(r["end"]) + .4
        pages = [page.replace("\n", " ") for page in r["en"].replace("\\n", "\n").split("|")]
        total, t = sum(map(len, pages)), start
        for page in pages:
            until = t + (end - start) * len(page) / total
            if width(page, TIGHT, 18) > 296:
                spaces = [k for k, c in enumerate(page) if c == " "]
                cut = min(spaces, key=lambda k: abs(width(page[:k], TIGHT, 18) - width(page[k:], TIGHT, 18)))
                page = page[:cut] + "\n" + page[cut + 1:]
            for item, (sector, rate) in ITEMS.items():
                for k in range(round((t - sector / 150) * rate), round((until - sector / 150) * rate)):
                    out[item, k] = page.split("\n")
            t = until
    return out


def sing(img, lines):
    for k, line in enumerate(lines):
        base = 228 - 16 * (len(lines) - 1 - k)
        letter.put(img, line, 8, 312, base, TIGHT, 18, (255, 246, 190), edge=(16, 16, 24), thick=1)


def finish(job):
    item, k, img, lines = job
    old = frame(item, k)
    img = old.copy() if img is None else img
    if lines:
        sing(img, lines)
    img = img.round().clip(0, 255).astype(np.uint8)
    if not (abs(img - old) > 2).any():
        return None
    cv2.imencode(".png", img[..., ::-1])[1].tofile(WORK / f"en/{item}/{k:04d}.png")
    return item, k


def draw():
    """writes every changed frame; returns [(film, frame)]"""
    unpack()
    shutil.rmtree(WORK / "en", ignore_errors=True)
    for i in ITEMS:
        (WORK / f"en/{i}").mkdir(parents=True)
    lines = song()
    pairs = [[MOVING[0]], [MOVING[1]], MOVING[2:4], *([m] for m in MOVING[4:]), GIRLS[:3], GIRLS[3:]]
    with ProcessPoolExecutor(6) as pool:
        new = {(4, k): img for part in pool.map(moving, pairs) for _, k, img in part}
        new |= {(2, k): img for k, img in zip(range(1387), pool.map(still, range(1387), chunksize=40)) if img is not None}
        new |= {(0, k): img for k, img in zip(range(230), pool.map(company, range(230), chunksize=20)) if img is not None}
        count = {i: len(list((WORK / f"ja/{i}").glob("*.png"))) for i in ITEMS}
        jobs = [(i, k, new.get((i, k)), lines.get((i, k))) for i, k in sorted(new.keys() | lines.keys()) if 0 <= k < count[i]]
        return [r for r in pool.map(finish, jobs, chunksize=20) if r]


def stamp():
    h = hashlib.sha1()
    for p in (Path(__file__), ROOT / "tools/letter.py", ROOT / "script/graphics/credits.tsv", ROOT / "script/voice/movies.tsv"):
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def build():
    """work/movie/MET.1 with the English frames"""
    out, mark = WORK / "MET.1", WORK / "stamp"
    if out.exists() and mark.exists() and mark.read_text() == stamp():
        return out
    changed = draw()
    mark.unlink(missing_ok=True)
    old = (discdata.tree(1) / "MET.1").read_bytes()
    starts = [sector * SECTOR for sector, _ in ITEMS.values()] + [len(old)]

    def replace(n, i):                             # each film as a file of its own, so that all three run at once
        part = WORK / f"film{i}.str"
        part.write_bytes(old[starts[n]:starts[n + 1]])
        # whole frames: <partial-replace> keeps old blocks at the wrong quantiser, so the picture comes out pale
        rows = [f'<replace frame="{k}">en/{i}/{k:04d}.png</replace>' for item, k in changed if item == i]
        (WORK / f"replace{i}.xml").write_text("\n".join(['<?xml version="1.0"?>', '<str-replace version="0.3">', *rows, "</str-replace>"]),
                                              encoding="utf-8")
        jpsxdec("-f", part.name, "-x", f"film{i}.idx")
        jpsxdec("-x", f"film{i}.idx", "-i", 0, "-replaceframes", f"replace{i}.xml")
        return part.read_bytes()
    with ThreadPoolExecutor(3) as pool:
        new = b"".join(pool.map(replace, range(3), ITEMS))
    if len(new) != len(old):
        raise SystemExit("the movie changed its size")
    out.write_bytes(new)
    mark.write_text(stamp())
    return out


if __name__ == "__main__":
    print(len(draw()), "frames changed") if "--draw" in sys.argv else print(build())
