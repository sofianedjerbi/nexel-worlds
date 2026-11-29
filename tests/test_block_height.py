"""A tile's block stays at the height it stands at when a tunnel is dug under it (#450: "the tree is on the tunnel
floor"; the next dig from below felled it, and it stopped whoever walked or jumped in the tunnel)."""

import pytest
from helpers import run

from nexel_worlds.views import Views
from nexel_worlds.world import Store, World


class Screen(Views):
    def __init__(self, sim):
        self.sim = sim


def tunnel_under(s, a, block="tree"):
    """A pit where you stand, four layers down, and the tile east of you with `block` on its ground: two cells of it
    dug open from the pit. -> the tile."""
    x, y = a.x, a.y
    s.world.set(x + 1, y, level=0, block=block)
    s.world.set(x + 2, y, level=0, block="none")
    s.world.set(x, y, level=-4, block="none")
    a.add("pickaxe")
    for z in (-3, -2):
        r = run(s, a, "dig", {"dir": "E", "z": z, "x": x + 1, "y": y, "with": "pickaxe"})
        assert r.get("ok") and r["cell"] == [x + 1, y, z], str(r)
    assert s.world.surfaces(x + 1, y) == [-4, 0] and s.world.level(x + 1, y) == -4
    return x + 1, y


def test_a_tree_stays_on_top_of_the_tunnel_dug_under_it(world):
    s, a = world
    x, y = tunnel_under(s, a)
    assert s.world.block(x, y) == "tree" and s.world.stands(x, y) == 0
    assert s.thing(x, y, 0) == "tree" and s.thing(x, y, -4) == "none"


def test_a_dig_from_the_tunnel_never_fells_the_tree_over_it(world):
    s, a = world
    x, y = tunnel_under(s, a)
    for z in (-1, 0):
        s.world.set_cell(a.x, a.y, z, True)                      # land over your own head too: a tunnel, not a pit under the sky
    wood = a.count("wood")
    r = run(s, a, "dig", {"dir": "E"})                           # (the tunnel's own cell is open: nothing of the tree's is in it)
    assert r.get("error") == "out_of_range", str(r)
    assert s.world.block(x, y) == "tree" and a.count("wood") == wood


def test_the_tunnel_under_a_tree_is_walked_and_the_tree_still_stops_who_is_up_there(world):
    s, a = world
    x, y = tunnel_under(s, a)
    assert s.stand(x, y, -4) and not s.stand(x, y, 0)
    r = run(s, a, "step", {"dir": "E"})
    assert r.get("ok") and (a.x, a.y, s.height(a)) == (x, y, -4), str(r)


def test_the_tree_is_chopped_from_beside_it_up_on_the_land(world):
    s, a = world
    x, y = tunnel_under(s, a)
    a.x, a.z = x + 1, 0
    assert s.height(a) == 0
    r = run(s, a, "dig", {"dir": "W"})
    assert r.get("ok") and s.world.block(x, y) != "tree", str(r)


def test_a_rock_over_a_tunnel_goes_back_to_the_ground_when_the_tunnel_is_filled(world):
    s, a = world
    x, y = tunnel_under(s, a, "rock")
    assert s.world.stands(x, y) == 0 and (x, y) in s.world.stood
    for z in (-3, -2):
        s.world.set_cell(x, y, z, True)
    assert s.world.stands(x, y) == s.world.level(x, y) == 0 and (x, y) not in s.world.stood


def test_the_height_goes_with_the_block_and_into_the_save(world):
    s, a = world
    x, y = tunnel_under(s, a)
    s.world.flush()
    again = World(Store(s.world.store.path))
    assert again.block(x, y) == "tree" and again.stands(x, y) == 0 and again.level(x, y) == -4
    s.world.set(x, y, block="none")                              # the tree gone: what is put there next is on the tunnel's floor
    s.world.set(x, y, block="rock")
    assert s.world.stands(x, y) == -4
    s.world.flush()
    assert World(Store(s.world.store.path)).stands(x, y) == -4


def test_a_screen_is_told_the_height_with_the_tile_and_with_the_land_it_asks_for(world):
    s, a = world
    x, y = tunnel_under(s, a)
    last = [e for e in a.events if e["type"] == "tile" and (e["dx"], e["dy"]) == (1, 0)][-1]
    assert last["at"] == 0, str(last)
    assert Screen(s).region(a.x - 2, a.y - 2, 5, 5).get("stood") == {str(2 * 5 + 3): 0}
    for z in (-3, -2):
        s.set_cell(x, y, z, True)                                # the tunnel filled again: nothing more to say than the tile
    last = [e for e in a.events if e["type"] == "tile" and (e["dx"], e["dy"]) == (1, 0)][-1]
    assert "at" not in last and "stood" not in Screen(s).region(a.x - 2, a.y - 2, 5, 5), str(last)


@pytest.mark.parametrize("block, tool, args", [("chest", "take", {"item": "wood"}), ("sign", "read_sign", {}), ("mailbox", "open_mail", {}), ("campfire", "ignite", {})])
def test_what_stands_over_a_tunnel_is_not_used_from_under_it(world, block, tool, args):
    """#482: a chest up on the land was opened from the tunnel dug under it (the tunnel's floor is the ground nearest
    you there, and reach was measured to it). From the land beside it, it still is."""
    s, a = world
    x, y = tunnel_under(s, a, block=block)
    for z in (-1, 0):
        s.world.set_cell(a.x, a.y, z, True)                      # (land over your own head: a tunnel)
    r = run(s, a, tool, {"dir": "E", **args})
    assert r.get("error") == "out_of_range", str(r)
    a.x, a.y, a.z = x + 1, y, None                               # up on the land, east of it
    r = run(s, a, tool, {"dir": "W", **args})
    assert r.get("error") != "out_of_range", str(r)
