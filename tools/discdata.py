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
FILM_DIR = {1: (0x8005E74C, 66), 2: (0x8005E95C, 59)}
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


def str_files(disc):
    """{file id: bytes} of that disc's STR.D, in file order"""
    data = (tree(disc) / "STR.D").read_bytes()
    return {i: data[off:off + size] for i, (off, size) in str_dir(disc).items()}


def pack_str(disc, files, exe_bytes):
    """(STR.D, EXE with that disc's table rewritten). files: every id in str_files() order. Run it for both discs on
    the same EXE: each disc's copy carries both tables."""
    addr, n = STR_DIR[disc]
    old = str_dir(disc, exe_bytes)
    if list(files) != list(old) or len(files) != n:
        raise ValueError(f"disc {disc}: ids or their order differ from the table")
    data, exe_out = bytearray(), bytearray(exe_bytes)
    for row, b in enumerate(files.values()):
        b += bytes(-len(b) % 2048)  # rows are whole sectors
        struct.pack_into("<II", exe_out, addr - EXE_BASE + row * 12 + 4, len(data), len(b))
        data += b
    return bytes(data), bytes(exe_out)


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


def films(b=None):
    """{film name: (disc, first sector, sectors)} of the battle movies in BM.1. The name is the id; 7 ids stand for another
    film on disc 2, which is named "IDd2" here"""
    b, out = b or exe(), {}
    for disc in (1, 2):
        addr, n = FILM_DIR[disc]
        rows = [struct.unpack_from("<II", b, addr - EXE_BASE + i * 8) for i in range(n)]
        size = (tree(disc) / "BM.1").stat().st_size
        rows = sorted((off, fid) for fid, off in rows)
        for (off, fid), (end, _) in zip(rows, rows[1:] + [(size, 0)]):
            count, name = (end - off) // XA_SECTOR, str(fid)
            if name in out:
                if film_bytes(*out[name]) == film_bytes(disc, off // XA_SECTOR, count):
                    continue
                name += "d2"
            out[name] = disc, off // XA_SECTOR, count
    return dict(sorted(out.items()))


def film_ids(disc):
    addr, n = FILM_DIR[disc]
    return [struct.unpack_from("<I", exe(), addr - EXE_BASE + i * 8)[0] for i in range(n)]


def film_bytes(disc, first, count):
    with open(tree(disc) / "BM.1", "rb") as f:
        f.seek(first * XA_SECTOR)
        return f.read(count * XA_SECTOR)


def voice_disc(file_no):
    return 2 if file_no in (4, 5, 6) else 1


if __name__ == "__main__":
    for d in (1, 2):
        print(f"disc {d}: {len(str_dir(d))} files in STR.D")
    clips = voice_clips()
    for f in range(1, VOICE_FILES + 1):
        own = [c for c in clips.values() if c[0] == f]
        print(f"S{f:03}.SXA (disc {voice_disc(f)}): {len(own)} clips")
