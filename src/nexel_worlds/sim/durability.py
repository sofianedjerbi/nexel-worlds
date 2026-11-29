"""Tools and armour wear out (#505): each has a life, each use takes from it, and at the end it breaks.

A tool's life is counted in uses: a block dug or a tree felled with it, a tile tilled, a blow landed. A piece of
armour's is counted in the half hearts it turned: it wears by the share of each blow it took on itself. Generous
("shouldn't break too much"): a stone pickaxe digs 300 cells, a titanium one 1200 (TOOL_LIFE).

What is kept is `Agent.used`: item -> how much of the one in use is gone (nothing kept: new). One of a kind is worn
at a time: the others of the stack are new, and the next starts when this one breaks. It stays its owner's: a worn
axe dropped and picked up again, or put in a chest and taken back, is as worn as it was.
"""

from ..tiles import ARMOR, TIERS, TILL_TOOL, TOOLS, WEAPONS, tool_kind
from ..wearables import SETS
from .entities import Agent

TOOL_LIFE = (150, 300, 450, 600, 1200)           # uses, by tier: wood, stone, copper, iron, titanium (ores.py TIERS)
ARMOR_LIFE = {"leather": 30, "copper": 50, "gold": 50, "iron": 80, "titanium": 150}     # half hearts turned, a piece
LIFE = {
    **{t: TOOL_LIFE[i] for t, (_, i) in TOOLS.items()},
    **{f"{t}_sword": TOOL_LIFE[i] for i, t in enumerate(TIERS)}, TILL_TOOL: TOOL_LIFE[1], "spear": TOOL_LIFE[1],
    **{piece: ARMOR_LIFE[t] for t, pieces in SETS.items() for piece in pieces.values()},
    **{k: ARMOR_LIFE["titanium"] for k in ARMOR if k.startswith("moss")},
}
assert set(ARMOR) <= set(LIFE) and set(WEAPONS) <= set(LIFE), "every weapon and every piece of armour has a life"


class Durability:
    """Simulation mixin: what a use takes from a tool, and its breaking."""

    def use(self, a: Agent, item: str | None, n: float = 1) -> bool:
        """`a` used `item` (in the hand, or worn): `n` of its life is gone. At its end it breaks: it leaves the pack
        (or the body), and an event says so. -> it broke. (No life: not a thing that wears; nothing happens.)"""
        if item not in LIFE or n <= 0:
            return False
        a.used[item] = round(a.used.get(item, 0) + n, 3)
        if a.used[item] < LIFE[item]:
            return False
        del a.used[item]
        slot = next((s for s, worn in a.worn.items() if worn == item), None)
        if slot is not None:
            del a.worn[slot]
            self.emit("wear", a.x, a.y, name=a.name, item=None, slot=slot)
        elif a.count(item):
            a.add(item, -1)
        self.emit("broke", a.x, a.y, name=a.name, item=item, **({"slot": slot} if slot is not None else {}))
        return True

    def worked(self, a: Agent, tool: str | None, block):
        """A thing built on a block is taken down: the work tires, and wears the tool when it is the thing's own."""
        self.tire(a, "dig")
        if block.tool and tool_kind(tool) == block.tool:
            self.use(a, tool)
