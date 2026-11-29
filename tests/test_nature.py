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
    for _ in range(sec(75) + sec(3)):            # watered: half of 150 s
        sim.step()
    assert sim.world.block(a.x, a.y - 1) == "crop" and sim.world.ground(a.x, a.y - 1) == "tilled"
    for _ in range(sec(150) + sec(3)):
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
    seed, water it, 230 s later it is ripe; picked with empty hands it gives seeds back and the soil stays tilled."""
    sim, a = world
    from nexel_worlds.devtools import dev_op
    a.add("hoe", 1); a.add("seed", 1); a.add("watering_can", 1)
    assert run(sim, a, "dig", {"dir": "E", "with": "hoe"})["ok"] and sim.world.ground(a.x + 1, a.y) == "tilled"
    assert run(sim, a, "place", {"dir": "E", "item": "seed"})["ok"] and sim.world.block(a.x + 1, a.y) == "sprout"
    assert run(sim, a, "water", {"dir": "E", "with": "watering_can"})["ok"] and sim.world.ground(a.x + 1, a.y) == "wet_tilled"
    dev_op(sim, a, "dev_skip", {"seconds": 230})
    assert sim.world.block(a.x + 1, a.y) == "ripe_crop"
    assert run(sim, a, "dig", {"dir": "E"})["ok"]                    # empty hands: harvest
    assert sim.world.ground(a.x + 1, a.y) == "tilled" and sim.world.block(a.x + 1, a.y) == "none" and a.count("seed") >= 2
