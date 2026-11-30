"""A tree stays on top of the tunnel dug under it (#450: it was "on the tunnel floor", in the way of whoever walked
there, and the next dig felled it). The height it stands at comes with the tile (standing.py; tiles.js putStood)."""

DRAWN = "dirtyTiles.length === 0"


def said(game, x, y):
    """What the page has of the tile, as a string (a red names its cause)."""
    return str(game.js(f"[combAt({x}, {y}), surfacesAt({x}, {y}).join(), thingZ({x}, {y}), stand({x}, {y}, -4), stand({x}, {y}, 0), "
                       "myAt && [myAt.x, myAt.y, myAt.z]]")) + " server " + str(game.server())


def test_a_tree_stays_on_top_of_the_tunnel_dug_under_it(game):
    game.clear_area(8)
    game.give(pickaxe=1)
    x, y = game.pos()
    game.stamp(0, 1, ["T"])
    game.stamp(0, 0, ["."], levels=["d"])                     # you, four down in a hole: the tree's tile is the wall south of you
    game.rpc("dev_teleport", x=x, y=y, z=-4)
    game.wait(f"myAt && myAt.x === {x} && myAt.z === -4", 8000); game.wait(DRAWN, 8000)
    for z in (-3, -2):                                        # a tunnel into it, two cells high: the tile's lowest ground is the tunnel's floor now
        r = game.act("dig", x=x, y=y + 1, z=z, **{"with": "pickaxe"})
        assert r and r.get("ok"), str(r) + " " + said(game, x, y + 1)
    game.wait(f"surfacesAt({x}, {y + 1}).join() === '-4,0' && thingZ({x}, {y + 1}) === 0", 8000)
    here = f"[combAt({x}, {y + 1}), thingZ({x}, {y + 1}), stand({x}, {y + 1}, -4), stand({x}, {y + 1}, 0)]"
    assert game.js(here) == ["T", 0, True, False], said(game, x, y + 1)     # the tree: up on the land, and the tunnel under it open
    r = game.act("step", dir="S")                             # into the tunnel, under the tree
    assert r and r.get("ok"), str(r) + " " + said(game, x, y + 1)
    game.wait(f"myAt && myAt.x === {x} && myAt.y === {y + 1} && myAt.z === -4", 8000)
    assert game.js(here) == ["T", 0, True, False], said(game, x, y + 1)     # (and with you under it)
    assert not game.errors
