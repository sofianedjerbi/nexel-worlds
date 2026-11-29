"""Tools and armour wear out (sim/durability.py, #505): a use takes from the one in use, the end breaks it, the next of
the stack is new, and what is worn is saved."""

from helpers import run
from test_wild import put

from nexel_worlds.sim.durability import LIFE
from nexel_worlds.sim.entities import Agent
from nexel_worlds.tiles import ARMOR, TOOLS, WEAPONS


def broke(a):
    return [e["item"] for e in a.events if e.get("type") == "broke"]


def test_every_tool_weapon_and_piece_of_armour_has_a_life_and_a_long_one():
    assert set(TOOLS) | set(WEAPONS) | set(ARMOR) | {"hoe"} == set(LIFE)
    assert min(LIFE[t] for t in (*TOOLS, *WEAPONS, "hoe")) >= 150 and LIFE["pickaxe"] == 300 and LIFE["titanium_pickaxe"] == 1200
    for kind in ("axe", "pickaxe"):                            # a better tier lasts longer
        tiers = sorted((i, LIFE[t]) for t, (k, i) in TOOLS.items() if k == kind)
        assert [n for _, n in tiers] == sorted({n for _, n in tiers}), tiers


def test_a_tool_wears_by_the_work_it_does_and_not_in_a_hand_that_does_without_it(world):
    sim, a = world
    a.add("hoe"); a.add("axe"); a.add("pickaxe")
    assert run(sim, a, "dig", {"dir": "N", "with": "hoe"})["ok"] and a.used == {"hoe": 1}
    sim.world.set(a.x + 1, a.y, block="tree")
    assert run(sim, a, "dig", {"dir": "E", "with": "axe"})["ok"] and a.used == {"hoe": 1, "axe": 1}
    sim.world.set(a.x - 1, a.y, block="tree")
    assert run(sim, a, "dig", {"dir": "W", "with": "pickaxe"}, limit=5000)["ok"]      # a tree felled with a pickaxe in hand: by hand
    sim.world.set(a.x, a.y + 1, block="tree")
    assert run(sim, a, "dig", {"dir": "S"}, limit=5000)["ok"] and a.used == {"hoe": 1, "axe": 1}


def test_at_its_end_it_breaks_and_the_next_of_the_stack_is_new(world):
    sim, a = world
    a.add("hoe", 2); a.used["hoe"] = LIFE["hoe"] - 1
    assert run(sim, a, "dig", {"dir": "N", "with": "hoe"})["ok"]                      # the last tile it tills is tilled
    assert sim.world.ground(a.x, a.y - 1) == "tilled" and a.count("hoe") == 1 and a.used == {} and broke(a) == ["hoe"]
    assert run(sim, a, "dig", {"dir": "E", "with": "hoe"})["ok"] and a.used == {"hoe": 1} and a.count("hoe") == 1


def test_a_blow_wears_the_weapon_and_the_armour_that_turns_it(world):
    sim, a = world
    cow = put(sim, "cow", a.x + 1, a.y)
    a.add("iron_sword")
    assert run(sim, a, "attack", {"target": cow.id, "with": "iron_sword"})["ok"] and a.used == {"iron_sword": 1}
    a.used = {}
    a.worn = {"head": "iron_helmet", "top": "linen_shirt"}
    boar = put(sim, "tusker", a.x, a.y + 1, cooldown=10 ** 6)
    sim.bite(boar, a, 10)
    assert a.used == {"iron_helmet": 10 * ARMOR["iron_helmet"] / 100}                 # by what it turned; a shirt turns nothing
    a.used["iron_helmet"] = LIFE["iron_helmet"] - .5
    hp = a.hp
    sim.bite(boar, a, 10)
    assert hp - a.hp == sim.guarded(Agent(0, "x", 0, 0, worn={"head": "iron_helmet"}), 10)   # its last blow is turned still
    assert a.worn == {"top": "linen_shirt"} and not a.count("iron_helmet") and a.used == {} and broke(a) == ["iron_helmet"]


def test_what_is_worn_out_of_it_is_kept_and_seen(world):
    sim, a = world
    a.add("axe"); a.used["axe"] = 7
    assert a.to_json()["used"] == {"axe": 7} and Agent(**a.to_json()).used == {"axe": 7}
    assert sim.observe(a)["self"]["used"] == {"axe": 7}
    a.add("axe", -1); a.add("axe")                              # dropped and picked up again: as worn as it was
    assert a.used == {"axe": 7}
