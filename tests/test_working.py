"""A furnace smelts and a campfire cooks over time (#506: sim/working.py, works.py)."""

from helpers import make, run

from nexel_worlds.sim import sec
from nexel_worlds.sim.constants import FOOD_MAX, TICK_HZ
from nexel_worlds.works import FUEL, WORKS

IRON = sec(WORKS["furnace"]["iron_ore"].s)


def furnace(sim, a, **put):
    sim.set_tile(a.x + 1, a.y, block="furnace")
    for item, n in put.items():
        a.add(item, n)
        assert run(sim, a, "store", {"dir": "E", "item": item, "n": n})["ok"], item
    return a.x + 1, a.y


def steps(sim, n):
    for _ in range(n):
        sim.step()


def look(sim, a):
    return run(sim, a, "take", {"dir": "E", "list": True})["works"]


def test_a_furnace_is_made_of_stone_at_a_workbench_and_set_down(world):
    sim, a = world
    sim.set_tile(a.x, a.y + 1, block="workbench")
    a.add("stone", 8)
    assert run(sim, a, "craft", {"recipe": "furnace"})["ok"] and a.count("furnace") == 1 and a.count("stone") == 0
    assert run(sim, a, "place", {"dir": "E", "item": "furnace"})["ok"] and sim.world.block(a.x + 1, a.y) == "furnace"


def test_ore_and_coal_in_an_ingot_out_one_every_few_seconds(world):
    sim, a = world
    x, y = furnace(sim, a, iron_ore=3, coal=1)
    w = look(sim, a)
    assert w["in"] == {"iron_ore": 3} and w["fuel"] == {} and (w["burn"], w["of"]) == (FUEL["coal"], FUEL["coal"]), w
    assert sim.world.block(x, y) == "furnace_lit" and w["takes"] * TICK_HZ == IRON and 0 < w["left"] * TICK_HZ <= IRON, w
    made = []
    for _ in range(3):
        steps(sim, IRON)
        made.append(look(sim, a)["out"].get("iron_ingot", 0))
    assert made == [1, 2, 3], made                          # one each IRON ticks, no sooner
    w = look(sim, a)
    assert w["in"] == {} and w["burn"] == FUEL["coal"] - 3 and w["left"] is None and sim.world.block(x, y) == "furnace", w
    assert run(sim, a, "take", {"dir": "E"})["took"] == {"iron_ingot": 3} and a.count("iron_ingot") == 3


def test_it_works_while_you_are_away(world):
    sim, a = world
    furnace(sim, a, copper_ore=2, coal=1)
    assert run(sim, a, "move_to", {"x": a.x - 12, "y": a.y})["ok"]
    steps(sim, sec(WORKS["furnace"]["copper_ore"].s) * 2)
    assert sim.world.meta[(a.x + 13, a.y)]["out"] == {"copper_ingot": 2}


def test_fuel_lasts_a_number_of_smelts_by_kind(world):
    sim, a = world
    x, y = furnace(sim, a, iron_ore=3, wood=2)              # wood: one smelt a log
    steps(sim, IRON * 5)
    w = look(sim, a)
    assert w["out"] == {"iron_ingot": 2} and w["in"] == {"iron_ore": 1} and w["burn"] == 0 and sim.world.block(x, y) == "furnace", w
    a.add("coal", 1)
    assert run(sim, a, "store", {"dir": "E", "item": "coal"})["ok"] and sim.world.block(x, y) == "furnace_lit"
    steps(sim, IRON)
    assert look(sim, a)["out"] == {"iron_ingot": 3} and look(sim, a)["burn"] == FUEL["coal"] - 1


