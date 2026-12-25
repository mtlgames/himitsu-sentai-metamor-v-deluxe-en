"""Phase 7 build integrity: romdiff allowed ranges & write log, hook branch safety, decoded leaves, graphics, polish."""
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
import gfxdump  # noqa: E402
import letter  # noqa: E402
import romdiff  # noqa: E402
import scenes  # noqa: E402
import subs  # noqa: E402
import transcript  # noqa: E402
from test_subs import HOOKS  # noqa: E402


@pytest.fixture(scope="module")
def built():
    return build.edit("en")


def piece_ranges(piece, depth):
    """Exact byte ranges touched by `piece` in its raw/unpacked buffer."""
    bpr = piece.width * 2 if depth == 15 else piece.width // 2 if depth == 4 else piece.width
    if not piece.stride:
        return [range(piece.start, piece.start + bpr * piece.rows)]
    step = piece.stride * bpr // piece.width
    return [range(piece.start + y * step, piece.start + y * step + bpr) for y in range(piece.rows)]


def resolve_offset(fid, orig_at, orig_files, new_files):
    """Map an original FEY block offset in an offset-table file to its offset in the built file."""
    spec = gfx.table_spec(fid)
    if spec is None or orig_at is None:
        return orig_at
    tbl_off, count, base, _ = spec
    o_ent = struct.unpack_from(f"<{count}I", orig_files[fid], tbl_off)
    n_ent = struct.unpack_from(f"<{count}I", new_files[fid], tbl_off)
    n = next((i for i in range(1, count) if o_ent[i] == 0), count)
    for k in range(n):
        if base + o_ent[k] == orig_at:
            return base + n_ent[k]
        if base + o_ent[k] + 0x200 == orig_at:
            return base + n_ent[k] + 0x200
    raise KeyError(f"STR{fid}: block {orig_at:#x} not found in offset table")


def test_only_intended_disc_files_change(built):
    for disc in build.DISCS:
        assert set(built[disc]) == {"STR.D", "BG.D", "B.D", "MET.1", build.EXE_NAME[disc]}
    assert built[1][build.EXE_NAME[1]] == built[2][build.EXE_NAME[2]]
    for name in ("BG.D", "B.D", "MET.1"):
        assert built[1][name] == built[2][name]
        orig = (discdata.tree(1) / name).read_bytes()
        assert len(built[1][name]) == len(orig) and built[1][name] != orig


def test_exe_romdiff_allowed_ranges_and_write_log(built):
    orig = discdata.exe()
    new = built[1][build.EXE_NAME[1]]
    base = discdata.EXE_BASE
    assert not any(new[len(orig):build.PAYLOAD - base])
    writes_path = ROOT / "work/asm_en/exe_writes.txt"
    assert writes_path.exists()
    writes = romdiff.load_writes(writes_path)
    assert len(writes) >= len(HOOKS) + 3
    # romdiff treats bytes past ORIG as 0xFF; pad orig with the loader's zero-BSS up to PAYLOAD before diffing
    orig_padded = orig + bytes(build.PAYLOAD - base - len(orig))
    errs, ok = romdiff.check(orig_padded, new, [range(build.PAYLOAD - base, len(new))], writes)
    assert errs == [] and ok > 0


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
    en_sources = sorted(p.stem for p in (ROOT / "work/gfx/en").glob("*.png"))
    allowed_bg = []
    for s in en_sources:
        if s.startswith("BG"):
            pic = gfx.picture(s)
            for p in pic.pieces:
                allowed_bg.extend(piece_ranges(p, pic.depth))
    errs, ok = romdiff.check(orig_bg, new_bg, allowed_bg, [])
    assert errs == [] and ok > 0

    orig_bd = (discdata.tree(1) / "B.D").read_bytes()
    new_bd = built[1]["B.D"]
    bd_blocks = {}
    for s in en_sources:
        if s.startswith("BD@"):
            pic = gfx.picture(s)
            for p in pic.pieces:
                bd_blocks.setdefault(p.at, []).extend(piece_ranges(p, pic.depth))
    allowed_bd = [range(at, fey.decompress(orig_bd, at)[1]) for at in bd_blocks]
    errs, ok = romdiff.check(orig_bd, new_bd, allowed_bd, [])
    assert errs == [] and ok > 0
    for at, ranges in bd_blocks.items():
        old_u, _ = fey.decompress(orig_bd, at)
        new_u, _ = fey.decompress(new_bd, at)
        u_errs, u_ok = romdiff.check(old_u, new_u, ranges, [])
        assert u_errs == [] and u_ok > 0, f"B.D block {at:#x}: {u_errs[:5]}"


