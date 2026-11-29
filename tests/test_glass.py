"""Glass (#135): a built block you see through. Made at a fire, laid and taken back as planks are, and a wall of it
closes a room as any block does."""

from helpers import run
from test_block_walls import flat


def ring(sim, a, high):
    """Glass round you, a ring five tiles a side, `high` blocks high, a door in the middle of its east side."""
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if max(abs(dx), abs(dy)) == 2 and (dx, dy) != (2, 0):
                for z in range(1, high + 1):
                    sim.floors.get(a.x + dx, a.y + dy, z) or sim.set_block(a.x + dx, a.y + dy, z, "glass")
    sim.world.set(a.x + 2, a.y, block="door")


def test_glass_is_made_at_a_fire_laid_and_taken_back(world):
    sim, a = world
    flat(sim, a, 0)
    a.inventory.update({"stone": 2, "coal": 1})
    r = run(sim, a, "craft", {"recipe": "glass"})
    assert not r["ok"] and r["error"] == "need_station" and a.count("stone") == 2, str(r)     # no fire near: nothing melts
    sim.world.set(a.x + 1, a.y, block="campfire")
    assert run(sim, a, "craft", {"recipe": "glass"})["ok"] and a.count("glass") == 2 and not a.count("stone") and not a.count("coal")
    z = sim.world.level(a.x, a.y - 1) + 1
    r = run(sim, a, "place", {"dir": "N", "item": "glass"})                         # by hand: a block on the ground you face
    assert r["ok"] and r["z"] == z, str(r)
    assert sim.floors.get(a.x, a.y - 1, z) == ["glass", "none"] and sim.world.solid(a.x, a.y - 1, z) and a.count("glass") == 1
    assert run(sim, a, "place", {"dir": "N", "item": "glass", "z": z + 1})["ok"]    # ...and one on it
    assert sim.floors.get(a.x, a.y - 1, z + 1) == ["glass", "none"] and a.count("glass") == 0
    assert run(sim, a, "dig", {"dir": "N", "z": z + 1})["ok"]                       # taken back: the block itself
    assert sim.floors.get(a.x, a.y - 1, z + 1) is None and a.count("glass") == 1, str(dict(a.inventory))


def test_a_room_of_glass_two_high_is_sheltered(world):
    sim, a = world
    flat(sim, a, 0)
    ring(sim, a, 1)
    assert not sim.sheltered(a.x, a.y)                                              # (one high: steps, no room)
    ring(sim, a, 2)
    assert sim.sheltered(a.x, a.y) and not sim.sheltered(a.x + 4, a.y)
