"""The debug tool's data: scene lists match the discs, the save editor writes what the game writes."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import regen  # noqa: E402
import save  # noqa: E402


@pytest.mark.parametrize("disc", (1, 2))
def test_scene_list_is_current(disc):
    assert regen.path(disc).read_text(encoding="utf-8") == regen.table(disc), "run tools/debug/regen.py --write"


def test_every_story_scene_is_listed():
    names = [n for d in (1, 2) for n, *_ in regen.rows(d)]
    assert len(names) == len(set(names))
    assert {f"s{i}" for i in regen.scenes.scenes()} <= set(names)


def test_editor_rebuilds_a_slot_the_game_wrote():
    base = ROOT / "work/saves/base.mcd"  # written by regen.py: scene 202, first eyecatch
    if not base.exists():
        pytest.skip("run tools/debug/regen.py first")
    card = bytearray(base.read_bytes())
    at = save.find(card)
    block = card[at:at + save.BLOCK]
    mine = bytearray(block)
    save.put(mine, 0, 202, 1, count=block[save.COUNT], keywords=True)
    save.refresh(mine)
    assert mine == block
