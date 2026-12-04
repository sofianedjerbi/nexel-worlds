"""What an agent perceives: the observation dict of the agent API."""

from .. import tiles as T
from .constants import VIEW_R

YOU, ITEMS, WATER, AGENT = "@", "$", "~", "P"   # the grid's own chars, over the land's: you, items lying there, running water, another agent
LOW, HIGH = -26, 35                 # the heights height_char tells apart (deeper or higher reads as the end one)
ORES_SEEN = {"r": 4, "below": 3, "above": 4}   # the ore an agent is told of: this far round it, this far under and over its height


def height_char(lv: int) -> str:
    """A height for the agents: 0-9 and A, B, C (10-12) up; a, b, c... (-1, -2, -3...) down in pits. Z is 35 or
    higher, z is 26 down or deeper (the land goes to 512 each way: your own height is said in full, `z`)."""
    return str(lv) if 0 <= lv <= 9 else chr(55 + min(lv, HIGH)) if lv > 9 else chr(96 - max(lv, LOW))


from .climbing import STAIRS
from .entities import CREATURES, Agent
from .progress import level_of
from .specs import LEGEND


class Observation:
    """Simulation mixin: what an agent perceives: the observation dict of the agent API."""

    # -------------------------------------------------------- observation

    def built_low(self, x, y, inside) -> int | None:
        """How far down from the top of the tile's ground column its built cells go (a plank wall, its roof: not
        stairs, taken whole), or None: no column built at its top, or the height shown is not that column's (a hill
        over a cave, seen from outside). The game digs none of them but the top (storeys.py), as observe's built says."""
        col = self.floors.at.get((x, y))
        if not col:
            return None
        lv = self.world.level(x, y)
        if not inside and self.top_seen(x, y) != lv:
            return None
        z = lv
        while (cell := col.get(z)) is not None and cell[0] != STAIRS:
            z -= 1
        return z + 1 if z < lv else None

    def ways_up(self, a, jump: bool) -> list:
        """The directions a step (or with `jump`, a jump) from here lands higher, as the game lands it (bodies.lands:
        up a ladder or a flight of stairs; a jump onto a step with room over it and your head, a notch cut at head
        height): what the heights alone cannot say (the column's top shows, not the notch, not the ladder's reach)."""
        h = self.height(a)
        return [d for d, (dx, dy) in T.DIRS.items()
                if (land := self.lands(h, a.x, a.y, a.x + dx, a.y + dy, climbs=True, jump=jump)) is not None and land > h]

    def observe(self, a: Agent, consume_events=True) -> dict:
        R = VIEW_R
        ents = {}
        out_ents = []
        here = self.height(a)      # (each body's dz: its height less yours, in layers - reach counts it, bodies.in_reach)
        for o in self.agents.values():
            if o is not a and o.online and abs(o.x - a.x) <= R and abs(o.y - a.y) <= R:
                ents[(o.x, o.y)] = AGENT
                out_ents.append({"id": o.id, "kind": "agent", "name": o.name, "dx": o.x - a.x, "dy": o.y - a.y,
                                 "dz": self.height(o) - here, "hp": o.hp, "holding": self.best_weapon(o) or "nothing",
                                 "doing": o.action.tool if o.action else "idle"})
        for c in self.creatures.values():
            if abs(c.x - a.x) <= R and abs(c.y - a.y) <= R:
                ents.setdefault((c.x, c.y), CREATURES[c.kind]["char"])
                out_ents.append({"id": c.id, "kind": c.kind, "dx": c.x - a.x, "dy": c.y - a.y, "dz": self.height(c) - here, "hp": c.hp, **({"name": c.name} if c.name else {})})
        out_ents.sort(key=lambda e: abs(e["dx"]) + abs(e["dy"]))
        grid, used = [], set()
        for y in range(a.y - R, a.y + R + 1):
            row = []
            for x in range(a.x - R, a.x + R + 1):
                if (x, y) == (a.x, a.y):
                    ch = YOU
                elif (x, y) in ents:
                    ch = ents[(x, y)]
                else:
                    ch = self.world.char(x, y)
                    if ch in "Zz":     # the rest of a structure shows as the structure
                        ch = self.world.char(*self.resolve(x, y))
                    if (x, y) in self.items and self.world.block(x, y) == "none":
                        ch = ITEMS
                    elif (x, y) in self.water.at and self.world.block(x, y) == "none":
                        ch = WATER              # (water that runs, in a hole or on the ground: flow.py)
                used.add(ch)
                row.append(ch)
            grid.append("".join(row))
        # heights, same window: a digit per tile (0 is low ground), a capital letter (B = 1...) for stairs going south;
        # only sent when there is any relief in view
        inside = self.in_cave(a)            # (outside the caves, their roofs are the ground)
        heights = ["".join(height_char(self.world.level(x, y) if inside else self.top_seen(x, y)) for x in range(a.x - R, a.x + R + 1))
                   for y in range(a.y - R, a.y + R + 1)]
        if all(set(h) <= {"0"} for h in heights):
            heights = None
        # roofs, same window: 1 where something is over the tile (a roof or a floor laid over it, or the land in a
        # cave), 0 under the sky; only sent when any tile in view is covered. (A screen draws a roof; an agent sees it.)
        roofs = ["".join("1" if self.world.roof(x, y) else "0" for x in range(a.x - R, a.x + R + 1))
                 for y in range(a.y - R, a.y + R + 1)]
        if all(set(r) <= {"0"} for r in roofs):
            roofs = None
        # built, same window: where a tile's ground column holds built cells (a plank wall, a step: floors.py), the
        # height of the lowest, as a height char; "-" where there is none. Only sent when any tile in view has one. The
        # grid shows the land under them, and a built cell under another is not dug (storeys.py): what a screen draws.
        built = ["".join("-" if (lo := self.built_low(x, y, inside)) is None else height_char(lo)
                         for x in range(a.x - R, a.x + R + 1)) for y in range(a.y - R, a.y + R + 1)]
        if all(set(b) <= {"-"} for b in built):
            built = None
        items, signs = [], []
        for (x, y), pile in self.items.items():
            if abs(x - a.x) <= R and abs(y - a.y) <= R and pile:
                items.append({"dx": x - a.x, "dy": y - a.y, "items": pile})
        for (x, y), m in self.world.meta.items():
            if abs(x - a.x) <= R and abs(y - a.y) <= R and "text" in m:
                signs.append({"dx": x - a.x, "dy": y - a.y, "kind": self.world.block(x, y), "text": m["text"]})
        items.sort(key=lambda e: abs(e["dx"]) + abs(e["dy"]))
        signs.sort(key=lambda e: (abs(e["dx"]) + abs(e["dy"]), e["dy"], e["dx"]))   # (the nearest first, then north to south, west to east: the 10 kept are the same 10 an agent picks from its regions, #624)
        ores = self.ores_seen(a)
        return {
            **self.me(a, consume_events),
            "grid": grid,
            **({"heights": heights} if heights else {}),
            **({"roofs": roofs} if roofs else {}),
            **({"built": built} if built else {}),
            "legend": {ch: LEGEND[ch] for ch in sorted(used) if ch in LEGEND},
            "entities": out_ents[:20],
            "items": items[:15],
            "signs": signs[:10],
            **({"ores": ores} if ores else {}),
        }

    def me(self, a: Agent, consume_events=True) -> dict:
        """Your own body, as a page and an agent both read it (the `me` op, #643): where you are, your hearts, hunger,
        bag, what you wear, what you can do and make here, and what you heard since you last asked. The land, the
        bodies and the things round you are the screen's (hello, watch, region, ticks)."""
        events = a.events
        if consume_events:
            a.events = []
        here_g, here_b = self.world.ground(a.x, a.y), self.world.block(a.x, a.y)
        return {
            "tick": self.tick,
            "time": self.clock(),
            "self": {"id": a.id, "name": a.name, "x": a.x, "y": a.y, "hp": a.hp, "hunger": a.hunger, "saturation": round(a.sat, 1),
                     "inventory": dict(sorted(a.inventory.items())), "wearing": dict(a.worn), "armor": self.armor(a), **({"used": dict(a.used)} if a.used else {}), "race": a.race, "swimming": self.swimming(a), "deaths": a.deaths, **({"held": a.held} if a.held else {}),
                     "action": a.action.tool if a.action else a.aside.tool if a.aside else None,
                     "spawn": a.spawn, "sailing": a.sailing, "can": a.can, "xp": a.xp, "level": level_of(a.xp)[0], "in_cave": self.in_cave(a), "z": self.height(a),
                     "over_head": self.world.solid(a.x, a.y, self.height(a) + 2), "vn": a.via_done,   # (over_head: a jump needs it dug)
                     "step_up": self.ways_up(a, False), "jump_up": self.ways_up(a, True),   # (what heights alone cannot say)
                     # what you can make now: the stations within reach, and how many times your bag allows each recipe (tiles.py can_craft)
                     "stations": self.stations(a), "craftable": {k: n for k, r in T.RECIPES.items() if (n := T.can_craft(r, a.inventory)["n"])},
                     "standing_on": here_g if here_b == "none" else f"{here_g}+{here_b}",
                     "sheltered": self.sheltered(a.x, a.y)},
            "events": events,
        }

    def ores_seen(self, a: Agent, r: int = ORES_SEEN["r"], below: int = ORES_SEEN["below"], above: int = ORES_SEEN["above"]) -> list[dict]:
        """The ore in the rock round you that shows (underground.py shown_ores: a cell of it with air on a side), the
        nearest first: where it is (dx, dy, its cell z) and what it is (ores.py ORES). What is shut in the rock is not seen."""
        h, out = self.height(a), []
        for y in range(a.y - r, a.y + r + 1):
            for x in range(a.x - r, a.x + r + 1):
                out += [{"dx": x - a.x, "dy": y - a.y, "z": z, "ore": o} for z, o in self.shown_ores(x, y).items() if h - below <= z <= h + above]
        out.sort(key=lambda e: abs(e["dx"]) + abs(e["dy"]) + abs(e["z"] - h))
        return out[:10]
