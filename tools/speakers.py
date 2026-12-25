"""Who speaks when, read from the scene code: the game opens and shuts each character's mouth by hand (docs/re/voice.md).

    python -X utf8 tools/speakers.py ID [ID..]     mouth timeline of those clips
Picture names come from script/pictures.tsv: 12 hex digits of the MD5 of its first 1024 packed bytes, who it shows.
"""
import hashlib
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import scenes  # noqa: E402

TALK, PICTURES, PICTURE_DATA, PICTURE_INFO = 0x14, 0x2000, 0x2A00, 0x2200
PANEL, HEAD_TO_PANEL, CLEAR, HEADS, JUMPS = 0x0D, 0x0E, 0x11, 0x1C, (0x19, 0x27, 0x30)
# how long each op holds the scene up, fitted so that open mouths fall on loud audio (197 clips)
SECONDS = {0x00: .2, 0x04: .7, 0x07: .7, 0x0D: .7, 0x0E: .7, 0x0F: .15, 0x11: .4, 0x12: .7, 0x14: .02, 0x1C: .5}
SHIFTS = np.arange(-1.5, 2.51, .05)


def names():
    rows = (discdata.ROOT / "script/pictures.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return dict(r.split("\t") for r in rows)


def picture(b, n, cast):
    """(panel 0 left, 1 right, 2 centre; who) of a scene's picture n (from 1); who is ? for a picture of nobody"""
    at = PICTURE_DATA + struct.unpack_from("<I", b, PICTURES + 4 * (n - 1))[0]
    return b[PICTURE_INFO + (n - 1) * 16 + 1], cast.get(hashlib.md5(b[at:at + 1024]).hexdigest()[:12], "?")


def timelines(b, cast):
    """[(clip id, [(start, end, who)], [everybody on screen])] in the scene's order; seconds from the clip's start, within
    about a second: align() fits them to the audio"""
    pictures = {}

    def pic(n):
        if n not in pictures:
            pictures[n] = picture(b, n, cast)
        return pictures[n]

    out, slots, waiting = [], ["?"] * 8, {}
    clip, now, open_ = None, 0.0, {}

    def shut(slot):
        if slot in open_:
            start, who = open_.pop(slot)
            clip[1].append((round(start, 2), round(now, 2), who))

    after_goto = False
    for pc, op, a in scenes.decode(b):
        if pc in waiting and after_goto:
            slots = waiting[pc]
        after_goto = op == scenes.GOTO
        nxt = pc + scenes.LENGTH[op]
        if op == scenes.GOTO or op in JUMPS:
            for k in range(0, len(a), 2):
                waiting.setdefault(nxt + scenes.word(a[k:]), list(slots))
        if op == PANEL or op == HEAD_TO_PANEL:
            side, who = pic(a[0] if op == PANEL else a[1])
            if side < 2:
                shut(side)
                slots[side] = who
        elif op == CLEAR:
            for side in (0, 1):
                if a[side] == 0xFF:
                    shut(side)
                    slots[side] = "?"
        elif op == HEADS:
            for i, n in enumerate(a[:6]):
                if n:
                    slots[2 + i] = "?" if n == 0xFF else pic(n)[1]
        elif op == scenes.VOICE:
            for s in list(open_):
                shut(s)
            clip, now = (scenes.word(a), [], set()), 0.0
            out.append(clip)
        elif op == scenes.WAIT and clip:
            now += scenes.word(a) / 30
        now += SECONDS.get(op, 0)
        if op == TALK and clip:
            for s, v in enumerate(a):
                if v in (0xFE, 0xFF):
                    shut(s)
                elif v and s not in open_:
                    open_[s] = now, slots[s]
        if clip:
            clip[2].update(w for w in slots if w != "?")
    if clip:
        for s in list(open_):
            shut(s)
    return [(c, sorted(m), sorted(w)) for c, m, w in out]


def align(mouths, voiced):
    """The mouth timeline moved onto the audio: each stretch gets its own shift, close to its neighbour's. voiced: one 0/1
    per 10 ms."""
    if not mouths:
        return []
    total = np.concatenate([[0], np.cumsum(voiced * 2 - 1)])  # +1 for each loud, -1 for each quiet moment

    def loud(a, b):
        a, b = (np.clip(((x + SHIFTS) * 100).astype(int), 0, len(voiced)) for x in (a, b))
        return total[b] - total[a]
    cost = np.abs(SHIFTS[:, None] - SHIFTS[None]) * 60
    best, back = -np.abs(SHIFTS) * 10, []
    for i, (start, end, _) in enumerate(mouths):
        gap = max(0, start - max((m[1] for m in mouths[:i]), default=start - .3))
        here = loud(start, end) - loud(start - min(gap, .5), start)
        step = best[None] - cost
        back.append(step.argmax(1))
        best = step.max(1) + here
    k, out = int(best.argmax()), []
    for (start, end, who), prev in zip(reversed(mouths), reversed(back)):
        out.append((round(max(0, start + SHIFTS[k]), 2), round(max(0, end + SHIFTS[k]), 2), who))
        k = prev[k]
    return out[::-1]


def all_clips():
    """{clip id: [(scene, mouth timeline, on screen)]} for every scene that plays it"""
    cast, out = names(), {}
    for fid, (_, b) in scenes.scenes().items():
        for cid, mouths, seen in timelines(b, cast):
            out.setdefault(cid, []).append((fid, mouths, seen))
    return out


if __name__ == "__main__":
    clips = all_clips()
    for cid in map(int, sys.argv[1:]):
        for fid, mouths, seen in clips.get(cid, []):
            print(cid, "scene", fid, "on screen:", *seen)
            for start, end, who in mouths:
                print(f"  {start:6.2f} {end:6.2f}  {who}")
