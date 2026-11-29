"""Farming, fire, growth and regrowth."""

from helpers import run


def test_fire_spreads_and_burns_out(world):
    sim, a = world
    for dx in range(1, 4):
        sim.world.set(a.x + dx, a.y, block="fence")
    a.add("torch", 1)
    assert run(sim, a, "ignite", {"dir": "E", "with": "torch"})["ok"]
    assert (a.x + 1, a.y) in sim.fires and sim.world.block(a.x + 1, a.y) == "fence"   # burning, still standing
    for _ in range(600):
        sim.step()
    assert not sim.fires
    assert sim.world.ground(a.x + 1, a.y) == "ash" and sim.world.block(a.x + 1, a.y) == "none"


def test_fruit_tree_regrows_fruit(world):
    sim, a = world
    from nexel_worlds.sim import sec
    sim.world.set(a.x + 1, a.y, block="fruit_tree")
    r = run(sim, a, "dig", {"dir": "E"})
    assert r["changed"]["inventory"] == {"fruit": 3} and sim.world.block(a.x + 1, a.y) == "bare_fruit_tree"
    for _ in range(sec(240) + sec(4)):
        sim.step()
    assert sim.world.block(a.x + 1, a.y) == "fruit_tree"

def test_a_felled_tree_grows_back_under_the_sky_never_under_a_floor(world):
    """A tree felled clearing a site grew back inside the house built on it, under its upper floor (nexel-agent's live
    trial 11): dug out, it took the floor with it. It grows back where the sky is over it, never under a floor or a roof."""
    sim, a = world
    from nexel_worlds.sim import sec
    for dx in (1, -1):
        sim.world.set(a.x + dx, a.y, block="tree")
    a.add("wood_axe", 1)
    for d in ("E", "W"):
        assert run(sim, a, "dig", {"dir": d, "with": "wood_axe"})["ok"]
    assert sim.world.block(a.x + 1, a.y) == sim.world.block(a.x - 1, a.y) == "stump"
    sim.set_block(a.x + 1, a.y, sim.world.level(a.x + 1, a.y) + 3, "plank")      # (a floor laid over it since)
    assert sim.world.roof(a.x + 1, a.y) > 0
    for _ in range(sec(1200) + sec(4)):
        sim.step()
    assert sim.world.block(a.x - 1, a.y) == "tree"
    assert sim.world.block(a.x + 1, a.y) == "stump", sim.world.block(a.x + 1, a.y)


def test_picked_bush_stays_and_grows_berries_back(world):
    sim, a = world
    from nexel_worlds.sim import sec
    sim.world.set(a.x + 1, a.y, block="berry_bush")
    r = run(sim, a, "dig", {"dir": "E"})
    assert r["changed"]["inventory"] == {"berries": 2, "seed": 1} and sim.world.block(a.x + 1, a.y) == "bare_bush"
    for _ in range(sec(184)):
        sim.step()
    assert sim.world.block(a.x + 1, a.y) == "berry_bush"
    run(sim, a, "dig", {"dir": "E"})
    assert run(sim, a, "dig", {"dir": "E"})["changed"]["inventory"] == {"fiber": 2}   # cutting the bare bush
    assert sim.world.block(a.x + 1, a.y) == "none"

