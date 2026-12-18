"""Digging down: the cell under your feet goes, and you come down onto whatever ground is under it: a layer lower
where the ground is solid, further where it was hollow (a fall: Movement.fell). On a hill that cuts into it; at sea
level and below it digs a pit (down to DEEPEST). You climb out a layer at a time, as up any step.
And a hole dug beside you: `dig` aimed at a tile's ground with its height (`z`) takes the top cell of the land there,
a layer at a time, by hand or faster with a pickaxe (build mode's X on bare ground: web/js/build.js). Or a cell inside
the land that is open on a side (beside a hole, a tunnel's end): it goes and what is over it stays, a roof. So a way
down is dug as a tunnel, the room to stand in a step at a time ("like minecraft ... l shape tunnels. this enforce me
to dig huge columns"): build mode's X with the cursor in the ground.
And up: `dig` with dir "up" takes the cell over your own head (dig_over). With the cell in front of you at your head's
height (`dig` with dir and z: your z + 2) that is a step: head room to jump, and the block to jump onto. So whoever
can dig is never shut in: a stair is cut up out of any hole, two cells a layer, by hand too ("how do i climb up?
why i cant??": under their own stair a pickaxe dug level and down, and nothing dug upward).
What is dug is the block itself, in your pack (take_land)."""

from .. import tiles as T
from ..gen import HIGH, LOW, col_solid
from ..tiles import BLOCKS, DEEPER, DEPTH, GROUNDS, ORE_OF, TIERS, TOOLS, best_tool, tool_kind, tool_time
from .entities import ActionError, Agent
from .storeys import STOREY

DEEPEST = LOW                            # the bottom cell stays: the lowest ground is at its top (it was -12)