def test_no_fuel_no_work_and_fuel_alone_is_not_lit(world):
    sim, a = world
    x, y = furnace(sim, a, iron_ore=1)
    steps(sim, IRON * 2)
    assert look(sim, a)["out"] == {} and sim.world.block(x, y) == "furnace"
    assert run(sim, a, "take", {"dir": "E", "item": "iron_ore"})["ok"] and a.count("iron_ore") == 1
    a.add("coal", 2)
    assert run(sim, a, "store", {"dir": "E", "item": "coal", "n": 2})["ok"]
    steps(sim, IRON)
    assert look(sim, a)["fuel"] == {"coal": 2} and look(sim, a)["burn"] == 0   # nothing to smelt: no coal is burnt


def test_a_place_holds_one_kind_and_only_what_it_takes(world):
    sim, a = world
    furnace(sim, a, iron_ore=1)
    a.add("copper_ore", 1); a.add("meat", 1)
    r = run(sim, a, "store", {"dir": "E", "item": "copper_ore"})
    assert r["error"] == "place_taken" and r["data"]["item"] == "iron_ore" and a.count("copper_ore") == 1
    r = run(sim, a, "store", {"dir": "E", "item": "meat"})     # (food is the campfire's)
    assert r["error"] == "bad_item" and r["data"]["kind"] == "furnace" and a.count("meat") == 1


def test_a_work_waits_while_another_kind_lies_in_the_out_place(world):
    sim, a = world
    furnace(sim, a, iron_ore=1, coal=1)
    steps(sim, IRON)
    a.add("copper_ore", 1)
    assert run(sim, a, "store", {"dir": "E", "item": "copper_ore"})["ok"]
    steps(sim, IRON * 2)
    assert look(sim, a)["out"] == {"iron_ingot": 1} and look(sim, a)["left"] is None
    r = run(sim, a, "take", {"dir": "E"})                     # room made: the copper starts
    assert r["ok"] and r["works"]["left"] == r["works"]["takes"] == WORKS["furnace"]["copper_ore"].s, r


def test_the_ore_taken_from_under_a_work_stops_it_and_the_lit_piece_stays_lit(world):
    sim, a = world
    x, y = furnace(sim, a, iron_ore=1, coal=1)
    steps(sim, 3)
    assert run(sim, a, "take", {"dir": "E", "item": "iron_ore"})["ok"]
    w = look(sim, a)
    assert w["left"] is None and w["burn"] == FUEL["coal"] and sim.world.block(x, y) == "furnace", w
    steps(sim, IRON * 2)
    assert look(sim, a)["out"] == {}


def test_a_campfire_cooks_and_does_not_smelt(world):
    sim, a = world
    sim.set_tile(a.x + 1, a.y, block="campfire")
    a.add("wheat", 3); a.add("wood", 1); a.add("iron_ore", 1)
    assert run(sim, a, "store", {"dir": "E", "item": "iron_ore"})["error"] == "bad_item"
    assert run(sim, a, "store", {"dir": "E", "item": "wheat", "n": 3})["ok"] and run(sim, a, "store", {"dir": "E", "item": "wood"})["ok"]
    assert look(sim, a)["kind"] == "campfire"
    steps(sim, sec(WORKS["campfire"]["wheat"].s))
    assert look(sim, a)["out"] == {"bread": 1} and sim.world.block(a.x + 1, a.y) == "campfire"


def test_broken_it_gives_all_it_held(world):
    sim, a = world
    furnace(sim, a, iron_ore=2, coal=2)
    steps(sim, IRON)
    a.add("pickaxe", 1)
    assert run(sim, a, "dig", {"dir": "E", "with": "pickaxe"})["ok"]
    assert (a.count("furnace"), a.count("iron_ingot"), a.count("iron_ore"), a.count("coal")) == (1, 1, 1, 1)
    assert (a.x + 1, a.y) not in sim.world.meta and not sim.at_work


