"""Static tile, item and recipe tables.

Setting: an endless archipelago of grassy islands. People wake up here with nothing; they chop,
dig, farm, build and fence, trade, steal and burn. There are no rules and no safe zones.
Durations (`hardness`, recipe `ticks`) are in tenths of a second.
"""

from dataclasses import dataclass, field
from .ores import ORE_OF, ORES, RENAMED, SWORDS, TOOL_HITS, TIER_TIME, TIERS, TOOLS, best_tool, tool_kind, tool_time  # noqa: F401  (tool tiers and the land's ores: ores.py)

DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}


@dataclass(frozen=True)
class Ground:
    name: str
    char: str
    walkable: bool = True
    flammable: bool = False
    diggable: bool = True  # bare-ground dig tills it
    liquid: bool = False


@dataclass(frozen=True)
class Block:
    name: str
    char: str
    solid: bool = True
    flammable: bool = False
    hardness: int = 0  # tenths of a second to dig by hand; 0 = cannot be dug
    drops: dict = field(default_factory=dict)
    tool: str | None = None  # tool that halves dig time
    needs_tool: str | None = None  # tool required to dig at all
    wall: bool = False  # counts as shelter

    @property
    def quick(self) -> bool:
        """Picked or plucked in passing: it takes no time (sim/building.py), and a screen does it on the run."""
        return self.name in PICKED or (not self.tool and 0 < self.hardness <= 3)


GROUNDS = [
    Ground("water", "~", walkable=False, diggable=False, liquid=True),
    Ground("bridge", ":"),
    Ground("grass", ".", flammable=True),
    Ground("dirt", ","),
    Ground("tilled", "o"),
    Ground("cobble", "_", diggable=False),
    Ground("ash", "'"),
    Ground("deep_water", "=", walkable=False, diggable=False, liquid=True),
    Ground("wet_tilled", "u"),  # watered soil: crops grow twice as fast; dries when the crop grows (a stage: sim/constants.py CROP_STAGE)
    Ground("floor", "n", diggable=False),  # wooden floor laid from planks
    Ground("cave_floor", "-", diggable=False),  # underground (layers.py)
    Ground("mid_water", "(", walkable=False, diggable=False, liquid=True),   # between shallow and deep
    Ground("abyss", ")", walkable=False, diggable=False, liquid=True),       # the deepest water
]
G = {g.name: i for i, g in enumerate(GROUNDS)}

