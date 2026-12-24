"""The formats in docs/re/ hold for the real discs (needs work/disc1 and work/disc2, made by tools/build.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import discdata  # noqa: E402
import fey  # noqa: E402
import scenes  # noqa: E402


def test_str_directory_covers_files():
    for disc in (1, 2):
        size = (discdata.tree(disc) / "STR.D").stat().st_size
        assert all(off + n <= size for off, n in discdata.str_dir(disc).values())


def test_every_scene_decodes_and_plays_known_clips():
    clips = discdata.voice_clips()
    all_scenes = scenes.scenes()
    assert len(all_scenes) == 127
    for fid, (_, b) in all_scenes.items():
        for _, op, args in scenes.decode(b):
            assert op != scenes.VOICE or scenes.word(args) in clips, fid


def test_voice_groups_inside_their_file():
    for cid, (f, sector, channel, size) in discdata.voice_clips().items():
        path = discdata.tree(discdata.voice_disc(f)) / f"S{f:03}.SXA"
        assert sector * discdata.XA_SECTOR < path.stat().st_size and channel < 32 and size, cid


def test_compression_roundtrip():
    b, pos, n = scenes.scenes()[101][1], 0, 0
    while (pos := b.find(b"FEY", pos)) >= 0:
        data, pos = fey.decompress(b, pos)
        assert fey.decompress(fey.compress(data), 0)[0] == data
        n += 1
    assert n == 8


def test_notes_written():
    index = (ROOT / "docs/re/README.md").read_text(encoding="utf-8")
    for name in ("files", "scenes", "voice", "text", "graphics"):
        assert f"{name}.md" in index and (ROOT / f"docs/re/{name}.md").exists()
