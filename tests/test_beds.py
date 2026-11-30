"""Beds (#502): one for each way its head points, set down away from you; sleeping in any makes it where you wake
after dying, and adds no health."""

import pytest
from helpers import clear, run

from nexel_worlds import tiles as T

WAYS = {"N": "bed", "E": "bed_e", "S": "bed_s", "W": "bed_w"}


@pytest.mark.parametrize("way", "NESW")
def test_a_bed_is_set_down_with_its_head_away_from_you(world, way):
    sim, a = world
    clear(sim, a, r=4)
    a.add("bed", 1)
    dx, dy = T.DIRS[way]
    assert run(sim, a, "place", {"dir": way, "item": "bed"})["ok"]
    assert sim.world.block(a.x + dx, a.y + dy) == WAYS[way]


def test_a_bed_is_set_down_the_way_that_is_said(world):
    sim, a = world
    clear(sim, a, r=4)
    a.add("bed", 2)
    assert run(sim, a, "place", {"dir": "N", "item": "bed", "face": "W"})["ok"] and sim.world.block(a.x, a.y - 1) == "bed_w"
    r = run(sim, a, "place", {"dir": "E", "item": "bed", "face": "up"})
    assert r["error"] == "bad_args" and sim.world.block(a.x + 1, a.y) == "none" and a.count("bed") == 1


@pytest.mark.parametrize("block", sorted(T.BED_BLOCKS))
def test_sleeping_in_any_bed_adds_no_health_and_is_where_you_wake(world, block):
    sim, a = world
    clear(sim, a, r=4)
    sim.world.set(a.x + 1, a.y, block=block)
    a.hp = 5
    assert run(sim, a, "sleep", {"dir": "E"})["ok"]
    assert a.hp == 5 and a.spawn == [a.x + 1, a.y]
    bed = (a.x + 1, a.y)
    sim.kill_agent(a, "dev", None)
    assert abs(a.x - bed[0]) + abs(a.y - bed[1]) == 1          # beside it


@pytest.mark.parametrize("block", sorted(T.BED_BLOCKS))
def test_a_bed_taken_down_is_a_bed_again(world, block):
    sim, a = world
    clear(sim, a, r=4)
    sim.world.set(a.x + 1, a.y, block=block)
    assert run(sim, a, "dig", {"dir": "E"})["ok"] and sim.world.block(a.x + 1, a.y) == "none"
    assert a.count("bed") == 1 or any("bed" in pile for pile in sim.items.values())
