"""Scene bytecode of the STR.D scene files (docs/re/scenes.md).

    python -X utf8 tools/scenes.py            every scene: size, voice clips, next scenes; then clips no scene plays
    python -X utf8 tools/scenes.py ID [ID..]  listing of those scenes
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402

# opcode -> total length; from running each handler of the interpreter (800207c8), then checked by decoding every scene
LENGTH = {
    0x00: 2, 0x01: 1, 0x02: 1, 0x03: 1, 0x04: 7, 0x05: 3, 0x06: 2, 0x07: 4, 0x08: 4, 0x09: 1, 0x0A: 2, 0x0B: 9, 0x0C: 3,
    0x0D: 3, 0x0E: 3, 0x0F: 4, 0x10: 2, 0x11: 5, 0x12: 2, 0x13: 2, 0x14: 9, 0x15: 5, 0x16: 2, 0x17: 2, 0x18: 1, 0x19: 9,
    0x1A: 2, 0x1B: 1, 0x1C: 7, 0x1D: 2,0x1E: 1, 0x1F: 9, 0x20: 1, 0x21: 3, 0x22: 1, 0x23: 1, 0x24: 2, 0x25: 2, 0x26: 8,
    0x27: 46, 0x28: 1, 0x29: 4, 0x2A: 1, 0x2B: 3, 0x2C: 1, 0x2D: 2, 0x2E: 2, 0x2F: 2, 0x30: 7, 0x31: 1, 0x32: 3, 0x33: 3,
    0x34: 4, 0x36: 2, 0x37: 2, 0x38: 3, 0x39: 3, 0x3A: 3, 0x3B: 1, 0x3C: 15, 0x3D: 2, 0x3E: 1, 0x40: 12, 0x41: 4, 0x42: 1,
    0x43: 1, 0x44: 1, 0x45: 1, 0x46: 1, 0xFF: 1}
WAIT, VOICE, GOTO, NEXT, NEXT_IF, END = 0x05, 0x21, 0x0C, 0x33, 0x34, 0xFF
CODE_END = 0x2000


def is_scene(fid):
    return 100 < fid < 1000


def scenes():
    """{scene id: (disc, bytes)}; a scene on both discs is listed once, from disc 1"""
    out = {}
    for disc in (2, 1):
        data = (discdata.tree(disc) / "STR.D").read_bytes()
        for fid, (off, size) in discdata.str_dir(disc).items():
            if is_scene(fid):
                out[fid] = disc, data[off:off + size]
    return dict(sorted(out.items()))


def decode(b):
    """[(offset, opcode, argument bytes)] up to the zero padding"""
    end = min(CODE_END, len(b))
    while end and not b[end - 1]:
        end -= 1
    pc, out = 0, []
    while pc < end:
        op = b[pc]
        if op not in LENGTH:
            raise ValueError(f"unknown opcode {op:02x} at {pc:#x}")
        out.append((pc, op, b[pc + 1:pc + LENGTH[op]]))
        pc += LENGTH[op]
    return out


def word(args):
    return int.from_bytes(args[:2], "big")


def main(ids):
    all_scenes = scenes()
    if ids:
        for fid in ids:
            for pc, op, args in decode(all_scenes[fid][1]):
                print(f"{fid} {pc:04x}  {op:02x} {args.hex(' ')}")
        return
    clips, played = discdata.voice_clips(), {}
    for fid, (disc, b) in all_scenes.items():
        try:
            code = decode(b)
        except ValueError as e:
            print(fid, "ERROR", e)
            continue
        voices = [word(a) for _, op, a in code if op == VOICE]
        for v in voices:
            played.setdefault(v, []).append(fid)
        wait = sum(word(a) for _, op, a in code if op == WAIT)
        nxt = [word(a[op == NEXT_IF:]) for _, op, a in code if op in (NEXT, NEXT_IF)]
        print(f"{fid} disc {disc} ops {len(code)} wait {wait / 60:.0f}s voice {voices} next {nxt}")
    print("clips played by no scene:", sorted(set(clips) - set(played)))
    print("scene clips not in the table:", {v: s for v, s in played.items() if v not in clips})


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
