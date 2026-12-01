"""The rules a screen has to know, said once: one table made from the server's own constants.

A screen offers what the world will accept ("Fill with dirt", "(slow)", "That won't burn") and walks ahead of it, so
it needs the world's tables. They were typed again in the client, about thirty of them, and four had drifted. Now
`rules_table()` is the only place they are put together, and it goes two ways from here:
  - in the spectator's `hello` (server.py; the demo in a tab runs this same server: browser.py);
  - written out as web/js/rules.js (`uv run python -m nexel_worlds.rules`), because the first screen draws its island
    before any server has answered (in the demo, seconds before Python has even come). A test keeps that file equal
    to this table (tests/test_rules.py), and no table may be typed in the client again.
The client fills its own tables from it (web/js/vocab.js setRules)."""

import json
from pathlib import Path

from . import tiles as T
from .cells import HIGH, LOW, SEA
from .death_lines import LINES as DEATH_LINES
from .chunks import EARTH, STONE_FROM
from .floors import KINDS
from .landblocks import LAND_BLOCKS
from .sim import constants as C
from .sim.climbing import CLIMB, RISE, STAIRS
from .sim.durability import LIFE
from .sim.entities import CREATURES
from .sim import observe as O
from .sim.specs import LEGEND
from .sim.leaping import LEAP_G, LEAP_TOP
from .sim.persistence import WALLS
from .sim.progress import LEVEL
from .sim.waters import SWIM_DEEP
from .sim.storeys import RESTS_ON, STOREY, UPSTAIRS
from .sim.wear import SLOTS
from .sim.wild import BITE_HIGH
from .works import FUEL, WORKERS, WORKS


FILE = Path(__file__).parent / "web" / "js" / "rules.js"
# what only an agent reads, to make its view from the stream (#624, nexel-agent rl/stream.py): a screen draws without them
FOR_AGENTS = ("view", "lead", "legend", "chars", "height_chars", "ores_seen", "stairs")


def char(name: str) -> str:
    return T.GROUNDS[T.G[name]].char if name in T.G else T.BLOCKS[T.B[name]].char


def _said(**kw) -> dict:
    """Only what is so: a tile that is not solid says nothing about it."""
    return {k: v for k, v in kw.items() if v}


def rules_table() -> dict:
    tiles = {g.char: _said(name=g.name, ground=True, walk=g.walkable, liquid=g.liquid, burns=g.flammable, depth=T.DEPTH.get(g.name))
             for g in T.GROUNDS}
    tiles.update({b.char: _said(name=b.name, solid=b.solid, burns=b.flammable, tool=b.tool, needs=b.needs_tool, quick=b.quick,
                                foot=T.FOOTPRINT.get(b.name), upstairs=b.name in UPSTAIRS, holds=b.name in RESTS_ON)
                  for b in T.BLOCKS[1:]})
    sown = {item: "".join(sorted(char(g) for g in T.SEED_GROUNDS)) for item, block in T.PLACEABLE.items() if block == "sprout"}
    return {
        "tiles": tiles,
        # what an item in hand becomes: a thing on the tile (its char), a block built over it (its kind: floors.py),
        # a seed in tilled soil, or the ground itself (ground -> the ground it makes)
        "place": {**{item: char(block) for item, block in T.PLACEABLE.items() if item not in sown},
                  **{k: k for k in KINDS if k not in T.FILLERS}},
        "sown": sown,
        "fills": {item: {char(g): char(to) for g, to in fill.items()} for item, fill in T.FILLERS.items()},
        "picked": {char(full): char(bare) for full, (bare, _) in T.PICKED.items()},     # (a plant picked: what is left of it, until it grows back)
        "land_blocks": list(LAND_BLOCKS),
        "renamed": dict(WALLS),     # (an item of before and what it is now: a bar slot saved under the old name keeps its place, ui.js slotOrder, #460)
        "food": T.FOOD, "feed": T.FEED, "weapons": T.WEAPONS, "tools": {k: list(v) for k, v in T.TOOLS.items()}, "crops": T.CROPS,
        "wear": T.WEAR, "slots": list(SLOTS), "life": LIFE,
        "hp_max": C.HP_MAX, "food_max": C.FOOD_MAX, "sprint_food": C.SPRINT_FOOD, "can_size": C.CAN_SIZE,
        "pace": C.PACE, "swim_pace": C.SWIM_PACE, "eat_pace": C.EAT_PACE, "flee_stride": C.FLEE_STRIDE, "spring_s": C.SPRING_S,
        "aside": list(C.ASIDE), "meanwhile": list(C.MEANWHILE),
        "low": LOW, "high": HIGH, "sea": SEA, "storey": STOREY, "day_ticks": C.DAY_TICKS,
        "stone": {"from": STONE_FROM, "earth": EARTH},     # (what the land is made of: chunks.py, world.py made_of; web/js cells.js stoneAt)
        "climb": {"max": CLIMB, "rise": list(RISE), "s": C.CLIMB_S},
        "reach": T.REACH, "long": T.LONG, "wide": {k: v["wide"] for k, v in CREATURES.items() if "wide" in v}, "layer": C.LAYER,
        "leap": {"g": LEAP_G, "top": LEAP_TOP}, "fall_safe": C.FALL_SAFE, "fall_hp": C.FALL_HP, "swim_deep": SWIM_DEEP, "bite_high": BITE_HIGH,
        "level": list(LEVEL),
        "death_lines": DEATH_LINES,     # (a death's line, the server's pick: death_lines.py; the page fills it in, death.js)
        # what works over time, and what burns under it (works.py; a screen's window: web/js/works.js)
        "works": {kind: {k: {"n": w.n, "out": w.out, "s": w.s} for k, w in t.items()} for kind, t in WORKS.items()}, "fuel": FUEL, "workers": WORKERS,
        "recipes": {k: {"inputs": r.inputs, "output": r.output, "station": r.station} for k, r in T.RECIPES.items()},
        # what an agent's view is made with (sim/observe.py), so that it can be made from the stream with no number typed
        # again (#624): how far it sees, what is accepted past a screen's offer, the grid's chars (you, items, running water,
        # each creature's), the heights its chars tell apart, the ore it is told of round it, the legend
        "view": C.VIEW_R, "lead": T.LEAD, "legend": LEGEND,
        "chars": {"you": O.YOU, "items": O.ITEMS, "water": O.WATER, "agent": O.AGENT, "bodies": {k: v["char"] for k, v in CREATURES.items()}},
        "height_chars": {"low": O.LOW, "high": O.HIGH}, "ores_seen": O.ORES_SEEN,
        "stairs": STAIRS,     # (the kind of a built cell that is a flight of stairs: observe's built leaves it out, built_low)
    }


def rules_js() -> str:
    return ("// The world's rules, as the server has them. Written by `uv run python -m nexel_worlds.rules` from rules.py: do not\n"
            "// edit it by hand (tests/test_rules.py keeps it equal). The server's hello says the same table again (vocab.js).\n"
            "const RULES = " + json.dumps(rules_table(), separators=(",", ":"), sort_keys=True) + ";\n")


if __name__ == "__main__":
    FILE.write_text(rules_js())
    print(f"wrote {FILE} ({FILE.stat().st_size} bytes)")
