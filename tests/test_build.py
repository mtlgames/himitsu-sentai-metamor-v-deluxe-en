"""Phase 7 build integrity: romdiff allowed ranges, hook branch safety, decoded leaves, graphics, polish."""
import re
import struct
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import discdata  # noqa: E402
import fey  # noqa: E402
import gfx  # noqa: E402
import letter  # noqa: E402
import romdiff  # noqa: E402
import scenes  # noqa: E402
import subs  # noqa: E402
import transcript  # noqa: E402
from test_subs import HOOKS  # noqa: E402


@pytest.fixture(scope="module")
def built():
    return build.edit("en")


def test_only_intended_disc_files_change(built):
    for disc in build.DISCS:
        assert set(built[disc]) == {"STR.D", "BG.D", "B.D", "MET.1", build.EXE_NAME[disc]}
    assert built[1][build.EXE_NAME[1]] == built[2][build.EXE_NAME[2]]
    for name in ("BG.D", "B.D", "MET.1"):
        assert built[1][name] == built[2][name]
        orig = (discdata.tree(1) / name).read_bytes()
        assert len(built[1][name]) == len(orig) and built[1][name] != orig


def test_exe_romdiff_allowed_ranges(built):
    orig = discdata.exe()
    new = built[1][build.EXE_NAME[1]]
    base = discdata.EXE_BASE
    allowed = [
        range(0x1C, 0x20),
        range(0x26D4, 0x26D4 + 42),
        *(range(at - base, at - base + size) for at, size in HOOKS),
        *(range(addr - base, addr - base + n * 12) for addr, n in discdata.STR_DIR.values()),
        range(build.PAYLOAD - base, len(new)),
    ]
    assert not any(new[len(orig):build.PAYLOAD - base])
    # romdiff treats bytes past ORIG as 0xFF; pad orig with the loader's zero-BSS up to PAYLOAD before diffing
    orig_padded = orig + bytes(build.PAYLOAD - base - len(orig))
    errs, _ = romdiff.check(orig_padded, new, allowed, [])
    assert errs == []


def test_hooks_do_not_swallow_branch_targets():
    exe = discdata.exe()
    base = discdata.EXE_BASE
    multi = [(at, at + size) for at, size in HOOKS if size > 4]
    swallowed = []
    for start, end in multi:
        lo = max(0x800, start - base - 0x2000)
        hi = min(len(exe), end - base + 0x2000)
        for off in range(lo, hi, 4):
            pc = base + off
            w = struct.unpack_from("<I", exe, off)[0]
            op = w >> 26
            target = None
            if op in (2, 3):  # j / jal
                target = (pc & 0xF0000000) | ((w & 0x03FFFFFF) << 2)
            elif op in (4, 5, 6, 7) or (op == 1 and ((w >> 16) & 0x1F) in (0, 1, 16, 17)):
                imm = w & 0xFFFF
                if imm >= 0x8000:
                    imm -= 0x10000
                target = pc + 4 + (imm << 2)
            if target is not None and start < target < end:
                swallowed.append((hex(pc), hex(target), hex(start), hex(end)))
    assert swallowed == []


def test_save_title_and_no_unintended_jp_in_exe(built):
    orig = discdata.exe()
    new = built[1][build.EXE_NAME[1]]
    en_title = transcript.read(ROOT / "script/exe.tsv")[0]["en"]
    want = "".join("　" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in en_title)
    got = new[0x26D4:0x26D4 + 42].decode("cp932").rstrip("\0")
    assert got == want
    known = [(0x80010018 - discdata.EXE_BASE, 0x80010310 - discdata.EXE_BASE),
             (0x80012440 - discdata.EXE_BASE, 0x80012480 - discdata.EXE_BASE)]
    runs = [m.start() for m in re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40\x5b]){4,}", new[:len(orig)])]
    assert not [hex(p + discdata.EXE_BASE) for p in runs if not any(s <= p < e for s, e in known)]


def test_bg_and_bd_only_touch_surveyed_regions(built):
    orig_bg = (discdata.tree(1) / "BG.D").read_bytes()
    new_bg = built[1]["BG.D"]
    allowed_bg = []
    for s in gfx.pictures():
        if s.startswith("BG"):
            for p in gfx.picture(s).pieces:
                slot = p.start // gfx.SLOT
                allowed_bg.append(range(slot * gfx.SLOT, (slot + 1) * gfx.SLOT))
    errs, ok = romdiff.check(orig_bg, new_bg, allowed_bg, [])
    assert errs == [] and ok > 0

    orig_bd = (discdata.tree(1) / "B.D").read_bytes()
    new_bd = built[1]["B.D"]
    allowed_bd = []
    for s in gfx.pictures():
        if s.startswith("BD@"):
            at = gfx.picture(s).pieces[0].at
            _, end = fey.decompress(orig_bd, at)
            allowed_bd.append(range(at, end))
    errs, ok = romdiff.check(orig_bd, new_bd, allowed_bd, [])
    assert errs == [] and ok > 0


