"""Reach: what you can break, hit, use and pick up is within a circle round you, and height is distance too."""

from helpers import run
from test_wild import put

from nexel_worlds.sim import CREATURES, sec
from nexel_worlds.sim.progress import MAGNET_DELAY


def test_reach_is_a_circle_round_you(world):
    """So many tiles as the crow flies (and the half tile to the far tile's edge), not a square: its corners are out."""
    sim, a = world
    sim.world.set(a.x + 3, a.y + 1, block="flower")
    sim.world.set(a.x + 3, a.y + 2, block="flower")
    assert run(sim, a, "dig", {"x": a.x + 3, "y": a.y + 1})["ok"]                          # 3.2 tiles off: within 3 and a half
    assert run(sim, a, "dig", {"x": a.x + 3, "y": a.y + 2})["error"] == "out_of_range"     # 3.6: the corner of what was a square
    cow = put(sim, "cow", a.x + 3, a.y + 2)
    assert run(sim, a, "attack", {"target": cow.id})["error"] == "out_of_range"
    cow.x, cow.y = a.x + 2, a.y + 2
    assert run(sim, a, "attack", {"target": cow.id})["ok"]                                 # 2.8


def test_what_is_too_high_or_too_low_is_out_of_reach(world):
    """A layer is half a tile. A flower on a ledge beside you: 6 layers up is 1 tile and 3 up, 3.2 off, within reach
    (3 and a half); 8 layers is 4.1: no. The wall itself is at your own height: a pickaxe still cuts into it."""
    sim, a = world
    x, y = a.x, a.y
    sim.world.set(x + 1, y, level=6, block="flower")
    assert run(sim, a, "dig", {"dir": "E"})["ok"] and a.count("flower") == 1
    sim.world.set(x + 1, y, level=8, block="flower")
    assert run(sim, a, "dig", {"dir": "E"})["error"] == "out_of_range" and a.count("flower") == 1
    assert run(sim, a, "place", {"dir": "E", "item": "flower"})["error"] == "out_of_range"   # nor put anything up there
    sim.world.set(x, y + 1, level=8)
    a.add("pickaxe")
    assert run(sim, a, "dig", {"dir": "S", "with": "pickaxe"})["ok"]                       # the cell in front of you
    sim.world.set(x - 1, y, level=-8)                                                      # a pit beside you, a cow at the bottom
    cow = put(sim, "cow", x - 1, y)
    assert run(sim, a, "attack", {"target": cow.id})["error"] == "out_of_range"
    assert run(sim, a, "milk", {"target": cow.id})["error"] == "out_of_range"
    sim.world.set(x - 1, y, level=-4)                                                      # half as deep: 2.2 off
    assert run(sim, a, "attack", {"target": cow.id})["ok"]


def test_items_on_a_ledge_do_not_fly_to_you(world):
    """They come from a tile and a half round you: two layers up next to you is 1.4 off, three is 1.8."""
    sim, a = world
    sim.world.set(a.x + 1, a.y, level=3)
    sim.world.set(a.x - 1, a.y, level=2)
    sim.add_items(a.x + 1, a.y, {"wood": 1})
    sim.add_items(a.x - 1, a.y, {"stone": 1})
    for _ in range(MAGNET_DELAY + sec(2)):
        sim.step()
    assert a.count("stone") == 1 and a.count("wood") == 0 and (a.x + 1, a.y) in sim.items


def test_a_bite_reaches_no_higher_than_your_hand(world):
    """What you can't hit for its height can't hit you: a pincer at the foot of the ledge you stand on."""
    sim, a = world
    for dy in (-1, 0, 1):
        sim.world.set(a.x + 1, a.y + dy, level=-6)                                         # a drop beside you, six layers
    crab = put(sim, "pincer", a.x + 1, a.y)
    hp = a.hp
    for _ in range(sec(4)):
        sim.step()
    assert a.hp == hp and crab.id in sim.creatures


def test_every_reach_is_the_one_tables(world):
    """tiles.py REACH (and a tile more, a walking player's lead): a hand to an animal, a blow, a station."""
    from nexel_worlds.tiles import LEAD, LONG, REACH
    sim, a = world
    cow = put(sim, "cow", a.x + REACH["animal"] + LEAD, a.y, cooldown=10 ** 6)      # (it stands still: a cow that wanders a tile nearer while it eats is in reach again)
    a.add("wheat", 2)
    assert run(sim, a, "feed", {"target": cow.id, "item": "wheat"})["ok"]                  # (it was 2, with no lead: it failed now and then on the walk)
    cow.x += 1
    assert run(sim, a, "feed", {"target": cow.id, "item": "wheat"})["error"] == "out_of_range"
    sim.creatures.clear()
    moss = put(sim, "mossback", a.x + REACH["melee"] + LEAD + CREATURES["mossback"]["wide"], a.y)   # a wide creature is nearer by its width
    assert sim.within(a, "melee", moss.x, a.y, who="mossback") and not sim.within(a, "melee", moss.x + 1, a.y, who="mossback")
    assert sim.within(a, "melee", moss.x + LONG["spear"], a.y, weapon="spear", who="mossback")
    sim.world.set(a.x + 2, a.y + 1, block="workbench")
    assert sim.near_block(a, "workbench")
    sim.world.set(a.x + 2, a.y + 1, block="none")
    sim.world.set(a.x + 2, a.y + 2, block="workbench")                                     # the corner of what was a square: out, as for all else
    assert not sim.near_block(a, "workbench")
    sim.world.set(a.x + 1, a.y, level=-30, block="workbench")                              # beside you, thirty layers down: height is distance
    assert not sim.near_block(a, "workbench")


