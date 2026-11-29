"""The torch you place (#431): made from wood, fiber and coal by hand, set on the floor or hung on a wall beside its
tile, a light like the campfire's (what shuns the light keeps out of it), and back in the pack when taken down."""

from helpers import run

from nexel_worlds.tiles import DIRS, RECIPES


def test_a_torch_is_wood_fiber_and_coal_by_hand_four_at_a_time(world):
    sim, a = world
    assert RECIPES["torch"].inputs == {"wood": 1, "fiber": 1, "coal": 1} and RECIPES["torch"].station is None
    for k in ("wood", "fiber", "coal"):
        a.add(k, 1)
    assert run(sim, a, "craft", {"item": "torch"})["ok"]
    assert a.count("torch") == 4 and not a.count("coal")


def test_a_torch_stands_on_the_floor_or_hangs_on_the_wall_on_each_side(world):
    sim, a = world
    a.add("torch", 5)
    assert run(sim, a, "place", {"dir": "E", "item": "torch"})["ok"]
    assert sim.world.block(a.x + 1, a.y) == "torch"
    for side, (dx, dy) in DIRS.items():                  # a wall on that side of the tile north of you, the torch hung on it
        sim.world.set(a.x + dx, a.y - 1 + dy, block="wood_wall" if side in "NS" else "stone_wall")
    for side in DIRS:
        assert run(sim, a, "place", {"dir": "N", "item": "torch", "wall": side})["ok"], side
        assert sim.world.block(a.x, a.y - 1) == "torch_" + side.lower()
        assert run(sim, a, "dig", {"dir": "N"})["ok"] and sim.world.block(a.x, a.y - 1) == "none"
    assert a.count("torch") == 4                         # (each taken down is back in the pack)


def test_a_torch_hangs_only_on_a_wall(world):
    sim, a = world
    a.add("torch", 1)
    sim.world.set(a.x + 1, a.y - 1, block="fence")
    r = run(sim, a, "place", {"dir": "E", "item": "torch", "wall": "N"})
    assert not r["ok"] and r["data"]["why"] == "torch_wall" and a.count("torch") == 1
    assert not run(sim, a, "place", {"dir": "E", "item": "torch", "wall": "up"})["ok"]


def test_a_hung_torch_lights_round_it_like_a_campfire(world):
    sim, a = world
    x, y = a.x + 30, a.y
    assert not sim.lit(x, y)
    sim.world.set(x + 4, y - 3, block="wood_wall")
    sim.world.set(x + 4, y - 2, block="torch_n")
    assert sim.lit(x, y) and not sim.lit(x - 4, y)


def test_a_torch_goes_by_a_pit_on_the_floor_and_on_its_wall(world):
    """#442: what is placed by hand goes wherever a block goes, by a drop in the land too: a torch on a pit's rim,
    on the floor or hung on a wall beside it."""
    sim, a = world
    a.add("torch", 2)
    x, y = a.x, a.y
    sim.world.set(x + 2, y, level=sim.world.level(x + 2, y) - 1)          # a pit dug in flat land: (x + 1, y) a rim
    assert sim.world.rim(x + 1, y)
    assert run(sim, a, "place", {"dir": "E", "item": "torch"})["ok"] and sim.world.block(x + 1, y) == "torch"
    assert run(sim, a, "dig", {"dir": "E"})["ok"]
    sim.world.set(x + 1, y - 1, block="stone_wall")
    assert run(sim, a, "place", {"dir": "E", "item": "torch", "wall": "N"})["ok"] and sim.world.block(x + 1, y) == "torch_n"


def test_no_tile_shadows_a_body_in_the_grid_legend():
    """#446: the torches had the letters of the Nyxwing (A), Old Mossback (G), a person (P), a tusker (D) and a pincer
    (I); the tiles came last in the legend, so an agent read a north-wall torch as the Nyxwing. One letter, one thing."""
    from nexel_worlds.devtools import STAMP_SKIP
    from nexel_worlds.sim.specs import BODIES, LEGEND
    from nexel_worlds.tiles import BLOCKS, GROUNDS
    tiles = [b.char for b in BLOCKS if b.name != "none"] + [g.char for g in GROUNDS]
    assert len(tiles) == len(set(tiles)) and not set(tiles) & set(BODIES), sorted(set(tiles) & set(BODIES))
    assert STAMP_SKIP not in tiles and STAMP_SKIP not in LEGEND      # (a stamp's "leave this tile": "|" was no letter, then the torch's, and a test's cave was walled with torches, #453)
    assert {LEGEND[c] for c in BODIES} == set(BODIES.values())
