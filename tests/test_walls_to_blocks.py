"""Walls are gone from the game (#457: everything is built with blocks). A world saved with walls is opened once
with them made blocks: the file copied aside first, each wall the two blocks it was as high as (a wooden one planks,
a stone one stone), the walls in packs, piles and chests two blocks each, and what was done printed and kept."""

import copy
import sqlite3
from pprint import pformat

from helpers import clear
from test_land_blocks import flat

from nexel_worlds.sim import Simulation
from nexel_worlds.sim.storeys import STOREY

RING = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3) if max(abs(dx), abs(dy)) == 2 and (dx, dy) != (2, 0)]


def before(tmp_path, build):
    """A save from before: built by `build(sim, a)` with the walls of then, and no word that they were made blocks.
    -> its path, and where its player stands."""
    path = tmp_path / "w.sqlite"
    sim = Simulation(path, seed=7)
    a = sim.login("Ash", "tok")
    clear(sim, a)
    flat(sim, a, 0)
    build(sim, a)
    x, y = a.x, a.y
    sim.close()
    db = sqlite3.connect(path)
    db.execute("DELETE FROM meta WHERE key='walls'")
    db.commit()
    db.close()
    return path, x, y


def state(sim):
    """Everything the step writes, as a string (a red prints it whole)."""
    a = next(iter(sim.agents.values()))
    return pformat({"built": copy.deepcopy(sim.floors.at), "put": copy.deepcopy(sim.placed.at), "pack": dict(a.inventory),
                "piles": copy.deepcopy(sim.items), "chests": {p: m["items"] for p, m in sim.world.meta.items() if "items" in m},
                "report": sim.store.get_meta("walls")}, width=10 ** 6)       # (pformat: each table in the order of its keys)


def test_a_stone_house_with_its_roof_is_stone_blocks_two_high_under_the_same_roof(tmp_path, capsys):
    def build(sim, a):
        for dx, dy in RING:
            sim.world.set(a.x + dx, a.y + dy, block="stone_wall")
        sim.world.set(a.x + 2, a.y, block="door")
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                sim.world.set_cell(a.x + dx, a.y + dy, STOREY, True)
                sim.floors.set(a.x + dx, a.y + dy, STOREY, "roof")
        assert sim.sheltered(a.x, a.y)
    path, x, y = before(tmp_path, build)
    aside = tmp_path / "w.before-blocks.sqlite"
    assert not aside.exists()
    capsys.readouterr()
    sim = Simulation(path, seed=7)
    said = capsys.readouterr().out
    assert aside.exists() and sim.store.get_meta("walls") == {"ground": 15, "floors": 0, "cells_skipped": 0, "items": 0}, state(sim)
    assert "15 walls on the ground" in said and str(aside) in said, said
    for dx, dy in RING:
        t = (x + dx, y + dy)
        assert sim.world.block(*t) == "none" and [sim.placed.kind(*t, z) for z in (1, 2)] == ["stone_block"] * 2, f"{t}: {state(sim)}"
        assert all(sim.world.solid(*t, z) for z in (1, 2)) and sim.floors.get(*t, 1) is None, f"{t}: {state(sim)}"
        assert sim.floors.get(*t, STOREY) == ["roof", "none"], f"{t}: {state(sim)}"
    assert sim.world.block(x + 2, y) == "door" and sim.floors.get(x + 2, y, STOREY) == ["roof", "none"]
    assert sim.sheltered(x, y) and not sim.sheltered(x + 4, y)
    old = sqlite3.connect(aside)                              # (the copy is the save as it was: its walls standing)
    assert old.execute("SELECT count(*) FROM placed").fetchone()[0] == 0 and old.execute("SELECT 1 FROM meta WHERE key='walls'").fetchone() is None
    old.close()
    sim.close()


