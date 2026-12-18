"""An agent's own copy of the land, made from the world's stream (#624): the regions it was sent (views.py region), and on
it the server's own rules, the same code: where a step or a jump from a tile lands higher (Observation.ways_up, through
Bodies.lands: stairs, ladders, notches) and whether a tile is sheltered (Simulation.sheltered). observe says them of you;
an agent that makes its view from the stream asks them here, of any tile it was sent, and gets what observe would say.

    land = StreamLand(); land.add(region)                  # each region answer, as it comes (a later one of a tile wins)
    land.ways_up(body, jump=False)                         # body: anything with x, y, z (a tick's entity: z is its height)
    land.sheltered(x, y)

Nothing here is a rule of its own: World, Floors and the mixins are the server's. A tile it was not sent is not guessed:
asking of it raises KeyError (`missing`)."""

from types import SimpleNamespace

from .cells import col_solid, runs_col
from .chunks import CHUNK, Chunk
from .floors import Floors
from .sim.bodies import Bodies
from .sim.building import Building
from .sim.sleeping import Sleeping
from .sim.climbing import Climbing
from .sim.core import Simulation
from .sim.observe import Observation
from .sim.storeys import Storeys
from .tiles import BLOCKS, GROUNDS
from .world import World

# how many tiles round its view an agent's regions reach: sheltered's room is 14 tiles across at most (Simulation.sheltered),
# and a tile round it more for a step's landing (Bodies.lands) and the room's walls
ROUND = 16
BLOCK_OF = {b.char: i for i, b in enumerate(BLOCKS)}
GROUND_OF = {g.char: i for i, g in enumerate(GROUNDS)}
NAME_OF = {b.char: b.name for b in BLOCKS}


class RegionFloors(Floors):
    """The blocks built over the land, as the regions said them ([index, z, kind, the char of what stands on it])."""

    def __init__(self):                                   # (no save: what was sent is all there is)
        self.at, self.dirty = {}, set()


class RegionPlaced:
    """What a pack's block put on the land's top is made of, by tile, as the regions said it (`mats`: landblocks.py)."""

    def __init__(self):
        self.at = {}

    def mat(self, x: int, y: int, runs=None) -> str:
        return self.at.get((x, y), "")


class RegionWorld(World):
    """World over the tiles the regions said: its chunks made from them, so every World method is the server's."""

    def __init__(self, floors: RegionFloors, placed: RegionPlaced):   # (no save, no generator: World's own __init__ opens both)
        self.floors, self.placed, self.chunks, self.meta, self.dirty_meta = floors, placed, {}, {}, set()
        self.stood, self.tick, self.water, self.fresh, self._pending, self._gen = {}, 0, None, [], {}, None

    open_beyond = False      # (sheltered: land not sent reads as open meadow, see StreamLand.sheltered)

    def chunk(self, cx: int, cy: int) -> Chunk:
        if (cx, cy) not in self.chunks:
            if not self.open_beyond:
                raise KeyError(f"missing: no region sent of chunk {cx},{cy}")
            n = CHUNK * CHUNK
            return Chunk(cx, cy, bytearray(n), bytearray(n), [col_solid(0)] * n, [0] * n)
        return self.chunks[(cx, cy)]

    def take(self, d: dict):
        """A region answer -> its tiles, its built cells and where its blocks stand, into the chunks."""
        x0, y0, w, h, sea = d["x"], d["y"], d["w"], d["h"], d["sea"]
        cols = {int(k): runs_col(v) for k, v in d.get("cols", {}).items()}
        for j in range(h):                                # (a newer region is all there is of its tiles: a built cell it no longer has is gone, #648)
            for i in range(w):
                t = (x0 + i, y0 + j)
                self.floors.at.pop(t, None)
                self.placed.at.pop(t, None)
                self.stood.pop(t, None)
        for i, z, kind, ch in d.get("floors", []):
            self.floors.at.setdefault((x0 + i % w, y0 + i // w), {})[z] = [kind, NAME_OF.get(ch, "none")]
        for k, m in d.get("mats", {}).items():
            self.placed.at[(x0 + int(k) % w, y0 + int(k) // w)] = m
        for k, z in d.get("stood", {}).items():
            self.stood[(x0 + int(k) % w, y0 + int(k) // w)] = z
        for j in range(h):
            for i in range(w):
                x, y, k = x0 + i, y0 + j, j * w + i
                c = self.chunks.get((x >> 5, y >> 5))
                if c is None:
                    n = CHUNK * CHUNK
                    c = self.chunks[(x >> 5, y >> 5)] = Chunk(x >> 5, y >> 5, bytearray(n), bytearray(n), [0] * n, [0] * n)
                ch, g = d["rows"][j][i], d["ground"][j][i]
                t = (y & 31) * CHUNK + (x & 31)
                c.ground[t] = GROUND_OF[g]
                c.block[t] = 0 if ch == g else BLOCK_OF[ch]   # (a tile's char is its block's, or its ground's when it has none)
                land = cols[k] if k in cols else col_solid(ord(d["levels"][j][i]) - sea)
                c.cols[t] = land | self.floors.mask(x, y)     # (the world's column: the land's cells and the built ones)


class StreamLand(Bodies, Storeys, Climbing):
    """The server's rules over an agent's copy of the land. (sheltered looks up to 160 tiles round the one asked, some 13
    tiles out: the regions sent must reach that far round the view, ROUND.)"""

    ENCLOSE = Simulation.ENCLOSE
    put_at = Building.put_at
    bed_at, bed_of, describe, resolve = Sleeping.bed_at, Sleeping.bed_of, Building.describe, Building.resolve   # (the sleep's bed: nexel-agent#278)

    def __init__(self):
        self.floors, self.placed = RegionFloors(), RegionPlaced()
        self.world = RegionWorld(self.floors, self.placed)

    def add(self, region: dict):
        self.world.take(region)

    def ways_up(self, body, jump: bool) -> list:
        return Observation.ways_up(self, body, jump)

    def sheltered(self, x: int, y: int) -> bool:
        """(Its search goes depth first, up to 160 tiles, so far out on open land. Land not sent reads as open meadow there,
        and that changes no answer: a room is 14 tiles across at most, all of it within the regions round the view, and a
        search that leaves it passes 160 tiles and says no whatever lies further.)"""
        self.world.open_beyond = True
        try:
            return Simulation.sheltered(self, x, y)
        finally:
            self.world.open_beyond = False

    @staticmethod
    def body(x: int, y: int, z: int):
        """A body for the questions above: a tick's entity has its x, y and z (its height)."""
        return SimpleNamespace(x=x, y=y, z=z)
