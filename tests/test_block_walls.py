"""Walls are blocks (#457: "walls should be blocks ... go all-in blocks"): what a wall did, blocks somebody put do.
A torch hangs on one standing beside its tile, a room is closed by them two high, a door stands between them and
holds the block over it."""

from helpers import run
from test_land_blocks import flat

from nexel_worlds.tiles import DIRS


def put(sim, x, y, z, kind):
    """A block of a pack as the cell: stone or earth is the land, planks a built block (sim/storeys.py place_up)."""
    sim.world.set_cell(x, y, z, True)
    sim.floors.set(x, y, z, kind) if kind == "plank" else sim.placed.put(x, y, z, kind)


def test_a_torch_hangs_on_a_block_put_beside_its_tile_on_each_side(world):
    sim, a = world
    flat(sim, a, 0)
    a.add("torch", 4)
    for side, (dx, dy) in DIRS.items():                  # a block on that side of the tile north of you: stone, planks
        put(sim, a.x + dx, a.y - 1 + dy, 1, "stone_block" if side in "NE" else "plank")
    put(sim, a.x, a.y, 1, "dirt")                         # (S of that tile is your own: you stand on the block there)
    for side in DIRS:
        r = run(sim, a, "place", {"x": a.x, "y": a.y - 1, "item": "torch", "wall": side, "z": 0})
        assert r["ok"], f"{side}: {r}"
        assert sim.world.block(a.x, a.y - 1) == "torch_" + side.lower()
        sim.world.set(a.x, a.y - 1, block="none")


def test_a_torch_does_not_hang_on_the_land_itself_nor_on_a_block_lower_than_it(world):
    sim, a = world
    flat(sim, a, 0)
    a.add("torch", 1)
    sim.world.set(a.x + 2, a.y, level=1)                 # a step of the land east of the tile east of you
    r = run(sim, a, "place", {"dir": "E", "item": "torch", "wall": "E"})
    assert not r["ok"] and r["data"]["why"] == "torch_wall", str(r)
    sim.world.set(a.x + 1, a.y, level=1)                 # the torch's tile a level up, a block put at the old height north of it
    sim.world.set(a.x + 1, a.y - 1, level=0)
    put(sim, a.x + 1, a.y - 1, 1, "stone_block")
    r = run(sim, a, "place", {"dir": "E", "item": "torch", "wall": "N"})
    assert not r["ok"] and r["data"]["why"] == "torch_wall" and a.count("torch") == 1, str(r)


def room(sim, a, high, kind="stone_block"):
    """Blocks round you, a ring five tiles a side, `high` blocks high, a door in the middle of its east side."""
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if max(abs(dx), abs(dy)) == 2 and (dx, dy) != (2, 0):
                for z in range(1, high + 1):
                    put(sim, a.x + dx, a.y + dy, z, kind)
    sim.world.set(a.x + 2, a.y, block="door")


def test_a_room_of_blocks_two_high_is_sheltered_as_a_walled_one(world):
    sim, a = world
    flat(sim, a, 0)
    assert not sim.sheltered(a.x, a.y)
    room(sim, a, 2)
    assert sim.sheltered(a.x, a.y) and not sim.sheltered(a.x + 4, a.y)
    sim.world.set(a.x + 2, a.y, block="none")            # an open doorway is not a room
    assert not sim.sheltered(a.x, a.y)


def test_blocks_one_high_round_you_are_steps_not_a_room(world):
    sim, a = world
    flat(sim, a, 0)
    room(sim, a, 1, "plank")
    assert not sim.sheltered(a.x, a.y)
    room(sim, a, 2, "plank")
    assert sim.sheltered(a.x, a.y)


def test_a_block_goes_over_a_door_standing_between_blocks(world):
    sim, a = world
    flat(sim, a, 0)
    room(sim, a, 2)
    a.add("plank", 1)
    r = run(sim, a, "place", {"x": a.x + 2, "y": a.y, "item": "plank", "z": 3})
    assert r["ok"] and sim.world.solid(a.x + 2, a.y, 3) and sim.world.block(a.x + 2, a.y) == "door", str(r)
