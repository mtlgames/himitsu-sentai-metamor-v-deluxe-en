"""Which palette the game draws each 8-bit picture with: finds the picture in the video memory of the savestates, then
the palette that turns one of its rows into pixels of the frame on screen.

    python -X utf8 tools/debug/findpal.py [STATE_GLOB]    writes work/gfx/palettes.json: {source: [[state, x, y, hex], ..]}
"""
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))
import gfx  # noqa: E402
import psxstate  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = 24  # pixels of a row that have to match
MIX = np.random.default_rng(1).integers(1, 1 << 62, RUN, dtype=np.uint64) | 1
PLACES = np.arange(0, 1024 - 255, 16)  # where a palette can start in a row


def probes(img):
    """up to 12 runs of RUN pixels with the most different values, from different rows"""
    out = []
    for row in img:
        best = max(((len(set(row[x:x + RUN].tolist())), x) for x in range(0, len(row) - RUN + 1, 4)), default=(0, 0))
        if best[0] > 4 and (row[best[1]:best[1] + RUN] != 0).all():
            out.append((best[0], row[best[1]:best[1] + RUN].tobytes()))
    return [r for _, r in sorted(out, reverse=True)[:12]]


def state(job):
    path, wanted = job
    try:
        _, vram = psxstate.load(path)
    except Exception:
        return []
    present = [(s, run) for s, runs in wanted.items() for run in runs if vram.find(run) >= 0]
    if not present:
        return []
    v = np.frombuffer(vram, "<u2").reshape(512, 1024) & 0x7FFF
    shown = np.lib.stride_tricks.sliding_window_view(v[:480, :320], RUN, 1).astype(np.uint64) @ MIX
    shown = np.unique(shown)
    hits, done = [], set()
    for source, run in present:
        if source in done:
            continue
        colours = v[:, PLACES[:, None] + np.frombuffer(run, np.uint8)]          # row, place, pixel
        for y, i in np.argwhere(np.isin(colours.astype(np.uint64) @ MIX, shown)):
            if len(set(colours[y, i].tolist())) > 4:
                x = int(PLACES[i])
                hits.append((source, path.stem, x, int(y), vram[(y * 1024 + x) * 2:(y * 1024 + x + 256) * 2].hex()))
                done.add(source)
    return hits


def main(pattern):
    wanted = {s: p for s in gfx.sources() if (pic := gfx.picture(s)) and pic.depth == 8 and (p := probes(pic.img))}
    states = [p for d in ("d1", "d2") for p in sorted((ROOT / "work/states" / d).glob(pattern)) if "film" not in p.stem]
    out = defaultdict(list)
    with ProcessPoolExecutor(8) as pool:
        for hits in pool.map(state, [(p, wanted) for p in states], chunksize=4):
            for s, name, x, y, pal in hits:
                if all(pal != h[3] for h in out[s]):
                    out[s].append([name, x, y, pal])
    path = ROOT / "work/gfx/palettes.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    for s in wanted:
        print(s, [h[:3] for h in out.get(s, [])][:4])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "*.sstate")
