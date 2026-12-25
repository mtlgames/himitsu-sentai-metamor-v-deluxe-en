"""The voice script: script/voice/SNNN.tsv, one row per spoken line, and the draft it is made from (docs/re/voice.md).

    python -X utf8 tools/transcript.py draft       work/voice/draft/SNNN.tsv from both recognisers, mouths and voice prints
    python -X utf8 tools/transcript.py split       the drafts in agent-sized parts: work/voice/parts/NAME.tsv
    python -X utf8 tools/transcript.py gaps        one more part: sound the drafts have no line for, recognised piece by piece
    python -X utf8 tools/transcript.py check [NAME ...]   the agents' NAME.out.tsv (docs/transcript-brief.md)
    python -X utf8 tools/transcript.py merge       checked parts into script/voice
Columns of the script: id (clip_line), start, end (seconds from the clip's start), who, ja ("-" = no words), en.
"""
import difflib
import json
import re
import sys
import unicodedata
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import speakers  # noqa: E402
import transcribe  # noqa: E402
from voice import OUT  # noqa: E402

SCRIPT = discdata.ROOT / "script/voice"
PARTS, PART_ROWS = OUT / "parts", 420
WHO = {"Sakie", "Natsuki", "Moeko", "Reiko", "Kurumi", "Commander", "Dandy", "Gumeen", "Erika", "Grams", "King", "Sharon", "Alien",
       "Yahagi", "Mimi", "Witness", "Narrator", "Man", "Woman", "Child", "Crowd", "Song", "-"}
FIELDS = ["id", "start", "end", "who", "ja", "en"]
DRAFT_FIELDS = ["id", "start", "end", "who", "how", "a", "b"]
LOUD = -42  # dB
PAUSE, MAX_SECONDS, MAX_CHARS = .5, 4.5, 28
SENTENCE_END = re.compile(r"[。?？!！…]$")


def read(path):
    """[{column: text}] of a TSV; every row must have every column"""
    head, *lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = head.split("\t")
    rows = [line.split("\t") for line in lines]
    bad = [r[0] for r in rows if len(r) != len(head)]
    if bad:
        raise ValueError(f"{path}: wrong number of columns in {bad[:5]}")
    return [dict(zip(head, r)) for r in rows]