class Underground:
    """Simulation mixin: digging down."""

    def deepen(self, a: Agent, x: int, y: int):
        """Dig the bottom of the water at (x, y) a layer deeper (no water moves: there is only more of it here)."""
        deeper = DEEPER.get(self.world.ground(x, y))
        if deeper is None:
            raise ActionError("cannot_dig", "the water is as deep as it goes here", why="deepest")
        yield from self.wait(a, 1.2)
        if DEEPER.get(self.world.ground(x, y)) != deeper or self.world.block(x, y) != "none":
            raise ActionError("changed", "something changed there")
        a.add("dirt")
        self.set_tile(x, y, ground=deeper, by=a, cause="dig")
        return {"got": {"dirt": 1}, "depth": DEPTH[deeper]}

    def dig_land(self, a: Agent, args):
        """A `dig` at the land's own top at a tile, named by its height: the hole is a layer deeper. -> the action, or
        None (a block or a thing there, laid ground, water: building.py goes on with it)."""
        if "z" not in args:
            return None
        x, y = self.target(a, args, flat=True)
        z = self.surface(a, x, y, args["z"])
        if self.floors.get(x, y, z) is not None:
            return None
        if z not in self.world.surfaces(x, y):              # (inside the land: open on a side; shut in, not; air: not this)
            if self.open_cell(x, y, z):
                return self._lower(a, x, y, z, self.pickaxe(a, args), inside=True)
            if self.world.solid(x, y, z):
                raise ActionError("cannot_dig", "that is inside the land, with no air beside it: dig to it from next to it", why="enclosed")
            return None
        if z == self.world.stands(x, y):
            g, b = self.world.get(x, y)
            if BLOCKS[b].name not in ("none", "flower") or GROUNDS[g].liquid or GROUNDS[g].name in ("cobble", "floor", "bridge"):
                return None
        return self._lower(a, x, y, z, self.pickaxe(a, args))

    def dig_over(self, a: Agent, args):
        """`dig` with dir "up": the cell over your own head (your z + 2: the one that stops a jump). Land: it goes, what
        is over it stays. Something built (a floor, a step of stairs): it comes back into your pack, as from beside."""
        x, y, z = a.x, a.y, self.height(a) + 2
        if self.floors.get(x, y, z) is not None:
            return self.take_block(a, x, y, z, self.held(a, args))
        if not self.world.solid(x, y, z):
            raise ActionError("bad_target", f"nothing over your head to dig. For a step up: dig the block in front of you at "
                                            f"your head's height (dig with dir and z={z}), then jump onto the block under it", why="nothing_overhead")
        return self._lower(a, x, y, z, self.pickaxe(a, args), inside=True)

    def take_land(self, a: Agent, x: int, y: int, z: int, cause: str = "dig", keep: bool = True) -> str:
        """The cell of the land goes into the pack as the block it is (earth, stone: landblocks.py), to be put back
        as it was; stones are made of a stone block (the recipe `stone`). -> the item."""
        got = self.placed.take(x, y, z) or self.world.made_of(x, y, z)
        if keep:                                         # (not: ore that crumbled under too low a pickaxe, lost)
            a.add(got)
        if self.floors.get(x, y, z) is not None:           # (a roof or a floor dug through: it goes from the built cells too, #647)
            self.set_block(x, y, z, None, by=a, cause=cause)
        self.set_cell(x, y, z, False, by=a, cause=cause)
        return got

    def shown_ores(self, x: int, y: int) -> dict[int, str]:
        """The ore cells of the tile's column that show: with air on a side (over, under, beside: a cave's wall, a
        cliff, a hole's side) -> {z: the ore's item}. What is shut in the rock is never told (a screen draws these,
        an agent is told of them: observe.py): a page cannot be read for the veins under the land."""
        c, w = self.land_col(x, y), self.world
        shut = (c << 1) & (c >> 1)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shut &= self.land_col(x + dx, y + dy)
        bare, out, top = c & ~shut, {}, w.stone(x, y)
        while bare:
            low = bare & -bare
            z = low.bit_length() - 1 + LOW
            bare ^= low
            if z <= top and self.placed.kind(x, y, z) is None and (o := w.ore(x, y, z)):
                out[z] = o.item
        return out

    def ores_near(self, x: int, y: int) -> dict[str, dict]:
        """...of a tile whose cells changed and of the four beside it (a cell dug bares the ones round it): {"dx,dy": {z: item}}."""
        return {f"{dx},{dy}": {str(z): o for z, o in self.shown_ores(x + dx, y + dy).items()} for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}

    def open_cell(self, x: int, y: int, z: int) -> bool:
        """A cell of the land with air on a side of it (over it, under it, beside it): it can be dug."""
        w = self.world
        return w.solid(x, y, z) and any(not w.solid(x + dx, y + dy, z + dz) for dx, dy, dz in
                                        ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)))

    def pickaxe(self, a: Agent, args) -> str | None:
        """The pickaxe the dig is done with (`with`: any tier of one, tiles.py TOOLS), or None: by hand."""
        item = self.held(a, args)
        return item if tool_kind(item) == "pickaxe" else None

    def lost(self, x: int, y: int, z: int, pick: str | None) -> str | None:
        """A cell of ore keeps its ore only for a pickaxe of its tier or better (tiles.py ORES): one too low, or bare
        hands, breaks it all the same (nobody is shut in by a vein), and the ore crumbles. -> what is said of it, or None."""
        o = ORE_OF.get(self.placed.kind(x, y, z) or self.world.made_of(x, y, z))
        if not o or (pick is not None and TOOLS[pick][1] >= o.tier):
            return None
        return f"the {o.item.replace('_', ' ')} crumbled: it is kept only with a {TIERS[o.tier]} pickaxe or better"

    def _lower(self, a: Agent, x: int, y: int, z: int, pick: str | None, inside: bool = False):
        self.reach(a, x, y, z=z)
        lost = self.lost(x, y, z, pick)
        h = self.height(a)
        over = (x, y, z) == (a.x, a.y, h + 2)                # (the cell over your own head: dig_over)
        if inside and not over and not (abs(x - a.x) + abs(y - a.y) == 1 and h <= z <= h + 2):   # (in front of you: not through the land)
            raise ActionError("out_of_range", "a cell inside the land is dug from beside it, from your feet to your head, "
                                              "or over your own head (dir: up)", why="inside")
        for again in (False, True):
            if z <= DEEPEST:
                raise ActionError("cannot_dig", "this is as deep as it goes", why="deepest")
            if not self.world.solid(x, y, z) or (self.world.solid(x, y, z + 1) and not (inside and self.open_cell(x, y, z))):
                raise ActionError("changed", "something changed there")
            if any(self.height(b) == z for b in self.bodies_on(x, y)):
                raise ActionError("occupied", "someone is standing there", on="body")
            if not again:
                yield from self.wait(a, 0.8 * tool_time(pick) if pick else 2.4)      # (by hand it is slow work; a better pickaxe is quicker: tiles.py TIER_TIME)
        if z == self.world.stands(x, y) and self.world.block(x, y) == "flower":
            a.add("flower")
            self.world.set(x, y, block="none")
        self.tire(a, "dig")
        self.use(a, pick)
        got = self.take_land(a, x, y, z, keep=not lost)
        if got in ORE_OF and not lost:
            self.gain_xp(a, 2 + 2 * ORE_OF[got].tier, x, y)    # (ore won from the rock: worth more the deeper its kind lies)
        a.bump("dug")
        return {"got": {} if lost else {got: 1}, **({"lost": lost} if lost else {}), "cell": [x, y, z], "level": self.ground_under(x, y, z - 1)}

    def _diggable_down(self, a: Agent) -> bool:
        g, b = self.world.get(a.x, a.y)
        return (BLOCKS[b].name == "none" and not GROUNDS[g].liquid and GROUNDS[g].name not in ("bridge", "floor")
                and self.height(a) > DEEPEST)

    def _tool_dig_down(self, a: Agent, args):
        pick = self.pickaxe(a, args)                       # (by hand too, slower: "i should be able to break this block by putting myself in top of it then digging under my feets")
        x, y = a.x, a.y
        if self.swimming(a) and GROUNDS[self.world.get(x, y)[0]].liquid:     # the bottom under you, from the surface
            if not pick:
                raise ActionError("need_tool", "digging the bottom needs a pickaxe in hand (with: pickaxe)"
                                  + ("" if best_tool(a.inventory, "pickaxe") else "; craft one"), tool="pickaxe", have=bool(best_tool(a.inventory, "pickaxe")))
            return (yield from self.deepen(a, x, y))
        if a.sailing or not self._diggable_down(a):
            raise ActionError("cannot_dig", "you need to stand on clear ground to dig down"
                              + (" (this is as deep as it goes)" if self.height(a) <= DEEPEST else ""), why="deepest" if self.height(a) <= DEEPEST else "not_clear")
        yield from self.wait(a, 1.5 * tool_time(pick) if pick else 3.0)
        if not self._diggable_down(a) or (a.x, a.y) != (x, y):
            raise ActionError("changed", "something changed here")
        z = self.height(a)
        lost = self.lost(x, y, z, pick)
        self.use(a, pick)
        got = self.take_land(a, x, y, z, cause="dig_down", keep=not lost)
        return {"got": {} if lost else {got: 1}, **({"lost": lost} if lost else {}), "level": self.height(a), **self.fell(a, z - self.height(a))}

    def raise_land(self, a, x, y, item):
        """A block of earth or stone on the land: the ground there comes up a layer, as digging takes it down one."""
        for again in (False, True):
            top = self.world.top(x, y)
            if self.world.col(x, y) != col_solid(top) or top >= HIGH:
                raise ActionError("bad_target", "earth goes on open ground", why="not_open_ground")
            if self.world.block(x, y) not in ("none", "flower"):
                raise ActionError("occupied", f"there is a {self.world.block(x, y).replace('_', ' ')} there", on=self.world.block(x, y))
            if self.bodies_on(x, y):
                raise ActionError("occupied", "someone is standing there", on="body")
            if not again:
                yield from self.wait(a, 0.3)
        if self.world.block(x, y) == "flower":
            a.add("flower")
            self.world.set(x, y, block="none")
        a.add(item, -1)
        self.placed.put(x, y, top + 1, item)             # (dug again it is this block, whatever the height)
        self.set_cell(x, y, top + 1, True, by=a, cause="place")
        a.bump("placed")
        return {"level": top + 1}

    def put_land(self, a, x, y, z, item):
        """A block of earth or stone into the empty cell (x, y, z): anywhere within reach where something solid is
        beside it (under it, over it, on one of its four sides: land, or a built block): a wall of stone two high, a
        roof from wall to wall, a hole in a cliff shut again ("why cant i place block in that mode also ??": earth
        went on open ground only). Not into a cell somebody stands in, nor onto water or onto what stands on a tile."""
        w, near = self.world, ((0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))
        self.reach(a, x, y, z=z)
        for again in (False, True):
            if not LOW < z <= HIGH or w.solid(x, y, z) or self.floors.get(x, y, z) is not None:
                raise ActionError("occupied", "that cell is not empty", on="thing")
            if not any(w.solid(x + i, y + j, z + k) or self.floors.get(x + i, y + j, z + k) is not None for i, j, k in near):
                raise ActionError("bad_target", "a block goes against something solid: the ground, a wall, another block", why="no_support")
            if z == w.top(x, y) + 1 and z - w.level(x, y) < STOREY and (w.block(x, y) != "none" or w.ground(x, y) not in T.LAND):
                # (what stands on the land fills the storey over it; a cell higher, on a floor or on a block, is clear of it)
                raise ActionError("occupied", "something is on that ground (or it is water: place without z fills it)", on="thing")
            if any(self.height(b) < z <= self.height(b) + 2 for b in self.bodies_on(x, y)):
                raise ActionError("occupied", "someone is standing there", on="body")
            if not again:
                yield from self.wait(a, 0.3)
        a.add(item, -1)
        self.placed.put(x, y, z, item)
        self.set_cell(x, y, z, True, by=a, cause="place")
        a.bump("placed")
        return {"cell": [x, y, z]}
