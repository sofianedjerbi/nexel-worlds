"""Saving the world: flushing agents, items, creatures and timers to SQLite; unloading idle chunks."""

import json
import sqlite3
from functools import cached_property

from ..cells import HIGH, LOW
from ..floors import KINDS
from ..gen import CHUNK
from ..ores import RENAMED
from ..tiles import B
from .gamerules import GameRules

WALLS = {"wood_wall": "plank", "stone_wall": "stone_block"}   # a wall of before, and the block it is two of now (#457)


class Persistence:
    """Simulation mixin: saving the world: flushing agents, items, creatures and timers to SQLite; unloading idle chunks."""

    def old_items(self):
        """What an old save holds that is not so any more: eggs that will never hatch (gone), and items named otherwise
        now (ores.py RENAMED: the generic ore and ingot are the iron ones, the sword the iron sword), in every pack, pile and
        chest."""
        for pos, pile in list(self.items.items()):
            if set(pile) == {"egg"} and self.timers.get(pos, [0, ""])[1] != "hatch":
                del self.items[pos]
                self.dirty_items.add(pos)
        def renamed(d: dict) -> bool:
            old = [k for k in d if k in RENAMED]
            for k in old:
                d[RENAMED[k]] = d.get(RENAMED[k], 0) + d.pop(k)
            return bool(old)
        for a in self.agents.values():
            renamed(a.inventory)                           # (every agent is written at each flush)
        for pos, pile in self.items.items():
            if renamed(pile):
                self.dirty_items.add(pos)
        for pos, m in self.world.meta.items():
            if isinstance(m.get("items"), dict) and renamed(m["items"]):
                self.world.dirty_meta.add(pos)
        self.walls_to_blocks()

    def wall_of_blocks(self, x, y, base, kind, tell=False):
        """A wall on the cell `base` of (x, y): two blocks of `kind` (plank, stone_block), what a wall of before is
        (WALLS). A cell taken already is left as it is. `tell`: the screens are told, as of a block somebody puts (a
        world being played: dev tools; a save being opened has nobody to tell). -> how many were."""
        taken = 0
        for z in (base + 1, base + 2):
            if z > HIGH or self.world.solid(x, y, z):
                taken += 1
            elif kind in KINDS and tell:
                self.set_block(x, y, z, kind)
            elif kind in KINDS:                  # (a built block: floors.py; else the land's: landblocks.py)
                self.world.set_cell(x, y, z, True)
                self.floors.set(x, y, z, kind)
            else:
                self.placed.put(x, y, z, kind)
                (self.set_cell if tell else self.world.set_cell)(x, y, z, True)
        return taken

    def walls_to_blocks(self):
        """Once, when a world that has walls is first opened without them (#457: everything is built with blocks):
        the world file is copied aside first (world.before-blocks.sqlite). Each wall that stands becomes the two
        blocks it was as high as, in the two cells over what it stood on: a wooden wall two blocks of planks, a stone
        wall two blocks of stone (the land's, as one put from the pack); on the ground and on a built floor alike. A
        cell that is taken already (over the top of the world, or something solid in it) is left as it is and counted.
        Each wall in a pack, a pile or a chest is two of those blocks. What was done is printed, and kept (meta
        `walls`)."""
        store = self.store
        if store.get_meta("walls") is not None:
            return
        saved = store.db.execute("SELECT cx, cy FROM chunks").fetchall()
        aside = store.path.with_name(store.path.stem + ".before-blocks.sqlite")
        if saved:
            store.commit()
            copy = sqlite3.connect(aside)
            store.db.backup(copy)
            copy.close()
        n = {"ground": 0, "floors": 0, "cells_skipped": 0, "items": 0}
        def stack(x, y, base, wall):
            n["cells_skipped"] += self.wall_of_blocks(x, y, base, WALLS[wall])
        ids = {B[w]: w for w in WALLS}
        for cx, cy in saved:
            here = (cx, cy) in self.world.chunks
            c = self.world.chunk(cx, cy)
            for i in [i for i, blk in enumerate(c.block) if blk in ids]:
                x, y, wall = cx * CHUNK + i % CHUNK, cy * CHUNK + i // CHUNK, ids[c.block[i]]
                base = self.world.level(x, y)
                self.world.set(x, y, block="none")
                self.fires.pop((x, y), None)
                stack(x, y, base, wall)
                n["ground"] += 1
            if not here:                                   # (read for this only: saved and let go, a big world is not held whole)
                if c.dirty:
                    store.save_chunk(c)
                del self.world.chunks[(cx, cy)]
        for (x, y), col in list(self.floors.at.items()):
            for z, (kind, thing) in sorted(col.items()):
                if thing in WALLS:
                    self.floors.set(x, y, z, kind)
                    stack(x, y, z, thing)
                    n["floors"] += 1
        def blocks(d: dict) -> bool:
            old = [k for k in d if k in WALLS]
            for k in old:
                n["items"] += d[k]
                d[WALLS[k]] = d.get(WALLS[k], 0) + 2 * d.pop(k)
            return bool(old)
        for a in self.agents.values():
            blocks(a.inventory)
        for pos, pile in self.items.items():
            if blocks(pile):
                self.dirty_items.add(pos)
        for pos, m in self.world.meta.items():
            if isinstance(m.get("items"), dict) and blocks(m["items"]):
                self.world.dirty_meta.add(pos)
        store.set_meta("walls", n)
        if saved:
            print(f"walls to blocks (#457): {n['ground']} walls on the ground and {n['floors']} on built floors are two blocks each now, "
                  f"{n['cells_skipped']} cells were taken already and left as they were, {n['items']} walls in packs, piles and chests "
                  f"are {2 * n['items']} blocks; the save as it was: {aside}", flush=True)

    @cached_property
    def rules(self) -> GameRules:
        """The world's settings, an admin's to set (gamerules.py), read from its save once."""
        return GameRules(self.store)

    def flush(self):
        db = self.store.db
        for a in self.agents.values():
            db.execute("UPDATE agents SET json=? WHERE id=?", (json.dumps(a.to_json()), a.id))
        for pos in self.dirty_items:
            pile = self.items.get(pos)
            if pile:
                db.execute("INSERT OR REPLACE INTO ground_items VALUES(?,?,?)", (*pos, json.dumps(pile)))
            else:
                db.execute("DELETE FROM ground_items WHERE x=? AND y=?", pos)
        self.dirty_items.clear()
        self.floors.flush()
        db.execute("DELETE FROM creatures")
        db.executemany("INSERT INTO creatures VALUES(?,?)",
                       [(c.id, json.dumps(c.to_json())) for c in self.creatures.values()])
        self.store.set_meta("vitals", 2)                      # (the players above are in half hearts and half pieces: core.py)
        self.store.set_meta("tick", self.tick)
        self.store.set_meta("fires", [[list(k), v] for k, v in self.fires.items()])
        self.store.set_meta("timers", [[x, y, t, k] for (x, y), (t, k) in self.timers.items()])
        self.water.flush()
        self.world.flush()
        if self.event_log:
            self.event_log.flush()

    def taller(self, store):
        """Once, when a world saved with 32 cells a tile (-16 to 15) is first opened with these: the world file is
        copied aside first (world.before-tall.sqlite). Its chunks are read as they were, in the taller column, and
        saved that way as they change (chunks.py): a game from before could not read them again."""
        if store.get_meta("cells") is None:
            if store.db.execute("SELECT 1 FROM chunks LIMIT 1").fetchone():
                store.commit()
                copy = sqlite3.connect(store.path.with_name(store.path.stem + ".before-tall.sqlite"))
                store.db.backup(copy)
                copy.close()
            store.set_meta("cells", HIGH - LOW + 1)

    def maintain(self):
        anchors = [(a.x, a.y) for a in self.agents.values() if a.online]
        return self.world.unload_far(anchors)

    def close(self):
        self.flush()
        if self.event_log:
            self.event_log.close()
        self.store.close()