def test_a_work_goes_on_after_the_world_is_saved_and_opened_again(tmp_path):
    sim = make(tmp_path)
    a = sim.login("Ash", "tok")
    x, y = furnace(sim, a, iron_ore=2, coal=1)
    steps(sim, IRON)
    sim.flush()
    again = make(tmp_path)
    assert again.world.block(x, y) == "furnace_lit" and (x, y) in again.at_work
    steps(again, IRON)
    assert again.world.meta[(x, y)]["out"] == {"iron_ingot": 2} and again.world.block(x, y) == "furnace"


def test_those_near_are_told_when_one_is_made(world):
    sim, a = world
    x, y = furnace(sim, a, iron_ore=1, coal=1)
    a.events.clear()
    steps(sim, IRON)
    said = [e for e in a.events if e["type"] == "works"]
    assert len(said) == 1 and said[0]["works"]["out"] == {"iron_ingot": 1}, said


def test_a_campfire_cooks_the_dishes_of_one_crop(world):
    """#507: two carrots a soup, two cauliflowers a soup, an eggplant roasted; each over time, as bread is."""
    sim, a = world
    sim.set_tile(a.x + 1, a.y, block="campfire")
    a.add("wood", 3)
    assert run(sim, a, "store", {"dir": "E", "item": "wood", "n": 3})["ok"]
    for crop, dish in (("carrot", "carrot_soup"), ("cauliflower", "cauliflower_soup"), ("eggplant", "roast_eggplant")):
        w = WORKS["campfire"][crop]
        assert w.out == dish
        a.add(crop, w.n)
        assert run(sim, a, "store", {"dir": "E", "item": crop, "n": w.n})["ok"], crop
        steps(sim, sec(w.s))
        assert look(sim, a)["out"] == {dish: 1}, (crop, look(sim, a))
        assert run(sim, a, "take", {"dir": "E", "item": dish})["ok"] and a.count(dish) == 1


def test_the_dishes_of_several_things_are_made_at_a_campfire_and_feed_more_than_their_parts(world):
    """#507: a salad by hand, the pies, the stew, the skewers within reach of a fire, a burger by hand of what is cooked already (#588); a dish gives back
    more than the same things eaten as they are."""
    from nexel_worlds import tiles as T
    sim, a = world
    made = {"salad": None, "pumpkin_pie": "campfire", "stew": "campfire", "skewers": "campfire", "meat_pie": "campfire", "burger": None}
    for name in made:
        for item, n in T.RECIPES[name].inputs.items():
            a.add(item, n)
    assert run(sim, a, "craft", {"recipe": "stew"})["error"] == "need_station"
    assert run(sim, a, "craft", {"recipe": "salad"})["ok"] and a.count("salad") == 1
    assert run(sim, a, "craft", {"recipe": "burger"})["ok"] and a.count("burger") == 1
    sim.set_tile(a.x + 1, a.y, block="campfire")
    for name, station in made.items():
        r = T.RECIPES[name]
        assert r.station == station, name
        if station:
            assert run(sim, a, "craft", {"recipe": name})["ok"] and a.count(name) == 1, name
    parts = {**{d: T.RECIPES[d].inputs for d in made}, **{w.out: {k: w.n} for k, w in WORKS["campfire"].items() if w.out in T.DISHES}}
    assert set(parts) == set(T.DISHES)
    for dish, inputs in parts.items():
        # (more points than its parts, up to the bar whole: a burger's parts are 21 points eaten apart, more than the bar holds, #588;
        #  and with what goes in reserve counted, tiles.py RICH, more than its parts always)
        assert T.FOOD[dish] >= min(FOOD_MAX, 1 + sum(T.FOOD[k] * n for k, n in inputs.items())), dish
        fed = lambda k: T.FOOD[k] * (1 + 2 * T.RICH.get(k, T.PLAIN))
        assert fed(dish) > sum(fed(k) * n for k, n in inputs.items()), (dish, fed(dish))
    assert max(T.DISHES.values()) == FOOD_MAX and not {"stew", "skewers", "meat_pie", "burger", "pumpkin_pie"} & set(T.FEED)