def test_str_d_leaves_and_offset_tables(built):
    new_exe = built[1][build.EXE_NAME[1]]
    en_sources = {p.stem for p in (ROOT / "work/gfx/en").glob("*.png")}
    gfx_files = set()
    for s in en_sources:
        gfx_files |= {p.file for p in gfx.picture(s).pieces if isinstance(p.file, int)}
    gfx_files |= {int(s[3:]) for s in gfx.PREVIEWS}
    sub_scenes = {fid for fid, (_, b) in scenes.scenes().items() if subs.scene_clips(b)}
    for disc in build.DISCS:
        orig_dir = discdata.str_dir(disc)
        new_dir = discdata.str_dir(disc, new_exe)
        assert list(new_dir) == list(orig_dir)
        orig_files = discdata.str_files(disc)
        str_d = built[disc]["STR.D"]
        for fid, (off, size) in new_dir.items():
            leaf = str_d[off:off + size]
            orig = orig_files[fid]
            if fid not in gfx_files and fid not in sub_scenes:
                assert leaf == orig, f"disc {disc} STR{fid} changed unexpectedly"
                continue
            spec = gfx.table_spec(fid)
            if spec:
                tbl_off, count, base, limit = spec
                assert len(leaf) <= limit, f"STR{fid} exceeds RAM limit"
                if fid in gfx_files and len(orig) > base:
                    o_ent = struct.unpack_from(f"<{count}I", orig, tbl_off)
                    n_ent = struct.unpack_from(f"<{count}I", leaf, tbl_off)
                    n = next((i for i in range(1, count) if o_ent[i] == 0), count)
                    assert n == next((i for i in range(1, count) if n_ent[i] == 0), count)
                    for k in range(n):
                        oa, na = base + o_ent[k], base + n_ent[k]
                        if orig[oa:oa + 3] == b"FEY":
                            assert len(fey.decompress(leaf, na)[0]) == len(fey.decompress(orig, oa)[0])
                        elif orig[oa + 0x200:oa + 0x203] == b"FEY":
                            assert leaf[na:na + 0x200] == orig[oa:oa + 0x200]
                            assert len(fey.decompress(leaf, na + 0x200)[0]) == len(fey.decompress(orig, oa + 0x200)[0])


def test_all_english_pictures_and_cast_bounds(built):
    missing = letter.main()
    assert sorted(missing) == ["STR3001@a", "STR3001@b", "STR3001@e", "STR3001@f", "STR3001@g", "STR3001@h"]
    # Cast captions of scene 101 must stay in the top 90 rows, above the subtitles
    for p in sorted((ROOT / "work/gfx/en").glob("STR101@*.png")):
        arr = np.asarray(Image.open(p).convert("RGB"))
        ys = np.flatnonzero((arr != gfx.CLEAR).any(-1).any(1))
        assert ys.size and ys[-1] < 90, f"{p.name} reaches row {ys[-1]}"
    # Spot-check that representative English graphics landed in the built disc files
    new_exe = built[1][build.EXE_NAME[1]]
    str_files = {}
    for disc in (2, 1):
        str_d = built[disc]["STR.D"]
        for fid, (off, size) in discdata.str_dir(disc, new_exe).items():
            str_files[fid] = str_d[off:off + size]
    orig_files, orig_bg, orig_bd = gfx.original()
    for s in ("STR102", "STR711", "STR2000@fff0", "STR2000@3c795", "STR2003", "STR4010", "BG85", "BD@600",
              "STR3001@c", "STR8000@a", "STR9999@a", "STR5001", "STR116", "STR213"):
        orig_pic = gfx.picture(s)
        depth, parts = gfx.pieces(s, orig_files, orig_bd)
        # For STR2000@3c795, resolve its new offset through STR2000's offset table
        if s == "STR2000@3c795":
            o_ent = struct.unpack_from("<64I", orig_files[2000], 0xE000)
            n_ent = struct.unpack_from("<64I", str_files[2000], 0xE000)
            idx = o_ent.index(0x3C795 - 0xE100)
            parts = [gfx.Piece(2000, 0xE100 + n_ent[idx], 0, 160, 32)]
        new_img = np.concatenate([gfx.pixels(p, depth, str_files, built[1]["BG.D"], built[1]["B.D"]) for p in parts], 1)
        assert not (new_img == orig_pic.img).all(), f"{s} did not change in built files"


def test_polish_fully_ticked():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    unticked = [ln for ln in lines if re.match(r"^\s*- \[ \]", ln)]
    assert unticked == []
