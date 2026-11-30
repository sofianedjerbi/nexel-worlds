"""Observe's built layer (#622): where a tile's ground column holds built cells the game will not dig under another,
as a screen draws the wall; the grid shows the land under them."""

from helpers import run


def test_an_agent_sees_which_tiles_hold_built_cells_and_from_what_height(world):
    """#622: the grid shows the land under a plank wall, the heights its top: a 3-high plank wall read like a hill 3
    up, but only the hill is dug into at head height (a built cell under another is not). The built layer says the
    lowest built cell of each ground column; land, a stone wall (land cells) and a roofed room's floor are not in it."""
    from nexel_worlds.sim.constants import VIEW_R
    from nexel_worlds.sim.observe import height_char
    sim, a = world
    o = sim.observe(a)
    assert "built" not in o
    grid = o["grid"]
    lv = sim.world.level(a.x + 1, a.y)
    for z in range(lv + 1, lv + 4):
        sim.set_block(a.x + 1, a.y, z, "plank")                          # (a plank wall 3 high, E)
    sim.world.set(a.x - 1, a.y, level=lv + 3)                            # (land 3 up, W)
    sim.wall_of_blocks(a.x, a.y + 1, 0, "stone_block")                   # (stone: land cells, S)
    sim.set_block(a.x, a.y - 1, sim.world.level(a.x, a.y - 1) + 3, "roof")  # (a roof with air under it, N)
    o = sim.observe(a)
    built = o["built"]
    assert built[VIEW_R][VIEW_R + 1] == height_char(lv + 1), built[VIEW_R]
    assert built[VIEW_R][VIEW_R - 1] == "-" and built[VIEW_R + 1][VIEW_R] == "-" and built[VIEW_R][VIEW_R] == "-"
    assert built[VIEW_R - 1][VIEW_R] == "-", built[VIEW_R - 1]           # (under a roof: the room's floor is the land)
    assert o["grid"][VIEW_R][VIEW_R + 1] == grid[VIEW_R][VIEW_R + 1]     # (the grid as it was)
    assert run(sim, a, "dig", {"dir": "E", "z": sim.height(a) + 2})["error"] == "bad_target"      # (what it is for)


def test_the_built_layer_marks_only_built_cells_the_game_will_not_dig(world):
    """#623 review: a hill over a cave seen from outside (the height shown is the hill's, not the cave floor's run), a
    flight of stairs (taken whole) and land laid over a plank (the land on top is dug) are not marked; a plank wall
    under land is not marked either: its top is land, dug first."""
    from nexel_worlds.sim.constants import VIEW_R
    sim, a = world
    sim.world.set(a.x, a.y, level=4)                                     # (me on land 4 high, outside)
    x = a.x + 1
    sim.world.set(x, a.y, level=0)
    for z in range(4, 7):
        sim.world.set_cell(x, a.y, z, True)                              # (a hill 4..6 over a cave 1..3, E)
    sim.set_block(x, a.y, 1, "plank")                                    # (a plank on the cave floor)
    for z in (1, 2, 3):
        sim.set_block(a.x - 1, a.y, z, "stairs")                         # (a flight 3 high, W)
    sim.set_block(a.x, a.y + 1, 1, "plank")
    for z in (2, 3):
        sim.world.set_cell(a.x, a.y + 1, z, True)                        # (land over a plank, S)
    o = sim.observe(a)
    b = o.get("built") or ["-" * (2 * VIEW_R + 1)] * (2 * VIEW_R + 1)
    assert (b[VIEW_R][VIEW_R + 1], b[VIEW_R][VIEW_R - 1], b[VIEW_R + 1][VIEW_R]) == ("-", "-", "-"), (b[VIEW_R], b[VIEW_R + 1])
    assert run(sim, a, "dig", {"dir": "E", "z": sim.height(a) + 1, "with": "pickaxe"})["ok"]      # (the hill is dug)
