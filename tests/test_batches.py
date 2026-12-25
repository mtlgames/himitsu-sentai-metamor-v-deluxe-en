"""The adapter of tools/batches.py: limits from the line's time, two voices, honorifics, clip ranges of a chapter."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402

TERMS = [(["新条"], ["Shinjo"], ["Shinjou"])]


def entry(ja, soft=40, hard=60):
    return {"id": "1001_01", "jp": ja, "box": "sub", "soft": soft, "max": hard}


def test_problems():
    assert batches.problems(entry("新条さん。"), "Shinjo-san.", TERMS) == []
    assert "honorific さん needs -san" in batches.problems(entry("新条さん。"), "Shinjo.", TERMS)
    assert "letters" in batches.problems(entry("はい。", 14, 14), "Yes, that is right.", TERMS)[0]
    assert "two speakers" in batches.problems(entry("はい。／いいえ。"), "Yes. No.", TERMS)[0]
    assert batches.problems(entry("はい。／いいえ。"), r"- Yes.\n- No.", TERMS) == []
    assert "unencodable" in batches.problems(entry("はい。"), "Yes…", TERMS)[0]


def test_limits_follow_the_clock():
    e = batches.index()["1001_02"]  # 4.54 to 4.96, the next line starts at 5.32
    assert (e["soft"], e["max"]) == (14, 16)


def test_story_ranges(tmp_path):
    doc = tmp_path / "synopsis.md"
    doc.write_text("## One\nscripts: voice/S001.tsv:1001-1003\n## Two\nscripts: graphics/*.tsv\n", encoding="utf-8")
    (one, a), (two, b) = batches.story(doc)
    assert {e["id"][:4] for e in a} == {"1001", "1002", "1003"} and len(b) == 834
    assert batches.entry_key(a[0]) == "1001_01"