def test_a_wooden_wall_is_planks_two_high_on_the_ground_and_upstairs_and_its_torch_still_hangs(tmp_path):
    def build(sim, a):
        sim.world.set(a.x, a.y - 1, block="wood_wall")
        sim.world.set(a.x, a.y, block="torch_n")             # hung on that wall
        sim.world.set(a.x + 2, a.y, block="wood_wall")       # a wall, the floor on it, a wall on that floor
        sim.world.set_cell(a.x + 2, a.y, STOREY, True)
        sim.floors.set(a.x + 2, a.y, STOREY, "plank", "wood_wall")
    path, x, y = before(tmp_path, build)
    sim = Simulation(path, seed=7)
    assert sim.store.get_meta("walls") == {"ground": 2, "floors": 1, "cells_skipped": 0, "items": 0}, state(sim)
    for t, zs in (((x, y - 1), (1, 2)), ((x + 2, y), (1, 2, STOREY, STOREY + 1, STOREY + 2))):
        assert sim.world.block(*t) == "none" and all(sim.floors.get(*t, z) == ["plank", "none"] and sim.world.solid(*t, z) for z in zs), f"{t}: {state(sim)}"
    assert sim.world.block(x, y) == "torch_n" and sim.put_at(x, y - 1, sim.world.level(x, y) + 1), state(sim)
    sim.close()


def test_a_cell_that_is_taken_already_is_left_and_counted(tmp_path):
    def build(sim, a):
        sim.world.set(a.x + 1, a.y, block="stone_wall")
        sim.world.set_cell(a.x + 1, a.y, 2, True)            # land in the air over it
    path, x, y = before(tmp_path, build)
    sim = Simulation(path, seed=7)
    assert sim.store.get_meta("walls") == {"ground": 1, "floors": 0, "cells_skipped": 1, "items": 0}, state(sim)
    assert sim.world.block(x + 1, y) == "none" and [sim.placed.kind(x + 1, y, z) for z in (1, 2)] == ["stone_block", None], state(sim)
    sim.close()


def test_the_walls_in_a_pack_a_pile_and_a_chest_are_two_blocks_each(tmp_path, capsys):
    def build(sim, a):
        a.add("wood_wall", 3)
        a.add("plank", 1)
        a.add("stone_wall", 1)
        sim.world.set(a.x + 1, a.y, block="chest")
        sim.world.set_meta(a.x + 1, a.y, {"items": {"stone_wall": 2, "wood": 5}})
        sim.items[(a.x - 1, a.y)] = {"wood_wall": 1}
        sim.dirty_items.add((a.x - 1, a.y))
    path, x, y = before(tmp_path, build)
    capsys.readouterr()
    sim = Simulation(path, seed=7)
    a = next(iter(sim.agents.values()))
    assert sim.store.get_meta("walls") == {"ground": 0, "floors": 0, "cells_skipped": 0, "items": 7}, state(sim)
    assert "7 walls in packs, piles and chests are 14 blocks" in capsys.readouterr().out
    assert (a.count("plank"), a.count("stone_block"), a.count("wood_wall"), a.count("stone_wall")) == (7, 2, 0, 0), state(sim)
    assert sim.world.meta[(x + 1, y)]["items"] == {"stone_block": 4, "wood": 5} and sim.items[(x - 1, y)] == {"plank": 2}, state(sim)
    sim.close()
    sim = Simulation(path, seed=7)                            # (and written: read back the same)
    a = next(iter(sim.agents.values()))
    assert a.count("plank") == 7 and sim.world.meta[(x + 1, y)]["items"] == {"stone_block": 4, "wood": 5} and sim.items[(x - 1, y)] == {"plank": 2}, state(sim)
    sim.close()


def test_it_is_done_once_opened_again_nothing_moves_and_nothing_is_copied(tmp_path, capsys):
    def build(sim, a):
        sim.world.set(a.x, a.y - 1, block="wood_wall")
        sim.world.set(a.x + 1, a.y - 1, block="stone_wall")
        a.add("wood_wall", 2)
    path, x, y = before(tmp_path, build)
    sim = Simulation(path, seed=7)
    was = state(sim)
    sim.close()
    aside = tmp_path / "w.before-blocks.sqlite"
    aside.unlink()
    capsys.readouterr()
    sim = Simulation(path, seed=7)
    assert state(sim) == was and not aside.exists() and capsys.readouterr().out == ""
    assert sim.world.block(x, y - 1) == "none" and sim.world.solid(x, y - 1, 2) and sim.world.solid(x + 1, y - 1, 2), state(sim)
    sim.close()


def test_a_new_world_has_nothing_to_copy_and_says_nothing(tmp_path, capsys):
    sim = Simulation(tmp_path / "new.sqlite", seed=7)
    assert sim.store.get_meta("walls") == {"ground": 0, "floors": 0, "cells_skipped": 0, "items": 0}
    assert not (tmp_path / "new.before-blocks.sqlite").exists() and "walls to blocks" not in capsys.readouterr().out
    sim.close()
