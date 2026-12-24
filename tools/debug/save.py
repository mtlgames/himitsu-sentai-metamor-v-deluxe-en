"""Save editor: rewrites the slots of a memory card the game itself wrote (docs/re/save.md has the layout).

    python -X utf8 tools/debug/save.py BASE.mcd OUT.mcd [--slot N SCENE [EYECATCH]].. [--trust N] [--count N]
                                       [--unlock] [--keywords]
    python -X utf8 tools/debug/save.py BASE.mcd            print what the card holds

--slot puts a save (slots 1-18) at that scene's first (or n-th) eyecatch; without --slot the base's own saves are kept.
--trust sets all four trust values (the game's maximum is 700); --count the "times saved" number (maximum 99);
--unlock opens every profile and ending; --keywords marks all twelve keywords found.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import scenes  # noqa: E402

FRAME, BLOCK = 128, 0x2000
NAME = b"BISLPS-01626 MTMFIVE"
SLOTS, SLOT, SLOT_SIZE = 18, 0x300, 0x80
USED, EPISODE, PART, COUNT, DISC2 = 0x206, 0x218, 0x22A, 0x23C, 0x24E  # one byte per slot, for the list on screen
SEEN = 0x280  # 6 endings, then 20 profiles (the first profile is always open)
SUMMED = 0x2C  # bytes of a slot that count for its sum, stored at +0x2D
EYECATCH = 0x0A


def find(card):
    """offset of the game's block"""
    for i in range(1, 16):
        frame = card[i * FRAME:(i + 1) * FRAME]
        if frame[0] == 0x51 and frame[10:30] == NAME:
            return i * BLOCK
    raise ValueError("no save of this game on the card")


def eyecatch(scene, nth=1):
    """(bytecode address, its number, four background ids, the one shown, value of op 10) at the scene's n-th eyecatch"""
    bg, shown, op10 = [0] * 4, 0, 0
    for pc, op, args in scenes.decode(scenes.scenes()[scene][1]):
        if op == 0x0B:
            bg = list(struct.unpack(">4H", args))
        elif op == 0x00:
            shown = args[0]
        elif op == 0x10:
            op10 = args[0]
        elif op == EYECATCH:
            nth -= 1
            if not nth:
                return 0x80150000 + pc, args[0], bg, shown, op10
    raise ValueError(f"scene {scene} has no such eyecatch")


def put(save, n, scene, nth, trust=100, count=1, keywords=False):
    """a new save in slot n (0-17)"""
    addr, part, bg, shown, op10 = eyecatch(scene, nth)
    s = bytearray(SLOT_SIZE)
    struct.pack_into("<4HIHH4H", s, 0, *[trust] * 4, addr, scene, shown, *bg)
    s[0x18:0x24] = bytes([keywords] * 12)
    s[0x24:0x2D] = bytes([scene // 100, part, 1, 0, 0, 0, op10, 0, count])
    save[SLOT + n * SLOT_SIZE:SLOT + (n + 1) * SLOT_SIZE] = s
    save[USED + n] = 1


def refresh(save):
    """list bytes and sums from the slots"""
    for n in range(SLOTS):
        s = SLOT + n * SLOT_SIZE
        if save[USED + n] == 1:
            save[EPISODE + n], save[PART + n], save[COUNT + n] = save[s + 0x24], save[s + 0x25], save[s + 0x2C]
            save[DISC2 + n] = save[s + 0x24] in (0, 4, 5, 6)
            save[s + 0x2D] = sum(save[s:s + SUMMED]) & 0xFF


def show(save):
    for n in range(SLOTS):
        s = save[SLOT + n * SLOT_SIZE:SLOT + (n + 1) * SLOT_SIZE]
        if save[USED + n]:
            ok = "ok" if s[0x2D] == sum(s[:SUMMED]) & 0xFF else "BAD SUM"
            print(f"slot {n + 1}: scene {struct.unpack_from('<H', s, 12)[0]} eyecatch {s[0x25]} trust "
                  f"{struct.unpack_from('<4H', s)} keywords {sum(s[0x18:0x24])} saved {s[0x2C]} times, {ok}")
    print("endings", list(save[SEEN:SEEN + 6]), "profiles", sum(save[SEEN + 6:SEEN + 26]) + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--slot", nargs="+", type=int, action="append", default=[], metavar="N SCENE")
    ap.add_argument("--trust", type=int, default=100)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--unlock", action="store_true")
    ap.add_argument("--keywords", action="store_true")
    a = ap.parse_args(argv)
    card = bytearray(Path(a.base).read_bytes())
    at = find(card)
    save = card[at:at + BLOCK]
    for n, scene, *nth in a.slot:
        if not 1 <= n <= SLOTS:
            ap.error("slots are 1-18")
        put(save, n - 1, scene, *(nth or [1]), a.trust, a.count, a.keywords)
    if a.unlock:
        save[SEEN:SEEN + 26] = bytes([1] * 26)
    refresh(save)
    show(save)
    if a.out:
        card[at:at + BLOCK] = save
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(card)


if __name__ == "__main__":
    main()
