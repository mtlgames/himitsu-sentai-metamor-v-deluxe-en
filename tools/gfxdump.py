"""Render the discs' still graphics to PNG for the survey (docs/re/graphics.md): python -X utf8 tools/gfxdump.py OUT

OUT/bg/NNN.png      BG.D slots (1-based): 1-84 are 8bpp backgrounds, 85 on are 15-bit 320x240 pictures of three slots each
OUT/str/ID_OFF.png  8bpp FEY blocks of STR.D files (disc 2 only if new), palette from in front of them when there is one
OUT/still/ID.png    15-bit stills 4xxx/5xxx and 8bpp stills 6001-6036
OUT/raw/ID.png      uncompressed 2001-2005, 6000, 8000, 9999 as grey
OUT/battle/OFF.png  B.D blocks
Block widths are guessed from row similarity, so a few sheets may come out sheared.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import fey  # noqa: E402

GREY = np.repeat(np.arange(256, dtype=np.uint8)[:, None], 3, 1)
HASHED = (np.stack([np.arange(256) * k % 256 for k in (97, 57, 151)], 1) | 32).astype(np.uint8)  # near indexes differ
HASHED[0] = 0


def rgb15(b):
    v = np.frombuffer(b, "<u2")
    return np.stack([(v >> s & 31) * 255 // 31 for s in (0, 5, 10)], -1).astype(np.uint8)


def guess_width(b):
    v = np.frombuffer(b, np.uint8)
    score = {w: (v[w:] != v[:-w]).mean() for w in range(16, min(321, len(v) // 4), 4) if len(v) % w == 0}
    if not score:
        return 64
    best = min(score.values())
    return min(w for w, s in score.items() if s <= best * 1.04)


def paint(b, w=None, pal=None):
    w = w or guess_width(b)
    h = len(b) // w
    return Image.fromarray((HASHED if pal is None else pal)[np.frombuffer(b[:h * w], np.uint8).reshape(h, w)])


def looks_like_palette(b):
    v = np.frombuffer(b, "<u2")
    return len(b) == 512 and len(set(v.tolist())) > 24 and (v[1:] >> 15).mean() > .9


def blocks(b):
    pos = 0
    while (pos := b.find(b"FEY", pos)) >= 0:
        if b[pos + 3] not in (1, 2):
            pos += 3
            continue
        data, end = fey.decompress(b, pos)
        yield pos, data
        pos = end


def scene(job):
    out, disc, fid, off, size = job
    with open(discdata.tree(disc) / "STR.D", "rb") as f:
        f.seek(off)
        b = f.read(size)
    pal, n = None, 0
    for pos, data in blocks(b):
        if looks_like_palette(b[max(0, pos - 512):pos]):
            pal = rgb15(b[pos - 512:pos])
        paint(data, None, pal).save(out / f"str/{fid}_{pos:05x}.png")
        n += 1
    return n


def main(out):
    out = Path(out)
    for d in ("bg", "str", "still", "battle", "raw"):
        (out / d).mkdir(parents=True, exist_ok=True)
        for old in (out / d).glob("*.png"):
            old.unlink()
    dirs = {d: discdata.str_dir(d) for d in (1, 2)}
    files = {d: (discdata.tree(d) / "STR.D").read_bytes() for d in (1, 2)}
    where = {fid: (d, *dirs[d][fid]) for d in (2, 1) for fid in dirs[d]}

    def get(fid):
        d, off, size = where[fid]
        return files[d][off:off + size]

    pals = get(2000)
    bg = (discdata.tree(1) / "BG.D").read_bytes()
    slots = [bg[i:i + 0x10000] for i in range(0, len(bg), 0x10000)]
    for i in range(84):
        paint(slots[i], 256, rgb15(pals[0x3400 + i * 512:0x3600 + i * 512])).save(out / f"bg/{i + 1:03}.png")
    for i in range(84, len(slots), 3):
        a, b, c = (np.frombuffer(s, np.uint8) for s in slots[i:i + 3])
        if i in (105, 108):  # 8bpp, with the last two palettes; slot three repeats the right edge in 15-bit
            p = 0xDC00 + (i - 105) // 3 * 512
            img = np.concatenate([a.reshape(256, 256)[:240], b.reshape(256, 256)[:240, :64]], 1)
            paint(img.tobytes(), 320, rgb15(pals[p:p + 512])).save(out / f"bg/{i + 1:03}.png")
            continue
        c = c.reshape(256, 256)[:240, :128] if c[0x7800:].any() else c[:0x7800].reshape(240, 128)
        img = np.concatenate([a.reshape(256, 256)[:240], b.reshape(256, 256)[:240], c], 1)
        Image.fromarray(rgb15(img.tobytes()).reshape(240, 320, 3)).save(out / f"bg/{i + 1:03}.png")
    still_pals = get(6000)
    for fid in sorted(where):
        if 4010 <= fid < 5000 and fid % 10 == 0 or fid == 5001:
            strips = [get(fid + k) for k in range(3)]
            img = np.concatenate([rgb15(s[:w * 480]).reshape(240, w, 3) for s, w in zip(strips, (128, 128, 64))], 1)
            Image.fromarray(img).save(out / f"still/{fid}.png")
        elif 6001 <= fid <= 6036:
            i = fid - 6001
            paint(get(fid)[:76800], 256, rgb15(still_pals[i * 512:i * 512 + 512])).save(out / f"still/{fid}.png")
        elif fid in (2001, 2002, 2003, 2004, 2005, 6000, 8000, 9999):
            paint(get(fid), 128 if fid in (2005, 9999) else 256, GREY).save(out / f"raw/{fid}.png")
        elif fid in (5004, 5005):
            v = rgb15(get(fid))
            for w in (112, 128, 160, 184):
                Image.fromarray(v[:len(v) // w * w].reshape(-1, w, 3)).save(out / f"raw/{fid}_w{w}.png")
    jobs = [(out, d, fid, off, size) for fid, (d, off, size) in sorted(where.items())
            if fid in (1001, 2000, 3001, 6999) or 100 < fid < 1000]
    with ProcessPoolExecutor(6) as pool:
        print("STR.D blocks:", sum(pool.map(scene, jobs)))
    for pos, data in blocks((discdata.tree(1) / "B.D").read_bytes()):
        paint(data).save(out / f"battle/{pos:05x}.png")


if __name__ == "__main__":
    main(sys.argv[1])
