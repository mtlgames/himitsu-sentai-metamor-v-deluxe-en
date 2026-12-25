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


def test_jumps_land_on_opcodes():
    """a wrong opcode length hides whatever it swallows; only the menu's clips (8xxx) are played by no scene"""
    played = set()
    for fid, (_, b) in scenes.scenes().items():
        code = scenes.decode(b)
        starts = {pc for pc, *_ in code} | {0x10000}  # 0x10000: op 19's filler for an answer that can't happen
        played |= {scenes.word(a) for _, op, a in code if op == scenes.VOICE}
        for pc, op, args in code:
            if op in (scenes.GOTO, 0x19, 0x27, 0x30):
                after = pc + scenes.LENGTH[op]
                assert all(after + scenes.word(args[k:]) in starts for k in range(0, len(args), 2)), (fid, hex(pc))
    assert all(c // 1000 == 8 for c in set(discdata.voice_clips()) - played)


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


def test_battle_labels_fit_back():
    """compress_tight packs a noisy picture smaller than the game did; the quick packer does not"""
    b = (discdata.tree(1) / "B.D").read_bytes()
    data, _ = fey.decompress(b, 0x8E00)
    part = data[350 * 256:]
    tight, quick = fey.compress_tight(part), fey.compress_pairs(part)
    assert fey.decompress(tight)[0] == fey.decompress(quick)[0] == part
    assert len(tight) <= len(quick)


def test_notes_written():
    index = (ROOT / "docs/re/README.md").read_text(encoding="utf-8")
    for name in ("files", "scenes", "voice", "text", "graphics"):
        assert f"{name}.md" in index and (ROOT / f"docs/re/{name}.md").exists()
