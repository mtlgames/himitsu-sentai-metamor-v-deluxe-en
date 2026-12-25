"""Decode the voice clips and the movies' sound to WAV for transcription (docs/re/voice.md): work/voice/ID.wav, 16 kHz mono.

    python -X utf8 tools/voice.py          every clip, every battle film (film_ID.wav) and the opening (met.wav)
"""
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402

OUT = discdata.ROOT / "work/voice"
SECTOR, CHANNELS = discdata.XA_SECTOR, 32
SYNC = b"\0" + b"\xff" * 10 + b"\0" + b"\0\0\0\2"  # raw-sector header; the players here ignore the address in it


def is_audio(sector):
    return sector[2] & 4


def clip_sectors(cid, clips=None):
    """(path of its SXA file, [sector numbers])"""
    f, first, channel, size = (clips or discdata.voice_clips())[cid]
    path = discdata.tree(discdata.voice_disc(f)) / f"S{f:03}.SXA"
    return path, [first + channel + i * CHANNELS for i in range(size // SECTOR)]


def write_wav(sectors, path):
    """XA audio sectors (2336 bytes, one channel) -> 16 kHz mono WAV through ffmpeg's psxstr reader"""
    body = b"".join(SYNC + s + bytes(2352 - len(SYNC) - len(s)) for s in sectors)
    head = b"RIFF" + struct.pack("<I", len(body) + 36) + b"CDXAfmt " + struct.pack("<I", 16) + bytes(16)
    head += b"data" + struct.pack("<I", len(body))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", "-", "-vn", "-ac", "1", "-ar", "16000", str(path)],
                   input=head + body, check=True)


def dump_clip(cid, clips):
    path, numbers = clip_sectors(cid, clips)
    with open(path, "rb") as f:
        sectors = []
        for n in numbers:
            f.seek(n * SECTOR)
            sectors.append(f.read(SECTOR))
    write_wav(sectors, OUT / f"{cid}.wav")


def dump_movie(name, path, first=0, count=None):
    with open(path, "rb") as f:
        f.seek(first * SECTOR)
        b = f.read(-1 if count is None else count * SECTOR)
    write_wav([s for s in (b[i:i + SECTOR] for i in range(0, len(b), SECTOR)) if is_audio(s)], OUT / f"{name}.wav")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clips, films = discdata.voice_clips(), discdata.films()
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda c: dump_clip(c, clips), clips))
        list(pool.map(lambda f: dump_movie(f"film_{f}", discdata.tree(films[f][0]) / "BM.1", *films[f][1:]), films))
    dump_movie("met", discdata.tree(1) / "MET.1")
    print(f"{len(clips)} clips, {len(films)} battle films and the opening in {OUT}")


if __name__ == "__main__":
    main()
