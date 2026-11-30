"""Where a tile's block stands. A tile holds one block (a tree, a rock, a chest), on its lowest ground: until a cell is
dug open under it (a tunnel under a tree), when the lowest ground is the tunnel's floor and the block stays up where it
stood. That height is kept here, for those tiles alone, in its own table of the save (#450). World's (world.py)."""

from .gen import CHUNK, HIGH, LOW


class Standing:
    def open_stood(self):
        self.store.db.execute("CREATE TABLE IF NOT EXISTS stood(x INTEGER, y INTEGER, z INTEGER, PRIMARY KEY(x, y))")
        self.stood: dict[tuple[int, int], int] = {(x, y): z for x, y, z in self.store.db.execute("SELECT x, y, z FROM stood")}
        self.dirty_stood: set[tuple[int, int]] = set()

    def stands(self, x: int, y: int) -> int:
        """The height the tile's block stands at (what a hand reaches, what stops a body): the ground it was on when a
        cell opened under it, while that ground is there; else the tile's lowest ground."""
        z = self.stood.get((x, y)) if self.stood else None
        return z if z is not None and z in self.surfaces(x, y) else self.level(x, y)

    def stand_at(self, x: int, y: int, z: int | None):
        """The tile's block stands at z (None, or the lowest ground, or no ground there any more: nothing to keep)."""
        if z is not None and (z == self.level(x, y) or z not in self.surfaces(x, y)):
            z = None
        if self.stood.get((x, y)) != z:
            if z is None:
                del self.stood[(x, y)]
            else:
                self.stood[(x, y)] = z
            self.dirty_stood.add((x, y))

    def set_cell(self, x: int, y: int, z: int, solid: bool):
        """Fill or empty one cell (never the bottom one). What stands on the tile stays at its height."""
        if LOW < z <= HIGH:
            c = self.chunk(x >> 5, y >> 5)
            i = (y & 31) * CHUNK + (x & 31)
            at = self.stands(x, y) if c.block[i] else None
            c.cols[i] = c.cols[i] | 1 << (z - LOW) if solid else c.cols[i] & ~(1 << (z - LOW))
            c.dirty = True
            if at is not None:
                self.stand_at(x, y, at)
            self.water and self.water.cell_changed(x, y, z, solid)

    def flush_stood(self):
        for pos in self.dirty_stood:
            if pos in self.stood:
                self.store.db.execute("INSERT OR REPLACE INTO stood VALUES(?,?,?)", (*pos, self.stood[pos]))
            else:
                self.store.db.execute("DELETE FROM stood WHERE x=? AND y=?", pos)
        self.dirty_stood.clear()
