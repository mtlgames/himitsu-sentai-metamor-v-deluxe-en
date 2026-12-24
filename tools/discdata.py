"""Tables in the EXE that index the big data files: STR.D (scenes, graphics) and Snnn.SXA (voice clips).

    python -X utf8 tools/discdata.py      print a summary of both
Formats: docs/re/files.md, docs/re/voice.md.
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE_BASE = 0x8000F800  # RAM address of file offset 0; both discs carry the same EXE
STR_DIR = {1: (0x80059DD0, 0x9A), 2: (0x8005A508, 0xBD)}
VOICE_DIR, VOICE_FILES = 0x8005E6DC, 8
XA_SECTOR = 2336
XA_SECONDS = 4032 / 18900  # one mono 18.9 kHz sector


def tree(disc):
    return ROOT / f"work/disc{disc}/tree"


def exe():
    return (tree(1) / "SLPS_016.26").read_bytes()


def str_dir(disc, b=None):
    """{file id: (offset, size)} in that disc's STR.D"""
    b = b or exe()
    addr, n = STR_DIR[disc]
    rows = (struct.unpack_from("<HHII", b, addr - EXE_BASE + i * 12) for i in range(n))
    return {i: (off, size) for i, _, off, size in rows}


def voice_clips(b=None):
    """{clip id: (file number, first sector of its group, channel, bytes in its channel)}"""
    b = b or exe()

    def u32(a):
        return struct.unpack_from("<I", b, a - EXE_BASE)[0]
    out = {}
    for f in range(VOICE_FILES):
        groups, clips, count = (u32(VOICE_DIR + f * 12 + k) for k in (0, 4, 8))
        for i in range(count & 0xFF):
            cid, _, size = (u32(clips + i * 12 + k) for k in (0, 4, 8))
            out[cid] = (f + 1, u32(groups + i // 32 * 4) // XA_SECTOR, i % 32, size)
    return out


def voice_disc(file_no):
    return 2 if file_no in (4, 5, 6) else 1


if __name__ == "__main__":
    for d in (1, 2):
        print(f"disc {d}: {len(str_dir(d))} files in STR.D")
    clips = voice_clips()
    for f in range(1, VOICE_FILES + 1):
        own = [c for c in clips.values() if c[0] == f]
        print(f"S{f:03}.SXA (disc {voice_disc(f)}): {len(own)} clips")
