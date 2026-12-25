"""Subtitles: script/voice/*.tsv -> timed pages -> the lists asm/subs.asm reads (docs/re/subtitles.md).

    python -X utf8 tools/subs.py ID [ID..]     show the pages of these clips or films (1001, film_1001)
English in the `en` column: "|" starts a new page, "\\n" a new line; everything else wraps by itself, two lines a page.
"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import discdata  # noqa: E402
import scenes  # noqa: E402
import subfont  # noqa: E402
import transcript  # noqa: E402

MAX_WIDTH, MAX_LINES = 300, 2      # pixels; 10 px kept free at each side of the 320 px screen
CLIP_RATE, FILM_RATE = 150, 15     # CD sectors a second, film frames a second
LINGER, SHORTEST, READING = 0.2, 1.0, 15   # seconds after the voice, seconds on screen, characters a second
FILM_KEY, DISC2_KEY = 0x4000, 0x8000
SCENE_MAX = 0x5800                 # asm: SCENE_MAX
SCENE_TOP = 0xA6000                # a scene file loads at 80150000 and must end before the save block at 801F6000
SCENE_MARK = 0x1FF0                # "SUBS", offset, size, behind the bytecode
FILLER = "The quick brown fox jumps over the lazy dog, vexing Jack's daft big sphinx of quartz! 0123456789 "


def wrap(text):
    """lines of at most MAX_WIDTH, two of them about equally long"""
    lines = []
    for part in text.split("\\n"):
        words, line = part.split(" "), ""
        for w in words:
            if subfont.width(w) > MAX_WIDTH:
                raise ValueError(f"word too long for a line: {w}")
            if line and subfont.width(f"{line} {w}") > MAX_WIDTH:
                lines.append(line)
                line = w
            else:
                line = f"{line} {w}" if line else w
        lines.append(line)
    if len(lines) == 2 and "\\n" not in text:
        words = text.split(" ")
        cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
        lines = list(min(cuts, key=lambda c: max(map(subfont.width, c))))
    return lines


# an episode title read out over its title card, which already shows the same English: a subtitle would cover it
TITLE_CARDS = {"1002_01", "2002_01", "2002_02", "3001_01", "4002_01", "4002_02", "5002_01", "5002_02", "6004_01",
               "6004_02", "7002_01"}


def pages(text):
    out = []
    for page in text.split("|"):
        lines = wrap(page.strip())
        # a word or two left alone on the last page would flash by: share the words out more evenly
        if "\\n" not in page and len(lines) == MAX_LINES + 1 and subfont.width(lines[-1]) < MAX_WIDTH / 3:
            words = page.split()
            halves = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
            a, b = min((h for h in halves if max(len(wrap(x)) for x in h) <= MAX_LINES),
                       key=lambda h: abs(subfont.width(h[0]) - subfont.width(h[1])))
            out += ["\n".join(wrap(a)), "\n".join(wrap(b))]
            continue
        for i in range(0, len(lines), MAX_LINES):
            out.append("\n".join(lines[i:i + MAX_LINES]))
    return out


def timed(rows, length):
    """[(start, end, page text)] in seconds for one clip's rows; length = seconds in the clip"""
    out = []
    rows = [(float(r["start"]), float(r["end"]), r["en"]) for r in rows if r["en"]]
    for i, (start, end, text) in enumerate(rows):
        limit = rows[i + 1][0] if i + 1 < len(rows) else length
        end = min(max(end + LINGER, start + max(SHORTEST, len(text) / READING)), max(limit, end))
        ps = pages(text)
        total, at = sum(map(len, ps)), start
        for p in ps:
            to = at + (end - start) * len(p) / total
            out.append((at, to, p))
            at = to
    return out


def encode_pages(items, rate):
    """page records, then the texts they point at"""
    head, texts = bytearray(), bytearray()
    size, last = 8 * len(items) + 8, 0
    for n, (start, end, text) in enumerate(items):
        a, b = max(round(start * rate), last), round(end * rate)
        if not a < b < 0xFFFF:
            raise ValueError(f"bad times {start} {end}: {text}")
        head += struct.pack("<4H", a, b, size + len(texts) - 8 * n, 0)
        texts += b"\n".join(map(subfont.encode, text.split("\n"))) + b"\0"
        last = b
    out = head + struct.pack("<4H", 0xFFFF, 0, 0, 0) + texts
    return bytes(out + bytes(-len(out) % 4))


