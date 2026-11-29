"""The bar's slots (web/js/ui.js slotOrder), run here alone under node: a slot saved under the name of a wall of before
holds the blocks the wall became (#460: after #459 the hand that held walls held something else, and build mode said
"Pick a block to place" with 398 stone blocks in the pack)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from nexel_worlds.rules import rules_table

UI = Path(__file__).parent.parent / "src" / "nexel_worlds" / "web" / "js" / "ui.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def order(saved, inv, hand=0):
    """The bar after slotOrder(inv), the page having `saved` in its storage and slot `hand` in hand."""
    src = UI.read_text()
    part = src[src.index("let slots = "):src.index("// The hand is a slot of the bar")]
    js = ("const q = JSON.parse(require('fs').readFileSync(0, 'utf8')), kept = {'nexel-slots': JSON.stringify(q.saved)};\n"
          "const localStorage = {getItem: (k) => kept[k] || null, setItem: (k, v) => { kept[k] = v; }}, BAR = 10, handSlot = q.hand, RULES = q.rules;\n"
          + part + "\nconsole.log(JSON.stringify([slotOrder(q.inv), JSON.parse(kept['nexel-slots'])]));")
    r = subprocess.run([NODE, "-e", js], input=json.dumps({"saved": saved, "inv": inv, "hand": hand, "rules": rules_table()}),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    now, stored = json.loads(r.stdout)
    assert now == stored, f"the bar {now} is not the one kept {stored}"
    return now


def test_a_slot_saved_as_a_wall_holds_the_blocks_it_became():
    inv = {"stone_block": 398, "plank": 2, "hoe": 4, "dirt": 134}
    bar = order(["stone_wall", "hoe", "wood_wall"], inv)
    assert bar[:3] == ["stone_block", "hoe", "plank"], f"bar {bar}"
    assert sorted(n for n in bar if n) == sorted(inv), f"bar {bar}"       # (each thing once, the earth in a free slot)


def test_a_wall_slot_empties_when_its_blocks_have_a_slot_already():
    bar = order(["wood_wall", "plank", "hoe"], {"plank": 3, "hoe": 1})
    assert bar[:3] == [None, "plank", "hoe"] and bar.count("plank") == 1, f"bar {bar}"


def test_the_bar_is_as_it_was_for_everything_else():
    bar = order(["hoe", None, "dirt", "gone"], {"hoe": 1, "dirt": 2, "stone": 5}, hand=1)
    assert bar[:4] == ["hoe", None, "dirt", "stone"], f"bar {bar}"       # (the hand's empty slot is taken last; what is gone leaves its slot)