def test_crop_species_watering_and_harvest(world):
    sim, a = world
    from nexel_worlds.sim import sec
    from nexel_worlds.tiles import crop_species
    a.add("pumpkin_seed", 1)
    a.add("watering_can", 1)
    a.add("hoe", 1)
    run(sim, a, "dig", {"dir": "N", "with": "hoe"})
    run(sim, a, "place", {"dir": "N", "item": "pumpkin_seed"})
    assert sim.world.block(a.x, a.y - 1) == "sprout" and sim.world.crop(a.x, a.y - 1) == "pumpkin"     # (what is planted is what grows: #507)
    assert run(sim, a, "water", {"dir": "N", "with": "watering_can"})["ok"] and sim.world.ground(a.x, a.y - 1) == "wet_tilled"
    from nexel_worlds.sim.constants import CROP_STAGE
    for _ in range(CROP_STAGE // 2 + sec(3)):    # watered: half of a stage (a day's light)
        sim.step()
    assert sim.world.block(a.x, a.y - 1) == "crop" and sim.world.ground(a.x, a.y - 1) == "tilled"
    sim.set_tile(a.x + 1, a.y, block="campfire")       # (night comes before it is ripe: by a fire it goes on growing)
    for _ in range(CROP_STAGE + sec(3)):
        sim.step()
    assert sim.world.block(a.x, a.y - 1) == "ripe_crop" and sim.world.crop(a.x, a.y - 1) == "pumpkin", sim.world.meta.get((a.x, a.y - 1))
    r = run(sim, a, "dig", {"dir": "N"})
    assert r["changed"]["inventory"] == {"pumpkin": 3, "pumpkin_seed": 2}, str(r["changed"]["inventory"])
    sim.set_tile(a.x, a.y - 1, block="ripe_crop")              # a crop from before seeds had a kind: its tile's, as it was
    kind = crop_species(a.x, a.y - 1)
    assert run(sim, a, "dig", {"dir": "N"})["changed"]["inventory"][kind] == 3


def test_tilling_grass_turns_up_a_seed_one_time_in_four(world):
    """A field can be started anywhere: the hoe in grass finds a seed at times (tiles.py TILL_SEED), never in dirt."""
    sim, a = world
    from nexel_worlds import tiles as T
    a.add("hoe", 1)
    for roll, got in ((T.TILL_SEED - .01, 1), (T.TILL_SEED, 0)):
        sim.set_tile(a.x, a.y - 1, ground="grass", block="none")
        sim.rng.random = lambda roll=roll: roll
        before = sum(a.count(s) for s in T.SEEDS)
        assert run(sim, a, "dig", {"dir": "N", "with": "hoe"})["ok"] and sim.world.ground(a.x, a.y - 1) == "tilled"
        assert sum(a.count(s) for s in T.SEEDS) - before == got, f"roll {roll}: {a.inventory}"
    sim.set_tile(a.x, a.y - 1, ground="dirt", block="none")
    sim.rng.random = lambda: 0
    assert run(sim, a, "dig", {"dir": "N", "with": "hoe"})["ok"] and sum(a.count(s) for s in T.SEEDS) == 1, str(a.inventory)

def test_ash_grows_back_into_grass(world):
    sim, a = world
    from nexel_worlds.sim import sec
    sim.world.set(a.x + 1, a.y, ground="grass")
    assert sim.ignite(a.x + 1, a.y)
    for _ in range(sec(16)):
        sim.step()
    assert sim.world.ground(a.x + 1, a.y) == "ash"
    for _ in range(sec(244)):
        sim.step()
    assert sim.world.ground(a.x + 1, a.y) == "grass"


def test_a_harvest_gives_the_seed_back_and_leaves_the_soil_tilled(world):
    """The world's half of tests/e2e/test_e2e_building.py::test_farming_hoe_seed_water_harvest: till, sow your one
    seed, water it at each stage, half a day's light later each time it has grown; picked with empty hands it gives seeds back and the soil stays tilled."""
    sim, a = world
    from nexel_worlds.devtools import dev_op
    a.add("hoe", 1); a.add("seed", 1); a.add("watering_can", 1)
    assert run(sim, a, "dig", {"dir": "E", "with": "hoe"})["ok"] and sim.world.ground(a.x + 1, a.y) == "tilled"
    assert run(sim, a, "place", {"dir": "E", "item": "seed"})["ok"] and sim.world.block(a.x + 1, a.y) == "sprout"
    sim.set_tile(a.x, a.y + 2, block="campfire")                     # (a fire by it: it grows on whatever the hour)
    for grown in ("crop", "ripe_crop"):                              # (455 s: half a stage, CROP_STAGE, and the timers' 2 s)
        assert run(sim, a, "water", {"dir": "E", "with": "watering_can"})["ok"] and sim.world.ground(a.x + 1, a.y) == "wet_tilled"
        dev_op(sim, a, "dev_skip", {"seconds": 455})
        assert sim.world.block(a.x + 1, a.y) == grown, f"{grown}: {sim.world.block(a.x + 1, a.y)} at tick {sim.tick}, timer {sim.timers.get((a.x + 1, a.y))}"
    assert sim.world.block(a.x + 1, a.y) == "ripe_crop"
    assert run(sim, a, "dig", {"dir": "E"})["ok"]                    # empty hands: harvest
    assert sim.world.ground(a.x + 1, a.y) == "tilled" and sim.world.block(a.x + 1, a.y) == "none" and a.count("seed") >= 2


def test_a_crop_takes_two_days_dry_and_waits_out_an_unlit_night(world):
    """#507: "2 days dry, 1 day wet". A stage is a day's light (CROP_STAGE). Sown at dawn with no fire near: a crop at
    the first dusk, and nothing more through the night; ripe at the second dusk. By a fire the night counts too."""
    sim, a = world
    from nexel_worlds.sim.constants import CROP_STAGE, DAY_TICKS
    from nexel_worlds.sim import sec
    assert sim.tick < sec(5) and not sim.is_night()                  # (dawn)
    a.add("hoe", 1); a.add("seed", 2)
    dark, lit = (a.x + 1, a.y), (a.x + 30, a.y)                      # (the lit one: far from the other, a fire beside it)
    for x, y in (dark, lit):
        sim.set_tile(x, y, ground="tilled", block="sprout")
        sim.timers[(x, y)] = [sim.tick + CROP_STAGE, "ripen"]
    sim.set_tile(lit[0] + 1, lit[1], block="campfire")
    assert not sim.lit(*dark) and sim.lit(*lit)
    said = lambda: f"tick {sim.tick}: dark {sim.world.block(*dark)} {sim.timers.get(dark)}, lit {sim.world.block(*lit)} {sim.timers.get(lit)}"
    while sim.tick < CROP_STAGE - sec(4):
        sim.step()
    assert sim.world.block(*dark) == "sprout" == sim.world.block(*lit), said()     # (not before a day's light is over)
    while sim.tick < CROP_STAGE + sec(4):
        sim.step()
    assert sim.world.block(*dark) == "crop" == sim.world.block(*lit), said()
    while sim.tick < DAY_TICKS:                                      # the night
        sim.step()
    left = sim.timers[dark][0] - sim.tick
    assert CROP_STAGE - sec(8) <= left <= CROP_STAGE, said()         # (in the dark: the whole stage still to come)
    assert sim.timers[lit][0] - sim.tick <= CROP_STAGE - (DAY_TICKS - CROP_STAGE) + sec(8), said()   # (by the fire: the night counted)
    while sim.tick < DAY_TICKS + CROP_STAGE + sec(4):
        sim.step()
    assert sim.world.block(*dark) == "ripe_crop" == sim.world.block(*lit), said()  # (the second dusk: two days dry)


def test_a_landed_jump_withers_a_crop_and_a_walk_through_it_does_not(world):
    """#507: "trampling: people and animals, but only when they jump onto a crop (landing on it), not when walking
    through". A walk over a sprout on the level leaves it; a step up onto one, or a drop down onto one, flattens it:
    gone, its timer with it, the soil left tilled. An animal's step is the same."""
    sim, a = world
    from nexel_worlds.sim.entities import CREATURES, Creature
    sow = lambda x, y: (sim.set_tile(x, y, ground="tilled", block="sprout"), sim.timers.__setitem__((x, y), [sim.tick + 99999, "ripen"]))
    sow(a.x + 1, a.y)
    sim.move(a, a.x + 1, a.y)                                        # walked through, on the level
    assert sim.world.block(a.x, a.y) == "sprout" and (a.x, a.y) in sim.timers
    h = sim.height(a)
    sim.world.set_cell(a.x + 1, a.y, h + 1, True)                        # a step up, a sprout on it
    sow(a.x + 1, a.y)
    a.spring[(a.x + 1, a.y)] = sim.tick                              # (jumped for: Movement._tool_jump)
    sim.move(a, a.x + 1, a.y)
    assert sim.height(a) == h + 1 and sim.world.block(a.x, a.y) == "none", f"z {sim.height(a)} (was {h}), {sim.world.block(a.x, a.y)}"
    assert sim.world.ground(a.x, a.y) == "tilled" and (a.x, a.y) not in sim.timers
    assert any(e["type"] == "trample" and e["name"] == a.name for e in a.events), str([e["type"] for e in a.events][-6:])
    c = Creature(sim.next_creature, "cow", a.x + 1, a.y, CREATURES["cow"]["hp"])   # an animal, off the step down onto a ripe crop
    sim.creatures[c.id] = c
    c.x, c.y, c.z = a.x, a.y, h + 1
    a.x += 5
    sow(c.x + 1, c.y); sim.set_tile(c.x + 1, c.y, block="ripe_crop")
    assert sim._creature_move(c, c.x + 1, c.y) and sim.height(c) == h and sim.world.block(c.x, c.y) == "none", f"cow z {sim.height(c)}, {sim.world.block(c.x, c.y)}"
