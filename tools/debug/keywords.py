"""Where each battle keyword is learned: button text, scene, and the spoken line on air at that moment.

    python -X utf8 tools/debug/keywords.py      KEYWORD ID, JAPANESE, ENGLISH, LINE ID, WHO, JAPANESE, ENGLISH
The English line has to hold the word of the button.
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import discdata  # noqa: E402
import scenes  # noqa: E402
import subs  # noqa: E402
import transcript  # noqa: E402


def found():
    """(episode, keyword number, clip, seconds into the clip)"""
    for sid, (_, b) in sorted(scenes.scenes().items()):
        clip, at = None, 0.0
        for _, op, args in scenes.decode(b):
            if op == 0x21:
                clip, at = scenes.word(args), 0.0
            elif op == 0x05:
                at += int.from_bytes(args[:2], "big") / 60
            elif op == 0x1D:
                yield sid // 100, args[0], clip, at


def main():
    buttons = {r["id"]: r for r in transcript.read(discdata.ROOT / "script/graphics/battle.tsv")}
    lines = subs.script()
    for ep, n, clip, at in sorted(found()):
        b = buttons.get(f"STR{1000 + ep}_{n:02}", {"id": "?", "ja": "?", "en": ""})
        rows = lines.get(str(clip), [])
        # the English word, then the Japanese one, else what is being said just then
        words = b["en"].lower().rstrip(".") or "\0"
        hit = [r for r in rows if words[:-1] in r["en"].lower()] or [r for r in rows if b["ja"] in r["ja"]]
        near = hit or [r for r in rows if float(r["start"]) <= at + 0.5][-1:]
        r = min(near, key=lambda r: abs(float(r["start"]) - at), default={"id": clip, "who": "", "ja": "", "en": ""})
        print(b["id"], b["ja"], b["en"], r["id"], r["who"], ("" if hit else "~ ") + r["ja"], r["en"], sep="\t")


if __name__ == "__main__":
    main()
