"""Placing by a drop in the land: a hill's rim, the side of a dug pit."""

from helpers import run
from test_relief import plateau


def test_a_thing_placed_by_hand_goes_on_a_rim_and_a_footprint_does_not(world):
    """The owner, 2026-11-28 (#439): what you place by hand goes wherever a block goes, a hill's rim and the side of a
    dug pit too (a pit made the 8 tiles round it rims: no wall by it). What has a footprint keeps to one level, clear
    of the edge."""
    sim, a = world
    plateau(sim, a)
    assert sim.world.edge(a.x + 2, a.y - 2) and sim.world.rim(a.x + 4, a.y - 4) and not sim.world.rim(a.x + 2, a.y - 4)
    a.add("chest", 1)
    a.add("well", 1)
    a.x, a.y = a.x + 2, a.y - 4                              # on the plateau, two tiles from its south edge
    assert run(sim, a, "place", {"dir": "S", "item": "well"})["error"] == "cliff_edge"      # (its 2x2 reaches the rim)
    a.y += 1
    assert sim.world.rim(a.x, a.y + 1)
    out = run(sim, a, "place", {"dir": "S", "item": "chest"})                              # on the rim: it stays
    assert "error" not in out and sim.world.block(a.x, a.y + 1) == "chest", out
    x, y = a.x, a.y - 2                                      # a pit dug in flat land: a fence goes by it (a wall, when there were walls: #457)
    sim.world.set(x + 2, y, level=sim.world.level(x + 2, y) - 1)
    a.x, a.y = x, y
    a.add("fence", 1)
    assert sim.world.rim(x + 1, y)
    out = run(sim, a, "place", {"dir": "E", "item": "fence"})
    assert "error" not in out and sim.world.block(x + 1, y) == "fence", out
