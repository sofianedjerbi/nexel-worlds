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


def test_no_block_shares_a_char_with_the_grid_s_own_marks():
    """The observation grid writes its own chars over the land's (sim/observe.py: you, items lying there, running water,
    another agent): a block with one of them reads as that mark, and the legend names one or the other. A bed laid with
    its head to the west had the items' "$" (#593): an agent saw a pile, and the legend called every pile a bed."""
    from nexel_worlds.sim import observe as O
    from nexel_worlds.sim.specs import LEGEND
    from nexel_worlds.tiles import BLOCKS, GROUNDS
    marks = {O.YOU: "you", O.ITEMS: "items", O.WATER: "water", O.AGENT: "agent"}
    own = {O.WATER: "water"}                              # (running water's mark is water's own char: the same thing)
    clash = [(t.name, t.char, marks[t.char]) for t in (*BLOCKS, *GROUNDS) if t.char in marks and own.get(t.char) != t.name]
    assert not clash, f"blocks or grounds with a grid mark's char [name, char, mark]: {clash}"
    assert LEGEND[O.ITEMS] == "items on ground", f"the legend's {O.ITEMS!r}: {LEGEND[O.ITEMS]!r}"


@pytest.mark.parametrize("way", "NESW")
def test_a_bed_turned_east_or_west_lies_on_two_tiles(world, way):
    """#542: a bed turned east or west covers its head's tile too (its picture is two tiles wide), a part you cannot walk
    on nor build on; turned north or south it is on its one tile."""
    sim, a = world
    clear(sim, a, r=4)
    a.add("bed", 1)
    dx, dy = T.DIRS[way]
    assert run(sim, a, "place", {"dir": way, "item": "bed"})["ok"]
    head = (a.x + 2 * dx, a.y + 2 * dy)
    if way in "EW":
        assert sim.world.block(*head) == "part" and T.structure_at(sim.world.block, *head) == (a.x + dx, a.y + dy, WAYS[way])
        from nexel_worlds.devtools import dev_op
        dev_op(sim, a, "dev_teleport", {"x": head[0] + dx, "y": head[1]})   # (beside its head, the far side)
        run(sim, a, "step", {"dir": "W" if way == "E" else "E"})
        assert (a.x, a.y) == (head[0] + dx, head[1]), f"the bed's head is walked on: {(a.x, a.y)}"
    else:
        assert sim.world.block(*head) == "none"


def test_a_bed_whose_head_has_no_room_is_not_set_down(world):
    sim, a = world
    clear(sim, a, r=4)
    a.add("bed", 1)
    sim.world.set(a.x + 2, a.y, block="rock")
    r = run(sim, a, "place", {"dir": "E", "item": "bed"})
    assert not r["ok"] and r["error"] == "occupied", r
    assert sim.world.block(a.x + 1, a.y) == "none" and a.count("bed") == 1


@pytest.mark.parametrize("way", "EW")
def test_a_bed_taken_down_by_its_head_goes_whole(world, way):
    sim, a = world
    from nexel_worlds.devtools import dev_op
    clear(sim, a, r=5)
    a.add("bed", 1)
    x, y, (dx, _) = a.x, a.y, T.DIRS[way]
    assert run(sim, a, "place", {"dir": way, "item": "bed"})["ok"]
    dev_op(sim, a, "dev_teleport", {"x": x + 3 * dx, "y": y})     # (beside its head, the far side)
    assert run(sim, a, "dig", {"dir": "W" if way == "E" else "E"})["ok"]
    assert sim.world.block(x + dx, y) == "none" and sim.world.block(x + 2 * dx, y) == "none"
    assert a.count("bed") == 1 or any("bed" in pile for pile in sim.items.values())


def test_a_sleep_aimed_at_a_bed_s_head_lies_in_the_bed(world):
    sim, a = world
    from nexel_worlds.devtools import dev_op
    clear(sim, a, r=5)
    a.add("bed", 1)
    x, y = a.x, a.y
    assert run(sim, a, "place", {"dir": "E", "item": "bed"})["ok"]
    dev_op(sim, a, "dev_teleport", {"x": x + 3, "y": y})
    r = run(sim, a, "sleep", {"dir": "W"})
    assert r["ok"] and a.spawn == [x + 1, y], (r, a.spawn)


def test_a_bed_set_down_on_one_tile_before_takes_no_other_s_part_with_it(world):
    """A bed turned east set down before #542 is on its one tile: a well's part beside it, where its head would be, is
    the well's: taken down, the bed leaves it."""
    sim, a = world
    clear(sim, a, r=5)
    sim.world.set(a.x + 2, a.y, block="well")            # (its footprint: x, x + 1, rows y and y - 1)
    sim.world.set(a.x + 3, a.y, block="part")
    sim.world.set(a.x + 2, a.y - 1, block="part")
    sim.world.set(a.x + 3, a.y - 1, block="part")
    sim.world.set(a.x + 1, a.y, block="bed_w")           # (its head would be on your tile: none there)
    sim.world.set(a.x + 1, a.y + 1, block="bed_e")       # (its head would be the well's: no, a tile south of it)
    assert run(sim, a, "dig", {"dir": "E"})["ok"] and sim.world.block(a.x + 1, a.y) == "none"
    assert [sim.world.block(a.x + 2 + i, a.y - j) for j in range(2) for i in range(2)] == ["well", "part", "part", "part"]


def test_a_bed_upstairs_turned_east_lies_on_two_cells_and_goes_whole(world):
    sim, a = world
    clear(sim, a, r=5)
    x, y, z0 = a.x, a.y, sim.height(a)
    for i in range(-1, 4):
        sim.set_block(x + i, y, z0 + 5, "plank")
    a.z = z0 + 5
    a.add("bed", 1)
    sim.set_block(x + 3, y, z0 + 5, "plank", "chair")
    r = run(sim, a, "place", {"x": x - 1, "y": y, "z": z0 + 5, "item": "bed", "face": "W"})
    assert not r["ok"] and r["error"] == "bad_target", r                     # (no floor under its head)
    r = run(sim, a, "place", {"x": x + 2, "y": y, "z": z0 + 5, "item": "bed", "face": "E"})
    assert not r["ok"] and r["error"] == "occupied", r                       # (its head's cell has a chair)
    r = run(sim, a, "place", {"x": x + 1, "y": y, "z": z0 + 5, "item": "bed", "face": "E"})
    assert r["ok"], r
    assert sim.floors.get(x + 1, y, z0 + 5) == ["plank", "bed_e"] and sim.floors.get(x + 2, y, z0 + 5) == ["plank", "part"]
    r = run(sim, a, "dig", {"x": x + 2, "y": y, "z": z0 + 5})                 # (its head)
    assert r["ok"] and r["got"] == {"bed": 1}, r
    assert sim.floors.get(x + 1, y, z0 + 5) == ["plank", "none"] and sim.floors.get(x + 2, y, z0 + 5) == ["plank", "none"]
