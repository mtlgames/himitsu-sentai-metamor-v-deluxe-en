"""Phase 4: every text of the game is in script/, and what was decoded encodes back to the original bytes."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import discdata  # noqa: E402
import fey  # noqa: E402
import gfxdump  # noqa: E402
import transcribe  # noqa: E402
import transcript  # noqa: E402
import voice  # noqa: E402

SCRIPT = discdata.ROOT / "script"
GRAPHICS = [r for p in sorted((SCRIPT / "graphics").glob("*.tsv")) for r in transcript.read(p)]
VOICE = [r for p in sorted((SCRIPT / "voice").glob("*.tsv")) for r in transcript.read(p)]
LONGEST_GAP = 1.5  # seconds of sound with no line; longer ones must be in script/voice_gaps.txt with a reason


@pytest.fixture(scope="module")
def files():
    return {**discdata.str_files(1), **discdata.str_files(2)}


def sources():
    """where each graphics text comes from: "FILE@offset" for STR.D files, BG.. BD.. MET for the others"""
    return sorted({r["id"].rsplit("_", 1)[0].removeprefix("STR") for r in GRAPHICS})


def test_ids_unique_and_japanese_filled():
    ids = [r["id"] for r in GRAPHICS + VOICE]
    assert len(ids) == len(set(ids))
    assert not [r["id"] for r in GRAPHICS + VOICE if not r["ja"].strip()]


@pytest.mark.parametrize("path", sorted(SCRIPT.rglob("*.tsv")), ids=lambda p: p.name)
def test_script_files_roundtrip(path, tmp_path):
    rows = transcript.read(path)
    transcript.write(tmp_path / "x.tsv", rows, list(rows[0]))
    assert (tmp_path / "x.tsv").read_bytes() == path.read_bytes()


def test_exe_strings_roundtrip_and_nothing_missed():
    b, known = discdata.exe(), []
    for r in transcript.read(SCRIPT / "exe.tsv"):
        at = int(r["id"], 16) - 0x8000F800
        raw = b[at:b.index(b"\0", at)]
        assert raw.decode("cp932") == r["ja"] and r["ja"].encode("cp932") == raw
        known.append((at, at + len(raw)))
    # Shift-JIS runs of 4+ kana or kanji elsewhere: only the debug menus and the debug font's digits (docs/re/text.md)
    known += [(0x80010018 - 0x8000F800, 0x80010310 - 0x8000F800), (0x80012440 - 0x8000F800, 0x80012480 - 0x8000F800)]
    runs = [m.start() for m in re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40\x5b]){4,}", b)]
    assert not [hex(p + 0x8000F800) for p in runs if not any(s <= p < e for s, e in known)]


def test_text_pictures_exist_and_repack(files):
    bd = (discdata.tree(1) / "B.D").read_bytes()
    for source in sources():
        name, _, at = source.partition("@")
        if name.startswith("BG"):
            assert 0 < int(name[2:]) <= 174
        elif name != "MET":
            b = bd if name == "BD" else files[int(name)]
            if at:
                data, end = fey.decompress(b, int(at, 16))
                assert data and fey.decompress(fey.compress(data))[0] == data, source


def test_every_location_plate_is_listed(files):
    size = (120 * 16).to_bytes(4, "little")  # in the block header: only blocks that say so need unpacking
    plates = {n for n, b in files.items() if n < 900 for m in re.finditer(b"FEY[\x01\x02]" + re.escape(size), b)
              if len(fey.decompress(b, m.start())[0]) == 120 * 16}
    assert plates and plates <= {int(s) for s in sources() if s.isdigit()}


def test_every_story_choice_is_listed(files):
    choices = {p for p, x in gfxdump.blocks(files[2000]) if len(x) == 160 * 32}
    assert choices == {int(s[5:], 16) for s in sources() if s.startswith("2000@3") or s in ("2000@40250", "2000@406e7", "2000@40c72",
                                                                                         "2000@41250")}


def test_every_credit_block_is_listed(files):
    assert {p for p, _ in gfxdump.blocks(files[6999])} == {int(s[5:], 16) for s in sources() if s.startswith("6999@")}


def test_every_spoken_clip_is_in_the_script():
    names = [str(c) for c in discdata.voice_clips()] + [f"film_{f}" for f in discdata.films()] + ["met"]
    if any(not (voice.OUT / f"{n}.wav").exists() for n in names):
        voice.main()
    rows = {}
    for r in VOICE:
        rows.setdefault(r["id"].rsplit("_", 1)[0], []).append(r)
    listed = {tuple(line.split()[:2]) for line in (SCRIPT / "voice_gaps.txt").read_text(encoding="utf-8").splitlines()
              if line and line[0] != "#"}
    assert set(rows) <= set(names)
    bad = []
    for n in names:
        length, last = len(transcript.audio(n)) / transcribe.RATE, 0
        for r in rows.get(n, []):
            a, b = float(r["start"]), float(r["end"])
            if not (last <= a + .5 and a < b <= length + .5):
                bad.append(f"{r['id']}: times {a}-{b} out of order or outside the clip")
            last = a
        for a, b in transcript.uncovered(n, rows.get(n, []), LONGEST_GAP):
            if n.isdigit() and (n, f"{a:.1f}") not in listed:  # films and the opening have music and blows under the voices
                bad.append(f"{n} {a:.1f} {b:.1f}: sound with no line")
        transcript.audio.cache_clear()
    assert not bad, f"{len(bad)}: " + "; ".join(bad[:40])


def test_every_clip_has_words_or_a_reason():
    said = {r["id"].rsplit("_", 1)[0] for r in VOICE if r["ja"] != "-"}
    listed = {line.split()[0] for line in (SCRIPT / "voice_gaps.txt").read_text(encoding="utf-8").splitlines() if line and line[0] != "#"}
    assert {str(c) for c in discdata.voice_clips()} | {f"film_{f}" for f in discdata.films()} | {"met"} <= said | listed
