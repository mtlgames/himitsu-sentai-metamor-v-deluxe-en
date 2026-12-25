"""Pictures: every surveyed one opens, an unchanged PNG gives the same pixels back, a changed one lands on the discs."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402


def test_unchanged_png_is_lossless():
    for s in gfx.pictures():
        pic = gfx.picture(s)
        assert (gfx.from_rgb(pic, gfx.to_rgb(pic).astype(np.uint8)) == pic.img).all(), s


def test_english_lands(tmp_path, monkeypatch):
    """one picture of each kind: 8-bit block, plate, battle label, 15-bit strips, 4-bit; all others stay as they were"""
    names = ["STR2000@3c56e", "STR102", "BD@28e00", "STR4010", "STR8000@a", "BG85", "STR116"]
    (tmp_path / "work/gfx/en").mkdir(parents=True)
    for s in names:
        rgb = gfx.to_rgb(gfx.picture(s)).astype(np.uint8).copy()
        rgb[4:8, 10:40] = rgb[0, 0]
        Image.fromarray(rgb).save(tmp_path / f"work/gfx/en/{s}.png")
    files, bg, bd = gfx.original()
    monkeypatch.setattr(gfx.discdata, "ROOT", tmp_path)
    out, bg2, bd2 = gfx.english(files, bg, bd)
    monkeypatch.undo()
    assert {2000, 102, 4010, 8000, 116, *(int(s[3:]) for s in gfx.PREVIEWS)} == set(out) - {4011, 4012}
    assert all(len(out[i]) == len(files[i]) for i in out) and len(bg2) == len(bg) and len(bd2) == len(bd)
    for s in names:
        depth, parts = gfx.pieces(s, files, bd)
        old, new = (np.concatenate([gfx.pixels(p, depth, *f) for p in parts], 1) for f in ((files, bg, bd), (files | out, bg2, bd2)))
        assert (new[4:8, 10:40] == new[4, 10]).all(), s
        new = new.copy()
        new[4:8, 10:40] = old[4:8, 10:40]
        assert (new == old).all(), s


def test_replace_grows_indexed_blocks():
    """Growing a FEY block in a scene file or STR2000 shifts later entries in its offset table and keeps untouched blocks intact."""
    import struct
    import fey
    files, _, _ = gfx.original()
    rng = np.random.default_rng(7)
    for fid, at in ((102, 0xB697), (2000, 0x3C56E)):
        orig = files[fid]
        old, end = fey.decompress(orig, at)
        noisy = rng.integers(0, 200, len(old), dtype=np.uint8).tobytes()  # incompressible, forces growth
        grown = gfx.replace(orig, at, noisy, fid)
        assert fey.decompress(grown, at)[0] == noisy
        tbl_off, count, base, limit = gfx.table_spec(fid)
        assert len(grown) <= limit and len(grown) % 2048 == 0
        o_ent = struct.unpack_from(f"<{count}I", orig, tbl_off)
        n_ent = struct.unpack_from(f"<{count}I", grown, tbl_off)
        n = next((i for i in range(1, count) if o_ent[i] == 0), count)
        for k in range(n):
            oa, na = base + o_ent[k], base + n_ent[k]
            if oa == at or oa + 0x200 == at:
                continue
            if orig[oa:oa + 3] == b"FEY":
                assert fey.decompress(grown, na)[0] == fey.decompress(orig, oa)[0]
            elif orig[oa + 0x200:oa + 0x203] == b"FEY":
                assert grown[na:na + 0x200] == orig[oa:oa + 0x200]
                assert fey.decompress(grown, na + 0x200)[0] == fey.decompress(orig, oa + 0x200)[0]
