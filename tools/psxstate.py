"""Main RAM and VRAM out of a PCSX-Redux savestate (protobuf, sometimes gzipped).

    python -X utf8 tools/psxstate.py STATE OUT     writes OUT.ram (2 MB, address 80000000) and OUT.vram.png (1024x512)
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

RAM, VRAM = (3, 1), (5, 3)  # protobuf field paths


def _varint(b, p):
    v = s = 0
    while True:
        c = b[p]
        p += 1
        v |= (c & 127) << s
        s += 7
        if c < 128:
            return v, p


def _field(b, path):
    p = 0
    while p < len(b):
        tag, p = _varint(b, p)
        kind = tag & 7
        if kind == 2:
            n, p = _varint(b, p)
            if tag >> 3 == path[0]:
                body = b[p:p + n]
                return body if len(path) == 1 else _field(body, path[1:])
            p += n
        elif kind == 0:
            _, p = _varint(b, p)
        else:
            p += {1: 8, 5: 4}[kind]
    raise KeyError(path)


def load(path):
    """(ram, vram) as bytes"""
    raw = Path(path).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = zlib.decompress(raw, 47)
    return _field(raw, RAM)[:0x200000], _field(raw, VRAM)[:0x100000]


if __name__ == "__main__":
    ram, vram = load(sys.argv[1])
    out = sys.argv[2]
    Path(out + ".ram").write_bytes(ram)
    v = np.frombuffer(vram, "<u2").reshape(512, 1024)
    Image.fromarray(np.stack([(v >> s & 31) * 255 // 31 for s in (0, 5, 10)], -1).astype(np.uint8)).save(out + ".vram.png")