BLOCKS = [
    Block("none", " ", solid=False),
    Block("tree", "T", flammable=True, hardness=12, drops={"wood": 3}, tool="axe", wall=True),
    Block("berry_bush", "b", flammable=True, hardness=3, drops={"berries": 2, "seed": 1}),   # picking leaves it bare
    Block("rock", "M", hardness=18, drops={"stone": 2}, tool="pickaxe", wall=True),
    Block("ore", "*", hardness=24, drops={"iron_ore": 1, "stone": 1}, needs_tool="pickaxe", wall=True),   # retired: none is made, an old one is a rock again (world.py _tidy); ore is in the land's stone (ores.py)
    Block("thicket", "H", flammable=True, hardness=5, drops={"fiber": 2}, tool="axe", wall=True),
    Block("mushroom", "Q", solid=False, hardness=2, drops={"mushroom": 1}),
    Block("fence", "#", flammable=True, hardness=8, drops={"fence": 1}, tool="axe", wall=True),
    Block("stone_wall", "%", hardness=30, drops={"stone_block": 2}, tool="pickaxe", wall=True),   # retired: none is made, a saved one is two blocks of stone (sim/persistence.py walls_to_blocks, #457)
    Block("door", "+", solid=False, flammable=True, hardness=8, drops={"door": 1}, tool="axe", wall=True),
    Block("campfire", "^", hardness=4, drops={"stone": 1}),
    Block("workbench", "&", flammable=True, hardness=8, drops={"workbench": 1}, tool="axe", wall=True),
    Block("furnace", "8", hardness=14, drops={"furnace": 1}, tool="pickaxe", wall=True),        # smelts ore over time (works.py, sim/working.py)
    Block("furnace_lit", "9", hardness=14, drops={"furnace": 1}, tool="pickaxe", wall=True),    # ...at work: it lights the room
    Block("sign", "?", solid=False, flammable=True, hardness=3, drops={"sign": 1}),
    Block("flag", "!", solid=False, flammable=True, hardness=3, drops={"flag": 1}),
    Block("fire", "x", solid=False),
    Block("crop", "\"", solid=False, flammable=True, hardness=2, drops={"seed": 1}),
    Block("ripe_crop", "w", solid=False, flammable=True, hardness=2, drops={"wheat": 3, "seed": 2}),
    Block("stump", "t", hardness=8, drops={"wood": 1}, tool="axe"),   # what a felled tree leaves; a tree regrows from it
    Block("chest", "C", flammable=True, hardness=8, drops={"chest": 1}, tool="axe", wall=True),
    # appended (block ids are stored in saved chunks, so new blocks go at the end)
    Block("fruit_tree", "F", flammable=True, hardness=5, drops={"fruit": 3}, wall=True),  # picking: fruit regrows
    Block("sprout", ";", solid=False, flammable=True, hardness=2, drops={"seed": 1}),
    Block("flower", "f", solid=False, flammable=True, hardness=1, drops={"flower": 1}),
    Block("bed", "B", flammable=True, hardness=8, drops={"bed": 1}, tool="axe", wall=True),
    Block("chair", "h", flammable=True, hardness=4, drops={"chair": 1}, tool="axe"),
    Block("table", "L", flammable=True, hardness=6, drops={"table": 1}, tool="axe", wall=True),
    Block("plant", "p", hardness=3, drops={"plant": 1}),
    Block("clock", "K", flammable=True, hardness=4, drops={"clock": 1}, tool="axe", wall=True),
    Block("rug", "r", solid=False, flammable=True, hardness=3, drops={"rug": 1}),
    Block("gate", "g", solid=False, flammable=True, hardness=8, drops={"gate": 1}, tool="axe", wall=True),
    Block("wood_wall", "W", flammable=True, hardness=10, drops={"plank": 2}, tool="axe", wall=True),   # retired, as the stone wall: two blocks of planks
    Block("boat", "V", solid=False, flammable=True, hardness=6, drops={"boat": 1}, tool="axe"),  # moored on water
    Block("mailbox", "X", flammable=True, hardness=6, drops={"mailbox": 1}, tool="axe"),
    # structures bigger than one tile: the block sits on the bottom-left tile, the rest of the footprint is "part"
    Block("well", "Y", hardness=20, drops={"well": 1}, tool="pickaxe"),            # fills watering cans
    Block("coop", "J", flammable=True, hardness=12, drops={"coop": 1}, tool="axe"),  # chickens nearby lay here
    Block("picnic_blanket", "m", solid=False, flammable=True, hardness=3, drops={"picnic_blanket": 1}),
    Block("basket", "q", flammable=True, hardness=3, drops={"basket": 1}),            # a small chest
    Block("part", "Z"),                       # solid rest of a structure's footprint
    Block("flat_part", "z", solid=False),     # walkable rest of a flat structure (blanket)
    Block("trough", "e", flammable=True, hardness=6, drops={"trough": 1}, tool="axe"),  # feeds animals nearby
    Block("hay_bale", "y", flammable=True, hardness=3, drops={"hay": 1}),
    Block("bare_bush", "v", flammable=True, hardness=4, drops={"fiber": 2}),            # picked: berries grow back
    Block("bare_fruit_tree", "U", flammable=True, hardness=12, drops={"wood": 3}, tool="axe", wall=True),  # picked
    Block("cave_wall", "R", hardness=14, drops={"stone": 1}, tool="pickaxe", wall=True),   # underground rock
    Block("hole", "O", solid=False),          # dug down through the ground: walk onto it, you drop to the level below
    Block("ladder", "l", solid=False, flammable=True, hardness=4, drops={"ladder": 1}, tool="axe"),   # against something taller: up it (sim/climbing.py)
    # a torch: a light like the campfire's (sim/wild.py LIGHT), on the floor or hung on the wall beside its tile
    Block("torch", "|", solid=False, flammable=True, hardness=2, drops={"torch": 1}),
    Block("torch_n", "{", solid=False, flammable=True, hardness=2, drops={"torch": 1}),
    Block("torch_e", "]", solid=False, flammable=True, hardness=2, drops={"torch": 1}),
    Block("torch_s", "}", solid=False, flammable=True, hardness=2, drops={"torch": 1}),
    Block("torch_w", "[", solid=False, flammable=True, hardness=2, drops={"torch": 1}),
    # a bed with its head to the east, the south, the west ("bed" is the one with its head to the north: BEDS)
    Block("bed_e", "3", flammable=True, hardness=8, drops={"bed": 1}, tool="axe", wall=True),
    Block("bed_s", "5", flammable=True, hardness=8, drops={"bed": 1}, tool="axe", wall=True),
    Block("bed_w", "7", flammable=True, hardness=8, drops={"bed": 1}, tool="axe", wall=True),
]
# A torch's block, by the side of its tile the wall it hangs on is (None: it stands on the floor). What it hangs on:
# a block somebody put (sim/building.py put_at; there are no wall pieces, #457)
TORCHES = {None: "torch", **{d: "torch_" + d.lower() for d in DIRS}}
# A bed's block, by the way its head points (#502: "a bed works in all 4 directions"). Its block is on its foot's tile
BEDS = {"N": "bed", "E": "bed_e", "S": "bed_s", "W": "bed_w"}
BED_BLOCKS = frozenset(BEDS.values())
# A bed turned east or west lies on two tiles (#542): its foot's, where its block is, and its head's beside it, a part as
# a structure's (its picture is two tiles wide: web/js/sprites.js BED_AT). Turned north or south it is on its one tile.
BED_HEAD = {"bed_e": (1, 0), "bed_w": (-1, 0)}


