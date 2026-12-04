"""An agent's copy of the land, made from the regions alone (stream_land.py), answers as the server does (#624): for every
tile of a world with a hill, a cave, walls, a floor and a roof built over them, a flight of stairs and a ladder, where a
step and a jump land higher (observe's step_up and jump_up) and whether the tile is sheltered."""

from types import SimpleNamespace

import pytest

from nexel_worlds.devtools import dev_op
from nexel_worlds.server import GameServer
from nexel_worlds.stream_land import ROUND, StreamLand


@pytest.fixture
def built(tmp_path):
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim = gs.sim
    a = sim.login("Ash", "tok")
    x, y = a.x, a.y
    dev_op(sim, a, "dev_stamp", {"x": x - 10, "y": y - 10, "rows": ["." * 21] * 21})                  # (flat ground to build on)
    dev_op(sim, a, "dev_stamp", {"x": x + 3, "y": y - 6, "rows": ["...."] * 3, "levels": ["2222", "2332", "2222"]})   # (a hill)
    dev_op(sim, a, "dev_col", {"tiles": [[x - 6, y + 4], [x - 5, y + 4]], "col": [0, 2, 5]})                  # (a cave: land over a floor)
    dev_op(sim, a, "dev_stamp", {"x": x - 4, "y": y - 7, "rows": ["WWWW", "W..W", "W..W", "WW+W"]})          # (a room's walls, a door)
    for i in range(4):
        for j in range(4):
            sim.set_block(x - 4 + i, y - 7 + j, 3, "roof")                                               # (its roof, laid on the walls)
    for k in range(3):
        sim.set_block(x + 6, y + 2 - k, k + 1, "stairs")                                                 # (a flight of stairs up north)
    dev_op(sim, a, "dev_stamp", {"x": x - 8, "y": y - 2, "rows": ["W", "l"]})                           # (a ladder against a wall)
    yield gs, a
    sim.close()


def test_the_agent_s_copy_says_where_a_step_lands_higher_and_what_is_sheltered(built):
    gs, a = built
    sim, R = gs.sim, 10
    land = StreamLand()
    land.add(gs.region(a.x - R - ROUND, a.y - R - ROUND, 2 * (R + ROUND) + 1, 2 * (R + ROUND) + 1))   # (the view and ROUND tiles round it: what sheltered may look at)
    wrong = []
    for y in range(a.y - R, a.y + R + 1):
        for x in range(a.x - R, a.x + R + 1):
            z = sim.height(SimpleNamespace(x=x, y=y, z=sim.world.level(x, y)))
            for jump in (False, True):
                mine, theirs = sim.ways_up(SimpleNamespace(x=x, y=y, z=z), jump), land.ways_up(SimpleNamespace(x=x, y=y, z=z), jump)
                if mine != theirs:
                    wrong.append(((x - a.x, y - a.y, z, jump), mine, theirs))
            if sim.sheltered(x, y) != land.sheltered(x, y):
                wrong.append(((x - a.x, y - a.y), "sheltered", sim.sheltered(x, y)))
    assert not wrong, wrong[:10]
    ups = sum(1 for y in range(a.y - R, a.y + R + 1) for x in range(a.x - R, a.x + R + 1)
              if land.ways_up(SimpleNamespace(x=x, y=y, z=sim.world.level(x, y)), False))
    rooms = sum(1 for y in range(a.y - R, a.y + R + 1) for x in range(a.x - R, a.x + R + 1) if land.sheltered(x, y))
    assert ups and rooms, (ups, rooms)                         # (there was something to find: steps up, and the room)


def test_a_tile_not_sent_is_not_guessed(built):   # (but by sheltered: see stream_land.py)
    gs, a = built
    land = StreamLand()
    land.add(gs.region(a.x - 2, a.y - 2, 5, 5))
    with pytest.raises(KeyError):
        land.ways_up(SimpleNamespace(x=a.x + 200, y=a.y, z=0), False)


def test_a_built_cell_dug_away_is_gone_from_the_copy_with_the_next_region(built):
    """A later region is all there is of its tiles: a roof a first region told and the second no longer has is not kept (#648)."""
    gs, a = built
    sim = gs.sim
    x, y = a.x - 4, a.y - 7                                                   # (a roof cell of the room)
    land = StreamLand()
    land.add(gs.region(x - 2, y - 2, 6, 6))
    assert land.floors.get(x, y, 3) == ["roof", "none"] and land.world.solid(x, y, 3)
    sim.set_block(x, y, 3, None)
    land.add(gs.region(x - 1, y - 1, 4, 4))
    assert land.floors.get(x, y, 3) is None and not land.world.solid(x, y, 3)
    assert land.world.col(x, y) == sim.world.col(x, y)
