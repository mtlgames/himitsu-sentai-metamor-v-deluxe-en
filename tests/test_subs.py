"""Subtitles: paging and timing, the lists the engine reads, and the patched EXE and scene files."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import discdata  # noqa: E402
import scenes  # noqa: E402
import subfont  # noqa: E402
import subs  # noqa: E402

HOOKS = [(0x8000F81C, 4), (0x80016190, 4), (0x8002335C, 8), (0x80030DFC, 4), (0x800363B4, 4), (0x80038428, 8), (0x80038940, 8),
         # "Episode" and a digit in the save slots
         *((a, 4) for a in (0x8001B088, 0x8001B10C, 0x8001B154, 0x8001B160, 0x8001B180, 0x8002C308, 0x8002C334, 0x8002C34C,
                            0x8002C368, 0x8002C370)), (0x8001B118, 8), (0x8001B138, 8), (0x8002C378, 16)]


def row(start, end, en):
    return {"id": "1_01", "start": str(start), "end": str(end), "ja": "x", "en": en}


def find(data, key):
    """what the game's lookup and draw see: [(start, end, text)]"""
    n = struct.unpack_from("<H", data)[0]
    keys = dict(struct.unpack_from("<HH", data, 2 + 4 * i) for i in range(n))
    at, out = keys[key], []
    while True:
        a, b, off, _ = struct.unpack_from("<4H", data, at)
        if a == 0xFFFF:
            return out
        raw = data[at + off:data.index(b"\0", at + off)]
        out.append((a, b, "".join("\n" if c == 10 else subfont.CHARS[c - 0x20] for c in raw)))
        at += 8


def test_long_line_wraps_and_pages():
    text = " ".join(["Headquarters"] * 14)
    items = subs.timed([row(1, 9, text)], 60)
    assert len(items) > 1 and items[0][0] == 1 and items[-1][1] >= 9
    assert all(a[1] == b[0] for a, b in zip(items, items[1:]))
    assert " ".join(p.replace("\n", " ") for *_, p in items) == text
    for *_, p in items:
        assert len(p.split("\n")) <= 2 and all(subfont.width(ln) <= subs.MAX_WIDTH for ln in p.split("\n"))


def test_short_line_stays_readable_but_never_covers_the_next():
    assert subs.timed([row(1, 1.2, "Yes, Commander, right away!")], 60)[0][1] == pytest.approx(2.8)
    assert subs.timed([row(1, 1.2, "Yes, Commander, right away!"), row(1.5, 3, "Go!")], 60)[0][1] == 1.5


def test_marks_split_pages_and_lines():
    assert subs.pages("One.|- Two!\\n- Three!") == ["One.", "- Two!\n- Three!"]


def test_list_round_trip_and_sharing():
    data = subs.encode_pages([(0, 1, "Hi."), (2, 3, "Caf\u00e9\nok")], 150)
    lst = subs.listing({1001: data, 1002: data, 7: subs.encode_pages([(0, 2, "x")], 15)})
    assert find(lst, 1001) == find(lst, 1002) == [(0, 150, "Hi."), (300, 450, "Caf\u00e9\nok")]
    assert find(lst, 7) == [(0, 30, "x")]
    assert lst.count(b"Hi.") == 1


@pytest.fixture(scope="module")
def marker(tmp_path_factory):
    sub = subs.Subs(subs.marker(subs.script()))
    return sub, build.assemble(discdata.exe(), sub.resident, tmp_path_factory.mktemp("asm"))


def test_every_spoken_line_has_its_page(marker):
    sub, _ = marker
    seen, clips = "", {}
    for fid, (_, b) in scenes.scenes().items():
        new = sub.scene(fid, b)
        if new != b:
            tag, off, size = struct.unpack_from("<4sII", new, subs.SCENE_MARK)
            assert tag == b"SUBS" and off + size == len(new)
            assert new[:subs.SCENE_MARK] == b[:subs.SCENE_MARK].ljust(subs.SCENE_MARK, b"\0")
            for c in subs.scene_clips(b):
                if str(c) in sub.pages:
                    clips[c] = "\n".join(p[2] for p in find(new[off:], c))
    seen = "\n".join(clips.values())
    n = struct.unpack_from("<H", sub.resident)[0]
    seen += "\n".join(p[2] for i in range(n) for p in find(sub.resident, struct.unpack_from("<H", sub.resident, 2 + 4 * i)[0]))
    missing = [r["id"] for name, rows in subs.script().items() if name != "met" for r in rows if r["id"] not in subs.TITLE_CARDS and f"[{r['id']}]" not in seen]
    assert missing == []


def test_save_title():
    old = discdata.exe()
    new = build.save_title(old, "Quick Fox 1")
    assert new[0x26D4:0x26D4 + 42].decode("cp932").rstrip("\0") == "Ｑｕｉｃｋ　Ｆｏｘ　１"
    assert new[:0x26D4] + new[0x26D4 + 42:] == old[:0x26D4] + old[0x26D4 + 42:]
    with pytest.raises(ValueError):
        build.save_title(old, "x" * 22)


def test_exe_changes_only_the_hooks(marker):
    old, new = discdata.exe(), marker[1]
    for at, size in HOOKS:
        off = at - discdata.EXE_BASE
        assert old[off:off + size] != new[off:off + size]
        old = old[:off] + new[off:off + size] + old[off + size:]
    assert new[:len(old)] == old
    assert not any(new[len(old):build.PAYLOAD - discdata.EXE_BASE])  # the game's variables: zero, as the loader left them
    assert struct.unpack_from("<I", new, 0x1C)[0] == len(new) - 2048 and len(new) % 2048 == 0