def bed_block(face, dx: int = 0, dy: int = 0) -> str | None:
    """The bed set down with its head to `face` (N, E, S or W); with none said, away from who sets it down, (dx, dy)
    tiles from them (the longer way of the two; north when they stand on it). None: `face` is no way."""
    if face is None:
        face = ("E" if dx > 0 else "W") if abs(dx) > abs(dy) else "S" if dy > 0 else "N"
    return BEDS.get(str(face).upper())

# Picking these leaves them bare (block, seconds until the fruit is back); digging the bare one removes it.
PICKED = {"berry_bush": ("bare_bush", 180), "fruit_tree": ("bare_fruit_tree", 240)}
REGROWN = {bare: full for full, (bare, _) in PICKED.items()}

# Crop species: which plant a sprout becomes is a pure function of its tile, shared with the web client
# (index.html cropSpecies) so both agree without sending extra state.
CROPS = ["wheat", "pumpkin", "cauliflower", "lettuce", "eggplant", "carrot"]


def crop_species(x: int, y: int) -> str:
    h = (((x * 73856093) & 0xFFFFFFFF) ^ ((y * 19349663) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return CROPS[h % len(CROPS)]


# a seed for each crop: what is planted is what grows (the owner, 2026-11-29: nexel-worlds#507). "seed" is wheat's:
# the one seed of older saves. A crop planted before seeds had a kind keeps its tile's (crop_species).
SEEDS = {"seed": "wheat", **{f"{c}_seed": c for c in CROPS[1:]}}
SEED_OF = {c: s for s, c in SEEDS.items()}
TILL_SEED = .25                 # tilling grass turns up a seed, one time in four: a field can be started anywhere
B = {b.name: i for i, b in enumerate(BLOCKS)}

# Multi-tile structures: (width, height). The block itself is stored on the bottom-left tile, the rest of the
# footprint holds parts. The web client (vocab.js footprint) uses the same placement rule.
FOOTPRINT = {"well": (2, 2), "coop": (2, 2), "picnic_blanket": (3, 2)}


def cells(block: str, x: int, y: int) -> list[tuple[int, int]]:
    """The tiles a thing whose block is on (x, y) covers, that one first: a structure's footprint, a bed's two tiles
    (BED_HEAD), else that one alone."""
    if block in BED_HEAD:
        dx, dy = BED_HEAD[block]
        return [(x, y), (x + dx, y + dy)]
    w, h = FOOTPRINT.get(block, (1, 1))
    return [(x + i, y - j) for j in range(h) for i in range(w)]


def span(block: str) -> tuple[int, int]:
    """How many tiles wide and deep a thing of more than one tile is (FOOTPRINT, BED_HEAD)."""
    return FOOTPRINT.get(block, (2, 1))


def footprint(block: str, x: int, y: int, px: int | None = None, py: int | None = None):
    """Tiles a structure placed at target (x, y) covers: ((anchor x, anchor y), tiles).

    It covers the target and extends away from the placer at (px, py) when they stand right next to it
    (north of it: it grows south; west/east of it: it grows the other way); otherwise it is centred on the
    target column and grows north (the target is its front row). A bed: its foot on the target, its head the way it
    points (BED_HEAD)."""
    if block in BED_HEAD:
        return (x, y), cells(block, x, y)
    w, h = FOOTPRINT[block]
    x0 = x - (w - 1) // 2
    if (px, py) == (x - 1, y):
        x0 = x
    elif (px, py) == (x + 1, y):
        x0 = x - w + 1
    bottom = y + h - 1 if (px, py) == (x, y - 1) else y
    return (x0, bottom), [(x0 + i, bottom - j) for j in range(h) for i in range(w)]


def structure_at(block_at, x: int, y: int):
    """The (anchor x, anchor y, block name) of the structure covering a part tile, or None."""
    for name, (w, h) in FOOTPRINT.items():
        for i in range(w):
            for j in range(h):
                if block_at(x - i, y + j) == name:
                    return x - i, y + j, name
    for name, (dx, dy) in BED_HEAD.items():
        if block_at(x - dx, y - dy) == name:
            return x - dx, y - dy, name
    return None

# items that place as a block (item name -> block name)
PLACEABLE = {
    "fence": "fence",
    "door": "door",
    "campfire": "campfire",
    "workbench": "workbench",
    "furnace": "furnace",
    "sign": "sign",
    "flag": "flag",
    **{s: "sprout" for s in SEEDS},
    "chest": "chest",
    "flower": "flower",
    "well": "well", "coop": "coop", "picnic_blanket": "picnic_blanket", "basket": "basket", "trough": "trough", "hay": "hay_bale",
    "boat": "boat", "mailbox": "mailbox", "bed": "bed", "chair": "chair", "table": "table", "plant": "plant", "clock": "clock", "rug": "rug", "gate": "gate", "ladder": "ladder", "torch": "torch",
}
# Items laid into the ground: item -> {ground it can go on: resulting ground}. One item, one obvious result
# per surface; raw materials (wood, stone, fiber, ore) are never placeable themselves.
LAND = ("grass", "dirt", "ash")
FILLERS = {
    "dirt": {"tilled": "dirt", "wet_tilled": "dirt", "water": "dirt", "mid_water": "water", "deep_water": "mid_water", "abyss": "deep_water"},
    "path": {g: "cobble" for g in LAND},
    "plank": {"water": "bridge", **{g: "floor" for g in LAND}},
}
FILLERS["stone_block"] = FILLERS["dirt"]      # a block of the land, earth or stone: it fills as it raises (sim/storeys.py, landblocks.py)
SEED_GROUNDS = {"tilled", "wet_tilled"}  # seeds only take on tilled soil

# food points each food gives back (20 is the bar full: a piece on it is 2): snacks are a piece or so, a cooked meal
# near half the bar. And how much of it also goes in reserve (saturation: twice the points times this): little for
# what is picked and eaten raw, more for what is grown, most for what is cooked
FOOD = {"wheat": 1, "berries": 2, "mushroom": 2, "lettuce": 3, "meat": 3, "egg": 3, "fruit": 4, "carrot": 4,
        "milk": 4, "cauliflower": 5, "eggplant": 5, "pumpkin": 6, "cooked_meat": 8, "bread": 10}
# the dishes (#507): each gives more than what it is made of eaten as it is; the burger is the bar whole (#588: it took the place of the roast with carrots)
DISHES = {"roast_eggplant": 8, "carrot_soup": 11, "salad": 11, "cauliflower_soup": 13, "skewers": 13, "meat_pie": 15, "pumpkin_pie": 16,
          "stew": 18, "burger": 20}
FOOD.update(DISHES)
PLAIN, RICH = 0.3, {"carrot": 0.6, "cauliflower": 0.6, "eggplant": 0.6, "pumpkin": 0.6, "bread": 0.6, "cooked_meat": 0.8,
                    **{k: 0.6 if k == "salad" else 0.8 for k in DISHES}}

# what animals eat: food that grows (not eggs, meat or milk), and hay (one bale feeds three times from a trough)
FEED = {**{k: 1 for k in FOOD if k not in ("egg", "meat", "cooked_meat", "milk", "pumpkin_pie", "stew", "skewers", "meat_pie", "burger")}, "hay": 3}   # (nor a dish with meat or an egg in it)

# What a blow takes, in half hearts, from a person or a creature alike ("heart and demi heart should be the universal
# health unit... default player hit damage should be 0.5 not 5 hearts"): bare hands half a heart, an iron sword three.
# (They were 5 to 30 on a scale of the creatures' own, shown as "-5" over a cow.)
WEAPONS = {**SWORDS, "spear": 4, **TOOL_HITS}     # (a sword, an axe or a pickaxe hits harder a tier up: ores.py)
FIST_DAMAGE = 1
# What a body reaches, in tiles: a circle round it with height counted, a layer half a tile (sim/bodies.py near; on a
# screen: web/js/intent.js reaches). The one table, for the world's checks and a screen's offers (rules.py). use: dig,
# pick, place, use a thing; melee: a blow (a LONG weapon reaches further, and a wide creature is nearer by its width:
# sim/entities.py); station: a workbench or a fire to craft at; magnet: what lies on the ground comes to you.
REACH = {"use": 2, "melee": 2, "give": 2, "animal": 2, "station": 2, "magnet": 1}
LONG = {"spear": 1}
LEAD = 1    # what you do is accepted this much further than a screen offers it: a walking player's screen is up to a tile ahead of the world
# Digging time: a block's hardness (tenths of a second) is the time with its tool in hand; without it, wooden
# things (axe) take 4x as long and stone things (pickaxe) 6x. Soft things (no tool) are quick by hand.
BY_HAND = {"axe": 4, "pickaxe": 6}
TILL_TOOL = "hoe"   # tilling ground needs a hoe in hand


# Water has a bottom: how many layers under the surface it lies. You swim on top whatever the depth; digging the
# bottom takes it a layer down, dirt brings it back up (FILLERS). Nothing flows: water stays where it is.
DEPTH = {"water": 1, "mid_water": 2, "deep_water": 3, "abyss": 4}
DEEPER = {"water": "mid_water", "mid_water": "deep_water", "deep_water": "abyss"}

RACES = ("cat", "bunny", "bear", "frog", "duck")     # who a player can be (looks only; drawn by web/js/races.js)

# Clothes and armor (sim/wear.py): the pieces, their slots, armor and recipes are in wearables.py.
from .recipes import RECIPES, STATIONS, Recipe, can_craft  # noqa: E402,F401  (the recipes: recipes.py)
from .wearables import ARMOR, WEAR, WEAR_RECIPES  # noqa: E402,F401

RECIPES.update({name: Recipe(name, inputs, {name: 1}, 6, "workbench") for name, inputs in WEAR_RECIPES.items()})
