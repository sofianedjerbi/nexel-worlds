"""A furnace smelts and a campfire cooks, over time (#506; the table: works.py).

Each has three places, kept with its tile (world.meta, as a chest's things are): what goes `in` (one kind), the `fuel`
(one kind), what came `out` (one kind). While there is enough in, something burns or can be lit, and the out place
takes what is made, a work goes on: started at tick `at`, done `s` seconds later, whether or not anyone is near. A
piece of fuel is lit when a work starts with nothing burning; `burn` is how many works it still lasts, of `of`.

`store` puts a thing in the place that takes it (items.py); `take` takes what was made (or, named, a thing from any
place); `take` with `list` only looks. A furnace at work is the block `furnace_lit`. Broken, it leaves all it held."""

from functools import cached_property

from .. import tiles as T
from ..works import FUEL, WORKERS, WORKS
from .constants import TICK_HZ, sec
from .entities import ActionError

PLACES = ("in", "fuel", "out")


class Working:
    @cached_property
    def at_work(self) -> dict:
        """Where a work is going on -> the tick it is done (found again from the tiles' own notes after a restart)."""
        return {pos: m["at"] + sec(w.s) for pos, m in self.world.meta.items() if "at" in m and (w := self._work(pos, m))}

    def _work(self, pos, m):
        """The work the thing at `pos` would do with what is in it, or None."""
        table = WORKS.get(WORKERS.get(self.world.block(*pos)), {})
        return next((table[k] for k in m.get("in", {}) if k in table), None)

    def step_works(self):
        if self.at_work:
            for pos in [p for p, due in self.at_work.items() if due <= self.tick]:
                self.work_on(*pos)

    def work_on(self, x, y) -> dict:
        """Bring the thing at (x, y) up to now: every work done by this tick is done, the next one started. -> its note."""
        kind = WORKERS.get(self.world.block(x, y))
        if kind is None:
            self.at_work.pop((x, y), None)
            return {}
        m = {k: dict(v) if isinstance(v, dict) else v for k, v in self.world.meta.get((x, y), {}).items()}
        before, start, made = dict(m), self.tick, 0
        while True:
            item = next(iter(m.get("in", {})), None)
            w = WORKS[kind].get(item)
            fits = w and m["in"][item] >= w.n and all(k == w.out for k in m.get("out", {}))
            if not (fits and (m.get("burn", 0) > 0 or m.get("fuel") or "at" in m)):
                m.pop("at", None)
                break
            if "at" not in m:                              # a work starts: a piece is lit if nothing burns
                if m.get("burn", 0) <= 0:
                    f = next(iter(m["fuel"]))
                    self._less(m, "fuel", f, 1)
                    m["burn"] = m["of"] = FUEL[f]
                m["at"] = start
            if self.tick - m["at"] < sec(w.s):
                break
            start = m.pop("at") + sec(w.s)                 # done: the next one starts where this one ended
            m["burn"] -= 1
            self._less(m, "in", item, w.n)
            m.setdefault("out", {})[w.out] = m.get("out", {}).get(w.out, 0) + w.gives
            made += 1
        m = {k: v for k, v in m.items() if v or k == "at"}
        if m != before:
            self._keep_work(x, y, kind, m)
            if made:
                self.emit("works", x, y, works=self.works_said(x, y, m))
        return m

    @staticmethod
    def _less(m, place, item, n):
        m[place][item] -= n
        if m[place][item] <= 0:
            del m[place][item]

    def _keep_work(self, x, y, kind, m):
        """Write its note, and show it lit or cold."""
        if "at" in m:
            self.at_work[(x, y)] = m["at"] + sec(self._work((x, y), m).s)
        else:
            self.at_work.pop((x, y), None)
        want = ("furnace_lit" if "at" in m else "furnace") if kind == "furnace" else None
        if want and self.world.block(x, y) != want:
            self.set_tile(x, y, block=want, cause="work")   # (a block changed loses its note: written after)
        self.world.set_meta(x, y, m)

    def works_said(self, x, y, m=None) -> dict:
        """Its state, as a window shows it: the three places, the fuel burning (`burn` of `of` works left), and the
        work going on (`left` seconds of `takes`)."""
        m = self.world.meta.get((x, y), {}) if m is None else m
        w = self._work((x, y), m) if "at" in m else None
        return {"kind": WORKERS.get(self.world.block(x, y)), **{p: dict(m.get(p, {})) for p in PLACES}, "burn": m.get("burn", 0), "of": m.get("of", 0),
                "left": max(0, m["at"] + sec(w.s) - self.tick) / TICK_HZ if w else None, "takes": sec(w.s) / TICK_HZ if w else None}

    def work_store(self, a, x, y, item, n):
        """`n` of `item` from `a` into the place that takes it."""
        kind = WORKERS[self.world.block(x, y)]
        place = "in" if item in WORKS[kind] else "fuel" if item in FUEL else None
        if place is None:
            takes = ", ".join(WORKS[kind])
            raise ActionError("bad_item", f"a {kind} takes {takes}, and what burns ({', '.join(FUEL)})", kind=kind)
        m = self.work_on(x, y)
        other = next((k for k in m.get(place, {}) if k != item), None)
        if other:
            raise ActionError("place_taken", f"its {'fuel' if place == 'fuel' else 'first'} place holds {other}: take it out first", item=other)
        n = min(n, a.count(item))
        m = dict(m, **{place: self._merge(m.get(place, {}), {item: n})})
        a.add(item, -n)
        self.world.set_meta(x, y, m)
        self.work_on(x, y)
        self.emit("works", x, y, name=a.name, works=self.works_said(x, y))
        return {"works": self.works_said(x, y)}

    def work_take(self, a, x, y, args):
        m = self.work_on(x, y)
        if args.get("list"):
            return {"works": self.works_said(x, y)}
        item, took = args.get("item"), {}
        if not item:                                       # none named: all that was made
            took = dict(m.get("out", {}))
            m = {k: v for k, v in m.items() if k != "out"}
        else:
            place = next((p for p in reversed(PLACES) if item in m.get(p, {})), None)
            if place is None:
                raise ActionError("missing_item", f"it holds no {item}", item=item, have=0, where="works")
            n = min(self._n(args), m[place][item])
            m = dict(m, **{place: dict(m[place])})
            self._less(m, place, item, n)
            took = {item: n}
        for k, n in took.items():
            a.add(k, n)
        self.world.set_meta(x, y, {k: v for k, v in m.items() if v or k == "at"})
        self.work_on(x, y)                                 # (room made for what is made, or the ore taken from under a work)
        if took:
            self.emit("works", x, y, name=a.name, works=self.works_said(x, y))
        return {"works": self.works_said(x, y), "took": took}

    def work_left(self, x, y) -> dict:
        """All it holds (broken: building.py)."""
        m = self.world.meta.get((x, y), {})
        self.at_work.pop((x, y), None)
        out = {}
        for p in PLACES:
            out = self._merge(out, m.get(p, {}))
        return out


assert all(k in T.B for k in WORKERS), "works.py WORKERS names a block tiles.py has not"
