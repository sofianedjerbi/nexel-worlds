"""What works over time (#506): a furnace smelts, a campfire cooks. One table for the world (sim/working.py) and for
a screen's window (rules.py -> web/js/works.js).

A work takes `n` of a thing and gives `out` (`gives` of it) after `s` seconds of the world's clock, while something
burns under it. What burns lasts a number of works (FUEL): coal several, wood one."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Work:
    n: int          # how many of the thing one work takes
    out: str        # what it makes
    gives: int      # how many
    s: float        # seconds of the world's clock


WORKS = {
    "furnace": {
        "copper_ore": Work(1, "copper_ingot", 1, 5),
        "iron_ore": Work(1, "iron_ingot", 1, 6),
        "gold_ore": Work(1, "gold_ingot", 1, 6),       # (coins are struck from the ingot at a workbench: recipes.py)
        "titanium_ore": Work(2, "titanium_ingot", 1, 9),
    },
    "campfire": {
        "meat": Work(1, "cooked_meat", 1, 4),
        "wheat": Work(3, "bread", 1, 4),
        # the dishes of one crop (#507; those of several things are recipes made at a campfire: recipes.py)
        "carrot": Work(2, "carrot_soup", 1, 4),
        "cauliflower": Work(2, "cauliflower_soup", 1, 4),
        "eggplant": Work(1, "roast_eggplant", 1, 4),
    },
}
FUEL = {"coal": 4, "wood": 1}                              # works a piece of it lasts
# the blocks that work, and which table is theirs (a furnace at work is another block: lit, it lights the room)
WORKERS = {"furnace": "furnace", "furnace_lit": "furnace", "campfire": "campfire"}
