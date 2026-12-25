import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import transcript  # noqa: E402


def test_lines_break_at_the_speaker_and_at_pauses():
    words = [[0, .4, "はい。", 1], [.5, .9, "行く", 1], [.9, 1.2, "よ", 1], [1.3, 1.8, "待って", 1], [3, 3.5, "え?", 1]]
    timeline = [(0, 1.2, "Sakie"), (1.3, 3.6, "Moeko")]
    got = transcript.lines(words, timeline)
    assert [(p[2], p[3]) for p in got] == [("はい。行くよ", "Sakie"), ("待って", "Moeko"), ("え?", "Moeko")]
    assert got[0][:2] == [0, 1.2]


def test_a_line_takes_the_time_of_sound_that_holds_its_words():
    rows = [{"start": "1.00", "end": "2.00", "ja": "うん。"}, {"start": "8.00", "end": "9.00", "ja": "昔はね。でも今は吹っ切れてるもの。"}]
    assert transcript.stretch(rows, {"start": "4.70", "end": "5.40", "a": "", "b": "昔はね…"})
    assert (rows[0]["end"], rows[1]["start"]) == ("2.00", "4.70")
    assert not transcript.stretch(rows, {"start": "9.50", "end": "9.90", "a": "ご視聴ありがとうございました。", "b": "グルルル"})
    assert rows[1]["end"] == "9.00"


def test_second_reading_follows_the_first_ones_cuts():
    rows = ["今日から私が", "通うところ。"]
    assert transcript.second_reading(rows, "".join(rows), "今日からわたしが通うところ!") == ["今日からわたしが", "通うところ!"]