def listing(entries):
    """{key: encoded pages} -> one list; keys with equal pages share them"""
    head, body, seen = struct.pack("<H", len(entries)), bytearray(), {}
    base = 2 + 4 * len(entries)
    base += -base % 4
    for key, data in entries.items():
        if data not in seen:
            seen[data] = base + len(body)
            body += data
        head += struct.pack("<HH", key, seen[data])
    if base + len(body) > 0xFFFF:
        raise ValueError("subtitle list over 64 KB")
    return head + bytes(base - len(head)) + bytes(body)


def script():
    """{clip or film name: its rows}, silent rows left out"""
    out = defaultdict(list)
    for path in sorted(transcript.SCRIPT.glob("*.tsv")):
        for r in transcript.read(path):
            if r["ja"] != "-":
                out[r["id"].rsplit("_", 1)[0]].append(r)
    return dict(out)


def fill(text, lines):
    """text, then filler up to the last pixel of that many lines"""
    done, i = [], 0
    for _ in range(lines):
        while subfont.width(text + FILLER[i % len(FILLER)]) <= MAX_WIDTH:
            text += FILLER[i % len(FILLER)]
            i += 1
        done.append(text)
        text = ""
    return "\\n".join(ln[:-1] + "." if ln.endswith(" ") else ln for ln in done).replace("\\n ", "\\n.")


def marker(rows):
    """every line shows its own id; every other one fills its two lines to the last pixel"""
    return {k: [{**r, "en": fill(f"[{r['id']}] ", 1 + i % 2)} for i, r in enumerate(v)] for k, v in rows.items()}


class Subs:
    """everything the build needs, for one version of the script"""

    def __init__(self, rows):
        clips, films = discdata.voice_clips(), discdata.films()
        self.pages = {}
        for name, own in rows.items():
            if name == "met":        # the opening is a 24-bit movie: burnt in, not drawn (docs/re/subtitles.md)
                continue
            film = name.startswith("film_")
            length = (films[name[5:]][2] / 150 if film
                      else clips[int(name)][3] / discdata.XA_SECTOR * discdata.XA_SECONDS)
            items = timed([r for r in own if r["id"] not in TITLE_CARDS], length)
            if items:
                self.pages[name] = encode_pages(items, FILM_RATE if film else CLIP_RATE)
        played = {c for _, b in scenes.scenes().values() for c in scene_clips(b)}
        menu = {int(n): p for n, p in self.pages.items() if n.isdigit() and int(n) not in played}
        shown = {}
        for disc in (1, 2):
            for fid in discdata.film_ids(disc):
                name = f"film_{fid}d2" if disc == 2 and f"{fid}d2" in films else f"film_{fid}"
                if name in self.pages:
                    shown[fid + FILM_KEY + (disc == 2) * DISC2_KEY] = self.pages[name]
        self.resident = listing(menu | shown)

    def scene(self, fid, b):
        """the scene file with the subtitles of its clips at the end, or as it was if it has none"""
        own = {c: self.pages[str(c)] for c in scene_clips(b) if str(c) in self.pages}
        if not own:
            return b
        data = listing(own)
        b = b.ljust(scenes.CODE_END, b"\0")  # Metamor Land (801) is bytecode only, 2 KB
        b += bytes(-len(b) % 4)
        if any(b[SCENE_MARK:scenes.CODE_END]):
            raise ValueError(f"scene {fid}: no room behind the bytecode")
        if len(data) > SCENE_MAX or len(b) + len(data) > SCENE_TOP:
            raise ValueError(f"scene {fid}: {len(data)} bytes of subtitles do not fit")
        return b[:SCENE_MARK] + b"SUBS" + struct.pack("<II", len(b), len(data)) + b[SCENE_MARK + 12:] + data


def scene_clips(b):
    return sorted({scenes.word(a) for _, op, a in scenes.decode(b) if op == scenes.VOICE})


if __name__ == "__main__":
    rows_ = script()
    for name_ in sys.argv[1:]:
        for t0, t1, page in timed(rows_[name_], 1e4):
            print(f"{name_} {t0:7.2f} {t1:7.2f}  {page!r}")
