"""Falls in your own step (sim/core.py interrupt, entities.py Action.finish) and what a long one costs."""

import pytest
from helpers import run
from test_relief import plateau

from nexel_worlds.sim.constants import FALL_HP, FALL_SAFE


def test_a_fall_that_kills_you_in_your_own_step_kills_you(world):
    """gatsu0, 2026-11-22: a fall in a walk took its last hearts and it went on with -4 hp, then -13: the death
    closed the walk from inside itself ("generator already executing") and stopped half way. Now you die whole."""
    sim, a = world
    x, y = a.x, a.y
    plateau(sim, a, h=9)
    a.x, a.y, a.z, a.hp = x, y - 2, 9, 2
    deaths = a.deaths
    r = run(sim, a, "walk", {"dir": "S"})
    assert a.deaths == deaths + 1 and a.hp > 0 and r.get("error") != "bug", (r, a.hp)


def test_a_fall_of_eight_layers_costs_two_and_a_half_hearts(world):
    """The browser's fall (tests/e2e/test_e2e_fall.py) walks off a tower eight high, whole: it shows "-2.5" and
    leaves you under 16 hp. The number is the world's: 5 layers over what is safe, half a heart each."""
    sim, a = world
    x, y = a.x, a.y
    plateau(sim, a, h=8)
    a.x, a.y, a.z, a.hp = x, y - 2, 8, 20
    r = run(sim, a, "walk", {"dir": "S"})
    assert r["ok"] and r["fell"] == 8 and r["damage"] == 5 and sim.height(a) == 0
    assert a.hp == 15 and a.hp < 16



@pytest.mark.parametrize("h", [4, 8, 20])
def test_a_fall_into_water_costs_nothing_whatever_its_height(world, h):
    """The owner, 2026-11-28 (#246): off a ledge into a pond you lost a heart and a half, as onto stone. Water takes the fall:
    no damage, no `fall` event (the page's shake and hearts follow it), from any height. The same step onto land still hurts."""
    sim, a = world
    x, y = a.x, a.y
    plateau(sim, a, h=h)
    sim.world.set(x, y - 1, ground="water", block="none")
    a.x, a.y, a.z, a.hp = x, y - 2, h, 20
    told, emit = [], sim.emit
    sim.emit = lambda t, *k, **d: (told.append(t), emit(t, *k, **d))[1]
    r = run(sim, a, "step", {"dir": "S"})
    assert r["ok"] and (a.x, a.y) == (x, y - 1) and sim.swimming(a), (r, a.x, a.y, a.z)
    assert a.hp == 20 and "fell" not in r and "damage" not in r and "fall" not in told, (r, a.hp, told)
    a.x, a.y, a.z = x + 1, y - 2, h                       # (the tile beside it is land: the fall's own cost)
    r = run(sim, a, "walk", {"dir": "S"})
    assert r.get("fell") == h and r["damage"] == (h - FALL_SAFE) * FALL_HP and "fall" in told, (r, told)
