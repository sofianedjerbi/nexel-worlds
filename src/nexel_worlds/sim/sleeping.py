"""Sleeping (#502). You lie down in a bed at night and stay there until the night is over or you get up (anything
else you do: core.py interrupt). The night passes at once when enough of the players in the world lie in a bed:
more than the share the game rule `sleep_share` says (gamerules.py; a half by default, so one alone, both of two,
two of three). Until then who lies down waits, and every lying down says the count to everyone (the event `sleep`).

A bed is where you wake after dying whenever you use it, by day too. Sleeping heals nothing. You do not fall asleep
by day, with something that bites awake nearby, or in a bed someone lies in."""

import math
from functools import cached_property

from .. import tiles as T
from .constants import DAY_TICKS, cheb
from .entities import CREATURES, ActionError

PROWL_R = 8          # tiles: a creature that bites, awake, this near keeps you up


class Sleeping:
    @cached_property
    def lying(self) -> dict:
        """Who lies in a bed waiting for the morning: agent id -> the bed (x, y, z)."""
        return {}

    def sleepers(self) -> dict:
        """The count the players are told: how many lie in a bed, of how many in the world, and how many it takes."""
        up = [a for a in self.agents.values() if a.online]
        share = self.rules.get("sleep_share")
        return {"asleep": sum(a.id in self.lying for a in up), "players": len(up),
                "needed": min(len(up), math.floor(share * len(up) + 1e-9) + 1)}   # (more than the share; never more than everyone)

    def prowls(self, a) -> bool:
        return any("damage" in CREATURES[c.kind] and c.mode != "sleep" and cheb(a, c) <= PROWL_R and self.level(c, a)
                   for c in self.creatures.values())

    def pass_night(self):
        """Each tick: enough lie in a bed, and the clock goes to the night's end (forward: as admin_cmds.py time_)."""
        if not self.lying:
            return
        n = self.sleepers()
        if n["asleep"] and n["asleep"] >= n["needed"] and self.is_night():
            self.tick = (self.tick // DAY_TICKS + 1) * DAY_TICKS
            self.world.tick = self.tick
            self.emit("sleep", 0, 0, everywhere=True, what="passed", **n)

    def bed_of(self, x, y, z) -> tuple[int, int]:
        """The tile of the bed whose head is at (x, y, z), a part beside its foot (#542: a bed turned east or west, on
        the land or upstairs); else (x, y)."""
        if self.thing(x, y, z) == "part":
            hit = T.structure_at(lambda i, j: self.thing(i, j, z), x, y)
            if hit and hit[2] in T.BED_HEAD:
                return hit[0], hit[1]
        return x, y

    def bed_heads(self, block, x, y, z) -> list[tuple[int, int]]:
        """The cells built upstairs at height z that hold the head of the bed at (x, y, z) (none: no such bed)."""
        return [t for t in T.cells(block, x, y)[1:] if self.floors.get(*t, z) is not None and self.bed_of(*t, z) == (x, y)]

    def bed_at(self, a, args) -> tuple[int, int, int]:
        """The bed a sleep of `a` aimed by `args` lies in, (x, y, z), or ActionError: reached as target reaches it (a
        bed upstairs at its floor's height), on the ground there nearest you, else the land's own bed where it stands
        (up over a tunnel dug under it, #250), never one on a floor under you. The one choice, the sleep's and an
        agent's copy of the land's (stream_land.py, nexel-agent#278)."""
        x, y = self.target(a, args, at_floor=True)
        z = self.surface(a, x, y)                          # (a bed upstairs: on the floor nearest your own height)
        if self.floors.get(x, y, z) is None and self.thing(x, y, z) not in T.BED_BLOCKS | {"part"} and self.world.block(x, y) in T.BED_BLOCKS | {"part"}:   # (the land's own bed, where
            z = self.world.stands(x, y)                    #  target reached it: up where it stood over a tunnel dug under it,
            #                                                 not on the tunnel's floor, #250; never a bed on a floor under you)
        x, y = self.bed_of(x, y, z)                        # (a bed's head: its bed, #542)
        if self.thing(x, y, z) not in T.BED_BLOCKS:
            raise ActionError("no_bed", f"{args.get('dir')} is {self.describe(x, y)}, not a bed")
        return x, y, z

    def _tool_sleep(self, a, args):
        """Lie down in a bed nearby: you'll wake up there after dying. (It does not heal: #502.)"""
        x, y, z = self.bed_at(a, args)
        there = next((self.agents[i] for i, bed in self.lying.items() if bed == (x, y, z) and i != a.id), None)
        if there is not None:
            raise ActionError("bed_taken", f"{there.name} is in this bed", name=there.name)
        yield from self.wait(a, 1)
        a.spawn = [x, y, z] if self.floors.get(x, y, z) else [x, y]
        why = "day" if not self.is_night() else "prowl" if self.prowls(a) else None
        if why:
            return {"spawn": a.spawn, "slept": False, "why": why}
        self.lying[a.id] = (x, y, z)
        try:
            self.emit("sleep", x, y, everywhere=True, what="down", name=a.name, z=z, **self.sleepers())
            while self.is_night():
                yield
        finally:
            self.lying.pop(a.id, None)                         # (got up, died, left: out of the count)
            if self.is_night():
                self.emit("sleep", x, y, everywhere=True, what="up", name=a.name, z=z, **self.sleepers())
        return {"spawn": a.spawn, "slept": True}