def test_reach_rule_is_pure_and_the_world_uses_it():
    """Programs on the agent API check reach before acting with the world's own rule, not a copy of it."""
    from nexel_worlds.sim.bodies import in_reach, reach_of
    from nexel_worlds.tiles import LEAD, LONG, REACH
    assert reach_of("melee") == REACH["melee"] + LEAD
    assert reach_of("melee", "spear") == REACH["melee"] + LEAD + LONG["spear"]
    assert reach_of("melee", who="mossback") == REACH["melee"] + LEAD + 1
    assert in_reach(3, 0, 0, 2.5) and not in_reach(3, 1, 0, 2.5) and not in_reach(2, 0, 8, 2)


def test_an_untouchable_creature_refuses_the_blow_by_its_table_flag():
    from nexel_worlds.sim.entities import CREATURES
    assert [k for k, c in CREATURES.items() if c.get("untouchable")] == ["wisp"]


def test_what_you_see_of_a_body_says_its_height_as_reach_counts_it(world):
    """A body in view carries dz, its height less yours in layers (#619): with it, in_reach on what is observed is the
    game's own answer. A cow on a ledge 8 layers up beside you is 1 tile off on the map but out of reach."""
    from nexel_worlds.sim.bodies import in_reach, reach_of
    sim, a = world
    sim.world.set(a.x + 1, a.y, level=8)
    cow = put(sim, "cow", a.x + 1, a.y)
    seen = next(e for e in sim.observe(a)["entities"] if e["id"] == cow.id)
    assert seen["dz"] == sim.height(cow) - sim.height(a) == 8, seen
    assert not in_reach(seen["dx"], seen["dy"], seen["dz"], reach_of("melee"))
    assert run(sim, a, "attack", {"target": cow.id})["error"] == "out_of_range"
    sim.world.set(a.x + 1, a.y, level=sim.world.level(a.x, a.y))
    seen = next(e for e in sim.observe(a)["entities"] if e["id"] == cow.id)
    assert seen["dz"] == 0 and in_reach(seen["dx"], seen["dy"], seen["dz"], reach_of("melee"))
    assert run(sim, a, "attack", {"target": cow.id})["ok"]


def test_you_see_whether_a_block_is_over_your_head(world):
    """over_head: the cell over your head solid, as the jump's own refusal reads it ('no room over your head'): an
    agent sees when a step up needs dig dir=up first, and when there is nothing up there to dig."""
    sim, a = world
    assert sim.observe(a)["self"]["over_head"] is False
    sim.world.set(a.x + 1, a.y, level=sim.height(a) + 1)              # (a step up, E)
    sim.world.set_cell(a.x, a.y, sim.height(a) + 2, True)             # (a block over your head)
    assert sim.observe(a)["self"]["over_head"] is True
    assert "no room over your head" in run(sim, a, "jump", {"dir": "E"}).get("detail", "")


def test_you_see_where_a_step_or_a_jump_takes_you_up(world):
    """step_up / jump_up: the game's own landing (bodies.lands), for what the heights cannot say: a notch cut at head
    height into a cliff (the heights show its top), a ladder walked up (sofianedjerbi/nexel-agent#217's review)."""
    sim, a = world
    x, y, h = a.x, a.y, sim.height(a)
    o = sim.observe(a)["self"]
    assert o["step_up"] == [] and o["jump_up"] == []
    sim.world.set(x + 1, y, level=h + 1)                                 # (a step E)
    sim.world.set(x - 1, y, level=h + 3)                                 # (a cliff W...)
    sim.world.set_cell(x - 1, y, h + 2, False)                           # (...with a notch cut at head height)
    sim.world.set(x, y - 1, level=h + 3)                                 # (a cliff N, no notch)
    o = sim.observe(a)["self"]
    assert sorted(o["jump_up"]) == ["E", "W"] and o["step_up"] == [], o
    assert run(sim, a, "jump", {"dir": "W"})["ok"] and sim.height(a) == h + 1     # (what it says is what the jump does)


def test_a_ladder_shows_as_a_step_up(world):
    sim, a = world
    x, y = a.x, a.y
    for i in (-1, 0, 1):
        sim.world.set(x + i, y - 2, level=6)
    a.add("ladder", 1)
    assert run(sim, a, "place", {"dir": "N", "item": "ladder"})["ok"]
    assert run(sim, a, "step", {"dir": "N"})["ok"]
    assert sim.observe(a)["self"]["step_up"] == ["N"]
    assert run(sim, a, "step", {"dir": "N"})["ok"] and sim.height(a) == 6
