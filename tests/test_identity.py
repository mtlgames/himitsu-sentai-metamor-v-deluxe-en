"""Unpack then repack with no edits gives back the original bytes: both disc images, and STR.D with its EXE tables.

A failure on the images also means work/discN/tree is no longer pristine: delete work/discN and rebuild."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import discdata  # noqa: E402


@pytest.mark.parametrize("disc", build.DISCS)
def test_disc_repacks_identical(disc, tmp_path):
    want = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                if line.endswith(f"(Disc {disc}).bin"))
    image = build.pack(build.unpack(disc), tmp_path / "identity.bin")
    try:
        with open(image, "rb") as f:
            assert hashlib.file_digest(f, "sha1").hexdigest() == want
    finally:
        image.unlink()  # half a gigabyte; pytest keeps tmp_path


@pytest.mark.parametrize("disc", build.DISCS)
def test_str_d_repacks_identical(disc):
    data, exe = discdata.pack_str(disc, discdata.str_files(disc), discdata.exe())
    assert data == (discdata.tree(disc) / "STR.D").read_bytes()
    assert exe == discdata.exe()


def test_str_d_grown_file_moves_the_rest():
    files = discdata.str_files(1)
    grown = list(files)[3]
    files[grown] += b"x"
    data, exe = discdata.pack_str(1, files, discdata.exe())
    for i, (off, size) in discdata.str_dir(1, exe).items():
        assert data[off:off + size].startswith(files[i])
    assert discdata.str_dir(2, exe) == discdata.str_dir(2)
