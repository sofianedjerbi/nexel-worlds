"""Changing the world: digging, placing (including multi-tile structures) and crafting."""

from .. import tiles as T
from ..tiles import BLOCKS, GROUNDS, PLACEABLE, RECIPES
from ..works import WORKERS
from .constants import CROP_STAGE, MAX_TEXT, sec
from .entities import ActionError
from .progress import XP_CRAFT, XP_DIG


class Building:
    """Simulation mixin: changing the world: digging, placing (including multi-tile structures) and crafting."""

    def resolve(self, x, y) -> tuple[int, int]:
        """Point a part of a multi-tile structure at the structure's own tile (dig, burn, describe it)."""
        if self.world.block(x, y) in ("part", "flat_part"):
            hit = T.structure_at(self.world.block, x, y)
            if hit:
                return hit[0], hit[1]
        return x, y

    def clear_structure(self, x, y, by=None, cause=None, ground=None):
        """Remove a structure (given its own tile) together with the rest of its footprint."""
        tiles = [t for t in T.cells(self.world.block(x, y), x, y) if t == (x, y) or self.resolve(*t) == (x, y)]   # (a part only
        for tx, ty in tiles:                                                     #  if it is this one's: a bed set down before #542
            self.set_tile(tx, ty, block="none", ground=ground, by=by, cause=cause)   #  is on its one tile, its head maybe on another's part)

    def describe(self, x, y) -> str:
        x, y = self.resolve(x, y)
        g, b = self.world.ground(x, y), self.world.block(x, y)
        return g if b == "none" else f"{b} on {g}"

    def _tool_dig(self, a, args):
        if str(args.get("dir", "")).lower() == "up":       # (the cell over your own head: underground.py)
            return (yield from self.dig_over(a, args))
        up = self.dig_up(a, args) or self.dig_land(a, args)   # (a block built over the ground, or what stands on one: storeys.py;
        if up is not None:                                     #  the land's own top at a height: a hole, underground.py)
            return (yield from up)
        x, y = self.resolve(*self.target(a, args, flat=True))   # (flat: a wall is dug at your own height, whatever is on top of it)
        g, b = self.world.get(x, y)
        block, ground = BLOCKS[b], GROUNDS[g]
        z = self.height(a) + 1                             # the cell in front of you, at your body's height
        bare = block.name == "none" or self.world.stands(x, y) != z     # (what stands on the tile is not on this cell: up on the hill over your tunnel, a tree was chopped for the wall)
        pick = self.pickaxe(a, args)
        if bare and self.world.solid(x, y, z) and pick:
            yield from self.wait(a, 1.0 * T.tool_time(pick))   # into a wall: that cell goes (a step cut down, or a tunnel)
            if not self.world.solid(x, y, z) or self.height(a) + 1 != z:
                raise ActionError("changed", "something changed there")
            self.use(a, pick)
            lost = self.lost(x, y, z, pick)                # (ore under too low a pickaxe crumbles: underground.py)
            got = self.take_land(a, x, y, z, keep=not lost)   # (the block itself, earth or stone: underground.py)
            return {"got": {} if lost else {got: 1}, **({"lost": lost} if lost else {}), "cell": [x, y, z]}
        self.reach(a, x, y, z=self.world.stands(x, y))     # (anything else is on the tile's ground, its lowest: too high up, or down, is out of reach. It was the
                                                           #  ground there nearest your own height: a flower was picked from a stair 24 layers over it)
        if block.name != "none" and self.land_between(a, x, y, self.world.stands(x, y)):
            raise ActionError("out_of_range", f"the {block.name.replace('_', ' ')} at ({x},{y}) is behind the land: nothing is reached through it", why="behind")
        if block.name == "none" and ground.liquid:           # the bottom of the water: a layer deeper
            return (yield from self.deepen(a, x, y))
        if block.name == "none":
            built ={"cobble": ("path", "dirt"), "floor": ("plank", "dirt"), "bridge": ("plank", "water")}
            if ground.name in built:                       # what you lay, you can take up again
                item, under = built[ground.name]
                if under == "water" and self.entity_at(x, y):
                    raise ActionError("occupied", "someone is standing on it", on="body")
                yield from self.wait(a, 0.5)
                a.add(item)
                self.set_tile(x, y, ground=under, by=a, cause="dig")
                return {"got": {item: 1}}
            if not ground.diggable or ground.name in ("tilled", "wet_tilled"):
                raise ActionError("cannot_dig", f"{ground.name} cannot be dug", what=ground.name)
            if self.held(a, args) != T.TILL_TOOL:
                raise ActionError("need_tool", f"tilling needs a {T.TILL_TOOL} in hand (with: {T.TILL_TOOL})"
                                  + ("" if a.count(T.TILL_TOOL) else "; craft one at a workbench"), tool=T.TILL_TOOL, have=a.count(T.TILL_TOOL) > 0)
            yield from self.wait(a, 0.6)
            if self.world.block(x, y) != "none":
                raise ActionError("changed", "something was placed there")
            self.set_tile(x, y, ground="tilled", by=a, cause="dig")
            self.use(a, T.TILL_TOOL)
            if ground.name == "grass" and self.rng.random() < T.TILL_SEED:      # (a seed in the turned grass, of any crop)
                found = self.rng.choice(sorted(T.SEEDS))
                a.add(found)
                return {"got": {found: 1}}
            return {}
        if block.hardness <= 0:
            raise ActionError("cannot_dig", f"{block.name} cannot be dug", what=block.name)
        tool = self.held(a, args)
        kind = T.tool_kind(tool)                            # (any tier of an axe, of a pickaxe: tiles.py TOOLS)
        if block.needs_tool and kind != block.needs_tool:
            raise ActionError("need_tool", f"digging {block.name} needs a {block.needs_tool} in hand "
                              f"(with: {block.needs_tool})" + ("" if T.best_tool(a.inventory, block.needs_tool) else "; you have none"),
                              tool=block.needs_tool, have=bool(T.best_tool(a.inventory, block.needs_tool)))
        seconds = block.hardness / 20 * (T.tool_time(tool) if kind in (block.tool, block.needs_tool) else 1)   # with the right tool in hand, by its tier
        if block.tool and kind != block.tool:
            seconds *= T.BY_HAND[block.tool]
        if block.quick:
            seconds = 0                                     # picking and plucking: instant, even on the run
        yield from self.wait(a, seconds)
        if self.world.get(x, y)[1] != b:
            raise ActionError("changed", "the block changed while digging")
        if tool and kind in (block.tool, block.needs_tool) and not block.quick:
            self.use(a, tool)                        # (the tool that did the work: not one held while a flower is picked)
        drops = dict(block.drops)
        if block.name in ("sprout", "crop", "ripe_crop"):   # (its own seed back; ripe, its produce and a seed more)
            kind = self.world.crop(x, y)
            drops = {kind: 3, T.SEED_OF[kind]: 2} if block.name == "ripe_crop" else {T.SEED_OF[kind]: 1}
        if block.name in ("chest", "basket", "trough"):
            drops = self._merge(drops, self.world.meta.get((x, y), {}).get("items", {}))
        if block.name in WORKERS:                    # (a furnace, a campfire: what was in it, burning or made: working.py)
            drops = self._merge(drops, self.work_left(x, y))
        for k, n in drops.items():
            a.add(k, n)
        self.gain_xp(a, XP_DIG.get(block.name, 0), x, y)
        if block.hardness > 3:                       # (work: not a flower picked in passing)
            self.tire(a, "dig")
        if block.name in T.PICKED:
            # picking takes the fruit or berries; the plant stays, bare, and bears again later
            bare, seconds = T.PICKED[block.name]
            self.set_tile(x, y, block=bare, by=a, cause="pick")
            self.timers[(x, y)] = [self.tick + sec(seconds), "fruit"]
            a.bump("dug")
            return {"got": drops}
        if block.name in ("tree", "bare_fruit_tree"):
            # a felled tree leaves its stump (dig it up for a last bit of wood); a new tree grows there later
            self.set_tile(x, y, block="stump", by=a, cause="dig")
            self.timers[(x, y)] = [self.tick + sec(1200), "regrow"]
        else:
            self.clear_structure(x, y, by=a, cause="dig")
        a.bump("dug")
        return {"got": drops}

    @staticmethod

    def _merge(a: dict, b: dict) -> dict:
        out = dict(a)
        for k, n in b.items():
            out[k] = out.get(k, 0) + n
        return out

    def _tool_place(self, a, args):
        up = self.place_up(a, args)                        # (a block for a cell over the ground, a thing for a built block, earth: storeys.py)
        if up is not None:
            return (yield from up)
        x, y = self.target(a, args)
        item = str(args.get("item", ""))
        if not a.count(item):
            raise ActionError("missing_item", f"you have no {item}", item=item, have=0)
        if item == "hob":                                  # a hob set down is lit: a creature, and yours (hob.py)
            return (yield from self._place_hob(a, x, y))
        g, b = self.world.ground(x, y), self.world.block(x, y)
        picked = b == "flower"   # flowers are decoration: building over one picks it for you
        if picked:
            b = "none"
        if item in T.FILLERS:
            options = T.FILLERS[item]
            if b != "none":
                raise ActionError("occupied", f"{args.get('dir') or 'that tile'} has {b}", on=b)
            if g not in options:
                raise ActionError("bad_target", f"{item} goes on {', '.join(sorted(options))}, not {g}", why="wrong_ground", item=item, ground=g, goes_on=sorted(options))
            yield from self.wait(a, 0.3)
            if self.world.ground(x, y) != g or self.world.block(x, y) not in ("none", "flower"):
                raise ActionError("changed", "the tile changed")
            if self.world.block(x, y) == "flower":
                a.add("flower")
            a.add(item, -1)
            self.set_tile(x, y, ground=options[g], by=a, cause="place")
            a.bump("placed")
            return {}
        if item not in PLACEABLE:
            raise ActionError("not_placeable", f"{item} cannot be placed. Placeable: "
                              f"{', '.join(sorted(PLACEABLE) + sorted(T.FILLERS))}")
        block = self._torch(x, y, args.get("wall")) if item == "torch" else self.faced(a, item, x, y, args.get("face"))
        if block in T.FOOTPRINT or block in T.BED_HEAD:
            return (yield from self._place_structure(a, item, block, x, y))
        if b != "none":
            raise ActionError("occupied", f"{args.get('dir') or 'that tile'} has {b}", on=b)
        if block == "boat":
            if g not in T.DEPTH:
                raise ActionError("bad_target", "boats go on water next to you", why="boat_water")
        elif not GROUNDS[T.G[g]].walkable:
            raise ActionError("bad_target", f"cannot place on {g}", why="cannot_place_on", ground=g)
        if item in T.SEEDS and g not in T.SEED_GROUNDS:
            raise ActionError("bad_target", "seeds only grow in tilled soil (dig the ground first)", why="seed_soil")
        if BLOCKS[T.B[block]].solid and self.entity_at(x, y):
            raise ActionError("occupied", "someone is standing there", on="body")
        yield from self.wait(a, 0.3)
        if self.world.block(x, y) not in ("none", "flower"):
            raise ActionError("changed", "tile was taken")
        if self.world.block(x, y) == "flower":
            a.add("flower")
        if BLOCKS[T.B[block]].solid and self.entity_at(x, y):
            raise ActionError("occupied", "someone stepped there", on="body")
        afloat = block == "boat" and self.entity_at(x, y)  # (a boat is no wall: it goes under who swims there)
        if afloat and afloat is not a:
            raise ActionError("occupied", "someone is in the water there", on="body")
        a.add(item, -1)
        if afloat:                                         # put down where you swim: you are in it, as stepping into it
            return self.board(a, x, y, placed=True)
        self.set_tile(x, y, block=block, by=a, cause="place")
        if block == "sprout":
            self.world.set_meta(x, y, {"crop": T.SEEDS[item]})
            self.timers[(x, y)] = [self.tick + CROP_STAGE, "ripen"]
        if block == "mailbox":
            self.world.set_meta(x, y, {"owner": a.name, "letters": []})
        if block == "flag" or (block == "sign" and str(args.get("text") or "").strip()):     # ("Signs = write when placing")
            text = str(args.get("text") or f"claimed by {a.name}").strip()[:MAX_TEXT]
            self.world.set_meta(x, y, {"text": text, "by": a.name})
        a.bump("placed")
        return {}

    def put_at(self, x, y, z) -> bool:
        """The cell is a block somebody put: a built one, or land whose top is a block of a pack (what a screen is
        told of it, core.py mat; web/js intent.js putAt reads the same). What a torch hangs on and what closes a room."""
        return self.world.solid(x, y, z) and (self.floors.get(x, y, z) is not None or bool(self.placed.mat(x, y, self.land_runs(x, y))))

    def faced(self, a, item, x, y, face=None):
        """The block an item is set down as at (x, y): its own, and a bed's by the way its head points (`face`: N, E,
        S or W; none said: away from you)."""
        if item != "bed":
            return PLACEABLE.get(item)
        block = T.bed_block(face, x - a.x, y - a.y)
        if not block:
            raise ActionError("bad_args", "face is N, E, S or W: the way the bed's head points")
        return block

    def _torch(self, x, y, wall):
        """A torch's block: on the floor, or hung on the wall on that side of its tile (wall: N, E, S or W): a block
        somebody put standing beside it (#457: what is built is built of blocks, there is no wall piece)."""
        if not wall:
            return T.TORCHES[None]
        if wall not in T.DIRS:
            raise ActionError("bad_args", "wall is N, E, S or W: the side of the tile its wall is on")
        dx, dy = T.DIRS[wall]
        on = self.world.block(x + dx, y + dy)
        if not self.put_at(x + dx, y + dy, self.world.level(x, y) + 1):
            raise ActionError("bad_target", f"a torch hangs on a block put beside it (plank, stone_block), not on {on}", why="torch_wall", on=on)
        return T.TORCHES[wall]

    def _structure_spot(self, a, block, x, y):
        anchor, tiles = T.footprint(block, x, y, a.x, a.y)
        for tx, ty in tiles:
            if (tx, ty) == (a.x, a.y):
                raise ActionError("occupied", f"stand outside the {block.replace('_', ' ')}'s spot (it covers "
                                  f"{T.span(block)[0]}x{T.span(block)[1]} tiles in front of you)", on="you")
            if self.world.rim(tx, ty) or self.world.level(tx, ty) != self.world.level(x, y):
                raise ActionError("cliff_edge", f"the {block.replace('_', ' ')} has to stand on one level, clear of the edge")
            g = GROUNDS[self.world.get(tx, ty)[0]]
            if not g.walkable or g.liquid:
                raise ActionError("bad_target", f"{block.replace('_', ' ')} needs dry land ({tx},{ty} is {g.name})", why="needs_dry", item=block, ground=g.name)
            if self.world.block(tx, ty) not in ("none", "flower"):
                raise ActionError("occupied", f"({tx},{ty}) has {self.world.block(tx, ty)}", on=self.world.block(tx, ty))
            if BLOCKS[T.B[block]].solid and self.entity_at(tx, ty):
                raise ActionError("occupied", "something is standing in the way", on="body")
        return anchor, tiles

    def _place_structure(self, a, item, block, x, y):
        self._structure_spot(a, block, x, y)
        yield from self.wait(a, 0.5)
        anchor, tiles = self._structure_spot(a, block, x, y)
        part = "part" if BLOCKS[T.B[block]].solid else "flat_part"
        a.add(item, -1)
        for tx, ty in tiles:
            if self.world.block(tx, ty) == "flower":
                a.add("flower")
            self.set_tile(tx, ty, block=block if (tx, ty) == anchor else part, by=a, cause="place")
        a.bump("placed")
        return {"at": list(anchor), "tiles": [list(t) for t in tiles]}

    def stations(self, a) -> list:
        """The stations (a workbench, a fire) within reach of `a` (Bodies.near_block)."""
        return [s for s in T.STATIONS if self.near_block(a, s)]

    def _tool_craft(self, a, args):
        name = str(args.get("recipe", args.get("item", "")))
        r = RECIPES.get(name)
        if r is None:
            raise ActionError("unknown_recipe", f"recipes: {', '.join(RECIPES)}")
        n = min(self._n(args), 20)
        def check():
            can = T.can_craft(r, a.inventory, self.stations(a), n)
            if can["station"]:
                raise ActionError("need_station", f"{name} must be crafted within {T.REACH['station']} tiles of a {r.station}", station=r.station)
            if can["missing"]:
                raise ActionError("missing_items", f"need {can['missing']} more for {n}x {name}", missing=can["missing"])
        check()
        yield from self.wait(a, r.ticks / 10 * n)
        check()                                             # (again, once the time it takes has passed)
        for k, v in r.inputs.items():
            a.add(k, -v * n)
        for k, v in r.output.items():
            a.add(k, v * n)
        self.stats["crafts"] += 1
        a.bump("crafted", n)
        self.gain_xp(a, XP_CRAFT * n, a.x, a.y)
        self.emit("craft", a.x, a.y, name=a.name, made={k: v * n for k, v in r.output.items()})
        return {"made": {k: v * n for k, v in r.output.items()}}