def write(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join("\t".join(str(r.get(f, "")) for f in fields) + "\n" for r in rows)
    path.write_text("\t".join(fields) + "\n" + text, encoding="utf-8", newline="\n")


@lru_cache(maxsize=None)
def audio(name):
    return transcribe.load(OUT / f"{name}.wav")


def voiced(name):
    """0/1 per 10 ms: is anything audible"""
    return (np.convolve(transcribe.loudness(audio(name)), np.ones(5) / 5, "same") > LOUD).astype(int)


@lru_cache(maxsize=1)
def timelines():
    return speakers.all_clips()


@lru_cache(maxsize=None)
def mouths(cid):
    """[(start, end, who)] on the audio, from the first scene that plays the clip"""
    plays = timelines().get(cid)
    return speakers.align(plays[0][1], voiced(cid)) if plays else []


def speaker_of(a, b, timeline):
    """(who, share of a..b with that mouth open); mouth stretches a breath apart count as one"""
    share = {}
    for s, e, who in timeline:
        share[who] = share.get(who, 0) + max(0, min(b, e + .15) - max(a, s - .15))
    who = max(share, key=share.get, default="-")
    return (who, share[who] / max(b - a, .05)) if share and share[who] > 0 else ("-", 0)


def phrases(words, timeline):
    """[[start, end, text, who]]: words up to a sentence end, a pause, or another speaker's turn"""
    out, last = [], None
    for a, b, text, _ in words:
        who, share = speaker_of(a, b, timeline)
        who = who if share >= .5 else None
        turn = out and who and last and who != last
        if not out or turn or a - out[-1][1] >= PAUSE or SENTENCE_END.search(out[-1][2]):
            out.append([a, b, text, None])
            last = who
        else:
            out[-1][1], out[-1][2] = b, out[-1][2] + text
            last = who or last
    for p in out:
        who, share = speaker_of(p[0], p[1], timeline)
        p[3] = who if share >= .25 else "-"
    return out


def lines(words, timeline):
    """phrases of one speaker joined up to a subtitle's length"""
    out = []
    for p in phrases(words, timeline):
        q = out[-1] if out else None
        if q and q[3] == p[3] and p[0] - q[1] < PAUSE and p[1] - q[0] <= MAX_SECONDS and len(q[2] + p[2]) <= MAX_CHARS:
            q[1], q[2] = p[1], q[2] + p[2]
        else:
            out.append(p)
    return out


def plain(text):
    return unicodedata.normalize("NFKC", text).strip()


def second_reading(rows, first, second):
    """the other recogniser's text of the same windows, cut where the rows' own texts end"""
    ops = difflib.SequenceMatcher(None, first, second, autojunk=False).get_opcodes()

    def moved(at):
        for tag, a, b, c, d in ops:
            if a <= at < b or (at == b == len(first)):
                return min(d, c + at - a) if tag == "equal" else c if at == a else d if at == b else c + (d - c) * (at - a) // (b - a)
        return 0 if at == 0 else len(second)
    out, at = [], 0
    for text in rows:
        out.append(second[moved(at):moved(at + len(text)) if at + len(text) < len(first) else len(second)])
        at += len(text)
    return out


def draft_clip(name, large, anime):
    """draft rows of one clip, still without voice prints"""
    timeline = mouths(int(name)) if name.isdigit() else []
    rows = lines([w for win in large for w in win["words"]], timeline)
    texts = [r[2] for r in rows]
    other = second_reading(texts, "".join(texts), "".join(win["text"] for win in anime))
    return [{"id": f"{name}_{i:02}", "start": f"{a:.2f}", "end": f"{b:.2f}", "who": who, "how": "mouth" if who != "-" else "",
             "a": plain(text), "b": plain(o)} for i, ((a, b, text, who), o) in enumerate(zip(rows, other), 1)]


def file_of(clip):
    return f"S{int(clip) // 1000:03}" if clip.isdigit() else "movies"


def draft():
    import voiceprint
    large, anime = (json.loads((OUT / f"asr_{n}.json").read_text(encoding="utf-8")) for n in ("large", "anime"))
    files = {}
    for name in sorted(n for n in large if (OUT / f"{n}.wav").exists()):
        rows = draft_clip(name, large[name], anime[name])
        files.setdefault(file_of(name), []).extend(rows)
    pieces, who = voiceprint.sure_lines()
    known = voiceprint.Voices(voiceprint.prints(pieces), who)
    unknown = [r for rows in files.values() for r in rows if r["who"] in "-?" and float(r["end"]) - float(r["start"]) >= .3
               and r["id"][0].isdigit()]
    vectors = voiceprint.prints([(int(r["id"].split("_")[0]), float(r["start"]), float(r["end"])) for r in unknown])
    for r, (name, _, lead) in zip(unknown, known.guess(vectors)):
        r["who"], r["how"] = name, "voice" if lead >= .1 else "voice?"
    for name, rows in files.items():
        write(OUT / f"draft/{name}.tsv", rows, DRAFT_FIELDS)
        print(name, len(rows), "lines")


def uncovered(name, rows, shortest):
    """[(start, end)] of sound in a clip that no row's time covers"""
    loud = voiced(name)
    for r in rows:
        loud[max(0, int(float(r["start"]) * 100) - 30):int(float(r["end"]) * 100) + 30] = 0
    edges = np.flatnonzero(np.diff(np.concatenate([[0], loud, [0]])))
    return [(a / 100, b / 100) for a, b in zip(edges[::2], edges[1::2]) if b - a > shortest * 100]


def gaps():
    """second chance for sound without a line: each stretch recognised on its own -> work/voice/parts/gaps.tsv"""
    rows, found, audios = {}, [], {}
    for path in sorted((OUT / "draft").glob("*.tsv")):
        for r in read(path):
            rows.setdefault(r["id"].rsplit("_", 1)[0], []).append(r)
    for name in sorted(p.stem for p in OUT.glob("*.wav") if p.stem.isdigit()):
        for k, (a, b) in enumerate(uncovered(name, rows.get(name, []), .6), 1):
            who = speaker_of(a, b, mouths(int(name)))[0]
            found.append({"id": f"{name}_g{k}", "start": f"{a:.2f}", "end": f"{b:.2f}", "who": who, "how": "mouth" if who != "-" else ""})
            audios[found[-1]["id"]] = audio(name)[int(max(0, a - .3) * transcribe.RATE):int((b + .3) * transcribe.RATE)]
        audio.cache_clear()
    for column, model in ("a", "large"), ("b", "anime"):
        run, keys = transcribe.recogniser(model), list(audios)
        for i in range(0, len(keys), 100):
            for key, wins in run({k: audios[k] for k in keys[i:i + 100]}).items():
                next(r for r in found if r["id"] == key)[column] = plain("".join(w["text"] for w in wins)).replace("\t", " ")
    write(PARTS / "gaps.tsv", found, DRAFT_FIELDS)
    print(len(found), "stretches")


def split():
    """drafts -> work/voice/parts/SNNN_K.tsv, cut between clips"""
    PARTS.mkdir(parents=True, exist_ok=True)
    for path in sorted((OUT / "draft").glob("*.tsv")):
        parts, last, rows = [[]], None, read(path)
        count = max(1, round(len(rows) / PART_ROWS))
        for i, r in enumerate(rows):
            clip = r["id"].rsplit("_", 1)[0]
            if clip != last and i >= len(parts) * len(rows) / count:
                parts.append([])
            parts[-1].append(r)
            last = clip
        for k, rows in enumerate(parts, 1):
            write(PARTS / f"{path.stem}_{k}.tsv", rows, DRAFT_FIELDS)
            print(f"{path.stem}_{k}", len(rows))


def part_errors(name):
    """what is wrong with an agent's work/voice/parts/NAME.out.tsv (columns id, who, ja)"""
    rows, path = read(PARTS / f"{name}.tsv"), PARTS / f"{name}.out.tsv"
    if not path.exists():
        return ["not written yet"]
    try:
        out = read(path)
    except ValueError as e:
        return [str(e)]
    if [r["id"] for r in out] != [r["id"] for r in rows]:
        missing = sorted({r["id"] for r in rows} ^ {r["id"] for r in out})
        return [f"ids differ from the draft (first: {missing[:5]}) or are out of order"]
    bad = [f"{r['id']}: ja is empty; write - for a row with no words" for r in out if not r["ja"].strip()]
    bad += [f"{r['id']}: who is {r['who']!r}, not one of the allowed names" for r in out if r["who"] not in WHO]
    return bad + [f"{r['id']}: a pipe or two readings in ja" for r in out if "|" in r["ja"]]


def part_names():
    return sorted(p.stem for p in PARTS.glob("*.tsv") if not p.name.endswith(".out.tsv"))


def check(names):
    bad = {n: part_errors(n) for n in names or part_names()}
    for n, errors in bad.items():
        print(n, "ok" if not errors else "")
        for e in errors[:20]:
            print("   ", e)
    return any(bad.values())


def stretch(rows, gap):
    """a gap whose words are already in the line right before or after it: that line was timed wrong, so it takes the gap's time"""
    start, end = float(gap["start"]), float(gap["end"])
    before = max((r for r in rows if float(r["start"]) <= start), key=lambda r: float(r["start"]), default=None)
    after = min((r for r in rows if float(r["start"]) > start), key=lambda r: float(r["start"]), default=None)

    def shared(row, heard):
        heard, said = (re.sub(r"\W", "", s) for s in (heard, row["ja"]))
        blocks = difflib.SequenceMatcher(None, heard, said, False).get_matching_blocks()
        return sum(b.size for b in blocks if b.size > 1) / len(heard) if len(heard) > 2 else 0
    score, side = max((max(shared(r, gap["a"]), shared(r, gap["b"])), i) for i, r in enumerate((after, before)) if r)
    if score < .5:
        return False
    if side:
        before["end"] = f"{max(end, float(before['end'])):.2f}"
    else:
        after["start"] = f"{start:.2f}"
    return True


def merge():
    """checked parts -> script/voice; keeps the English of rows whose Japanese did not change"""
    if check([]):
        sys.exit("not merged")
    files, wordless = {}, []
    for name in sorted(part_names(), key=lambda n: n == "gaps"):
        for r, o in zip(read(PARTS / f"{name}.tsv"), read(PARTS / f"{name}.out.tsv")):
            clip = r["id"].rsplit("_", 1)[0]
            if name != "gaps" or o["ja"] != "-":
                files.setdefault(file_of(clip), []).append({**r, "who": o["who"], "ja": o["ja"].strip()})
            elif stretch([x for x in files[file_of(clip)] if x["id"].rsplit("_", 1)[0] == clip], r):
                pass
            elif float(r["end"]) - float(r["start"]) > 1.5:
                wordless.append(f"{clip} {float(r['start']):.1f} {float(r['end']):.1f} {r['b']}")
    said = {r["id"].rsplit("_", 1)[0] for rows in files.values() for r in rows if r["ja"] != "-"}
    clips = {str(c) for c in discdata.voice_clips()} | {f"film_{f}" for f in discdata.films()} | {"met"}
    wordless += [f"{clip} - - no words in the whole clip" for clip in clips - said]
    (SCRIPT.parent / "voice_gaps.txt").write_text(
        "# sound with no words (laughs, growls, noise): clip, start, end, what the recogniser heard. Written by transcript.py merge\n"
        + "".join(line + "\n" for line in sorted(wordless)), encoding="utf-8", newline="\n")
    for name, rows in files.items():
        rows.sort(key=lambda r: (r["id"].rsplit("_", 1)[0], float(r["start"])))
        path = SCRIPT / f"{name}.tsv"
        old = {(r["id"], r["ja"]): r["en"] for r in read(path)} if path.exists() else {}
        for r in rows:
            with wave.open(str(OUT / f"{r['id'].rsplit('_', 1)[0]}.wav")) as w:
                r["end"] = f"{min(float(r['end']), w.getnframes() / w.getframerate()):.2f}"
            r["start"] = f"{max(0, float(r['start'])):.2f}"
            r["en"] = old.get((r["id"], r["ja"]), "")
        write(path, rows, FIELDS)
        print(path.relative_to(discdata.ROOT), len(rows))


if __name__ == "__main__":
    command, *names = sys.argv[1:] or [""]
    if command == "check":
        sys.exit(check(names))
    elif command in ("draft", "split", "gaps", "merge") and not names:
        {"draft": draft, "split": split, "gaps": gaps, "merge": merge}[command]()
    else:
        sys.exit(__doc__)