def test_str_d_leaves_and_offset_tables(built):
    new_exe = built[1][build.EXE_NAME[1]]
    orig_all, _, orig_bd = gfx.original()
    en_sources = sorted(p.stem for p in (ROOT / "work/gfx/en").glob("*.png"))

    # Collect exact modified FEY blocks (including twin plates) and raw byte ranges per STR.D file id
    fey_ranges = {}  # (fid, orig_at) -> [range ..]
    raw_ranges = {}  # fid -> [range ..]
    for s in en_sources:
        pic = gfx.picture(s)
        targets = [(pic.depth, pic.pieces)]
        if s == "STR116":
            targets += [gfx.pieces(p, orig_all, orig_bd) for p in sorted(gfx.PREVIEWS)]
        for depth, parts in targets:
            for p in parts:
                if not isinstance(p.file, int):
                    continue
                if p.at is None:
                    raw_ranges.setdefault(p.file, []).extend(piece_ranges(p, depth))
                else:
                    old, _ = fey.decompress(orig_all[p.file], p.at)
                    twins = [q for q, d in gfxdump.blocks(orig_all[p.file]) if d == old] if len(old) == gfx.PLATE else [p.at]
                    for q in twins:
                        fey_ranges.setdefault((p.file, q), []).extend(piece_ranges(p, depth))

    gfx_files = {fid for fid, _ in fey_ranges} | set(raw_ranges)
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
                if fid in sub_scenes:
                    assert leaf[:subs.SCENE_MARK] == orig[:subs.SCENE_MARK].ljust(subs.SCENE_MARK, b"\0")
                else:
                    assert leaf[:tbl_off] == orig[:tbl_off]
                if len(orig) > base:
                    o_ent = struct.unpack_from(f"<{count}I", orig, tbl_off)
                    n_ent = struct.unpack_from(f"<{count}I", leaf, tbl_off)
                    n = next((i for i in range(1, count) if o_ent[i] == 0), count)
                    assert n == next((i for i in range(1, count) if n_ent[i] == 0), count)
                    for k in range(n):
                        oa, na = base + o_ent[k], base + n_ent[k]
                        if orig[oa:oa + 3] == b"FEY":
                            o_blk, n_blk = oa, na
                        elif orig[oa + 0x200:oa + 0x203] == b"FEY":
                            assert leaf[na:na + 0x200] == orig[oa:oa + 0x200]
                            o_blk, n_blk = oa + 0x200, na + 0x200
                        else:
                            continue
                        old_u, _ = fey.decompress(orig, o_blk)
                        new_u, _ = fey.decompress(leaf, n_blk)
                        if (fid, o_blk) in fey_ranges:
                            u_errs, _ = romdiff.check(old_u, new_u, fey_ranges[(fid, o_blk)], [])
                            assert u_errs == [], f"STR{fid}@{o_blk:#x}: {u_errs[:5]}"
                        else:
                            assert new_u == old_u, f"STR{fid}@{o_blk:#x} changed unexpectedly"
            elif fid in sub_scenes and fid not in gfx_files:
                if leaf != orig:
                    tag, sub_off, sub_size = struct.unpack_from("<4sII", leaf, subs.SCENE_MARK)
                    assert tag == b"SUBS" and sub_off + sub_size <= len(leaf) and not any(leaf[sub_off + sub_size:])
                    assert leaf[:subs.SCENE_MARK] == orig[:subs.SCENE_MARK].ljust(subs.SCENE_MARK, b"\0")
            else:
                # Raw file or non-table FEY file (e.g. STR2002, STR2003, STR3001, STR6999, STR8000, etc.)
                allowed = list(raw_ranges.get(fid, []))
                fey_blocks = {q: r for (f, q), r in fey_ranges.items() if f == fid}
                for q in fey_blocks:
                    _, end = fey.decompress(orig, q)
                    allowed.append(range(q, end))
                errs, _ = romdiff.check(orig, leaf, allowed, [])
                assert errs == [], f"STR{fid}: {errs[:5]}"
                for q, ranges in fey_blocks.items():
                    old_u, _ = fey.decompress(orig, q)
                    new_u, _ = fey.decompress(leaf, q)
                    u_errs, _ = romdiff.check(old_u, new_u, ranges, [])
                    assert u_errs == [], f"STR{fid}@{q:#x}: {u_errs[:5]}"


def test_all_english_pictures_and_cast_bounds(built):
    missing = letter.main()
    assert sorted(missing) == ["STR3001@a", "STR3001@b", "STR3001@e", "STR3001@f", "STR3001@g", "STR3001@h"]
    # Cast captions of scene 101 must stay in the top 90 rows, above the subtitles
    for p in sorted((ROOT / "work/gfx/en").glob("STR101@*.png")):
        arr = np.asarray(Image.open(p).convert("RGB"))
        ys = np.flatnonzero((arr != gfx.CLEAR).any(-1).any(1))
        assert ys.size and ys[-1] < 90, f"{p.name} reaches row {ys[-1]}"

    # Verify EVERY redrawn English picture (all 199 + 5 preview copies) landed identically to gfx.from_rgb()
    new_exe = built[1][build.EXE_NAME[1]]
    str_files = {}
    for disc in (2, 1):
        str_d = built[disc]["STR.D"]
        for fid, (off, size) in discdata.str_dir(disc, new_exe).items():
            str_files[fid] = str_d[off:off + size]
    orig_files, _, orig_bd = gfx.original()
    en_pngs = sorted((ROOT / "work/gfx/en").glob("*.png"))
    assert len(en_pngs) == 199

    checked = {}
    for path in en_pngs:
        s = path.stem
        orig_pic = gfx.picture(s)
        want = gfx.from_rgb(orig_pic, np.asarray(Image.open(path).convert("RGB")))
        targets = [(s, orig_pic.depth, orig_pic.pieces)]
        if s == "STR116":
            targets += [(p, *gfx.pieces(p, orig_files, orig_bd)) for p in sorted(gfx.PREVIEWS)]
        for name, depth, parts in targets:
            resolved = [
                gfx.Piece(p.file, resolve_offset(p.file, p.at, orig_files, str_files) if isinstance(p.file, int) else p.at,
                          p.start, p.width, p.rows, p.stride)
                for p in parts
            ]
            got = np.concatenate([gfx.pixels(p, depth, str_files, built[1]["BG.D"], built[1]["B.D"]) for p in resolved], 1)
            assert np.array_equal(got, want), f"{name} in built disc does not match work/gfx/en/{s}.png"
            checked[name] = got

    # STR3001@i (format-card messages in title/menus) shares its 112 rows and palette with STR2005
    assert np.array_equal(checked["STR3001@i"], checked["STR2005"][:112]), "STR3001@i differs from STR2005 on shared rows"


def test_polish_fully_ticked():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    unticked = [ln for ln in lines if re.match(r"^\s*- \[ \]", ln)]
    assert unticked == []
