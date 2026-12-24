"""The build must refuse a dump that isn't in rom.sha1, for each disc."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402


def test_both_discs_listed():
    text = (ROOT / "rom.sha1").read_text(encoding="utf-8")
    assert "(Disc 1).bin" in text and "(Disc 2).bin" in text


def test_wrong_dump_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(check_rom, "ROOT", tmp_path)
    (tmp_path / "a.bin").write_bytes(b"wrong")
    listing = tmp_path / "rom.sha1"
    listing.write_text("0" * 40 + "  a.bin\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="Wrong revision"):
        check_rom.check(listing)
