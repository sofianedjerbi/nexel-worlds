"""The agent API's tool specs and the observation legend."""

from ..tiles import BLOCKS, GROUNDS
from .constants import SAY_R, SHOUT_R

BODIES = {     # who and what moves, in the grid: one letter each, none a tile's (tests/test_torch.py)
    "@": "you", "P": "person", "c": "chicken (food)", "k": "cow (food)", "`": "sheep (wool: shear it)",     # (the letters are all taken: specs LEGEND)
    "D": "tusker (a boar: charges in a straight line, step aside)", "I": "pincer (a shore crab: snaps if you stand next to it)",
    "S": "strawman (a scarecrow: walks toward you at night, fears firelight)",
    "i": "wisp (a light at night: harmless, it leads you on)",
    "j": "gustling (a little whirlwind by day: snatches what is in your hand and runs; hit it while it spins up)",
    "N": "grumblestump (a stump that walks at night: when its arms go up, get two tiles away)",
    "d": "snapbloom (a flower that bites: when it rears back, step aside)",
    ">": "skeleton (at night: when its jaw drops and its skull rattles, step back; it swipes)",
    "<": "redknee (a tarantula at night: when it rears up, step off your tile; its pounce pins you in silk)",
    "a": "hob (a walking hearth: an ally; it burns wild creatures that come close to it)", "E": "wyrm (a sea serpent in deep water: keep off its line)",
    "G": "Old Mossback (a giant tortoise, three tiles wide, asleep until hit: back off when it rises, step aside when its head pulls in)",
    "s": "sporeling (a small walking mushroom: one hit kills it)",
    "A": "Nyxwing (a dragon of the night sky, three tiles wide, always flying: get out of its line when its jaws glow, find the gaps in its rings of stars, run from its shadow, get far when its tail coils)",
}
LEGEND = {
    **BODIES,
    "$": "items on ground",
    **{g.char: g.name for g in GROUNDS},
    **{b.char: b.name for b in BLOCKS if b.name != "none"},
}

DIR_ARG = {"dir": "N|E|S|W"}

TOOL_SPECS = {
    "step": {"args": {**DIR_ARG, "run": "bool (optional, sprint: 2x speed)"}, "desc": "move one tile on the level or down (a step one layer up stops you: jump)"},
    "jump": {"args": {"dir": "N|E|S|W (optional)"}, "desc": "jump up onto the step one layer higher that way (the cell over it, and over your head, must be empty); with no dir or on the level, a hop where you stand"},
    "leap": {"args": {"path": "[[x, y], ...]", "land": "int", "n": "int"}, "desc": "(a player's screen) the tiles a jump through the air went over and the height it landed at"},
    "walk": {"args": {**DIR_ARG, "run": "bool (optional)"}, "desc": "keep walking in a direction until blocked or stopped (a step up blocks it: jump)"},
    "stop": {"args": {}, "desc": "stop the current action"},   # (a player's screen also says walk's `from`, stop's `at`: Movement.follow)
    "move_to": {"args": {"x": "int", "y": "int", "run": "bool (optional)", "z": "int (optional): a height there, a floor built over a room"}, "desc": "walk to absolute tile (pathfinding, <=64 tiles)"},
    "dig_down": {"args": {"with": "a pickaxe of any tier: wood_pickaxe, pickaxe (stone), iron_pickaxe, titanium_pickaxe"}, "desc": "dig down where you stand (by hand, or faster with a pickaxe in hand). The block "
                 "under your feet goes into your pack (a block of the land: dirt, or stone_block) and you come down with it, on a hill or into a pit below sea level (down to "
                 "-512); over a hollow you fall in (a fall of more than 3 layers hurts: 5 hp a layer). You can jump "
                 "onto ground one layer higher (jump); higher than that is a wall: dig toward it with a pickaxe to take out "
                 "the block in front of you (a tunnel). Caves are empty space under the hills (in_cave in your stats)"},
    "dig": {"args": {"dir": "N|E|S|W|up", "with": "tool in hand (optional: an axe or pickaxe of any tier, hoe; default bare hands)",
                     "z": "int (optional): the height of something built over the ground, or of the block of land to dig (in front of you: from your z to your z + 2)"},
            "desc": "dig the adjacent block (tree, rock, bush, wall...) or till the ground (needs a hoe); with z on bare ground, the ground there comes down a layer (a hole: faster with a pickaxe). "
                    "A block of the land you dig is that block in your pack, not a material: dirt (earth: the two layers at sea level) or stone_block (higher and deeper); "
                    "place puts it back as land; craft stone turns 1 stone_block into 2 stone, what tools and walls are made of. By hand, "
                    "wood takes 4x and stone 6x as long as with an axe / pickaxe. Tools come in tiers: wood (wood_axe, wood_pickaxe: no workbench), "
                    "stone (axe, pickaxe), iron (iron_axe, iron_pickaxe), titanium (titanium_axe, titanium_pickaxe); a higher tier digs faster. "
                    "The stone deep in the land holds ores in veins (observe lists the ore you can see: a cave wall, a hole's side): coal (2 to -80, any pickaxe), "
                    "copper (-2 to -100) and iron (-4 to -220) need a stone pickaxe, gold (-30 to -320) and titanium (-60 to -512) an iron one. "
                    "Smelt in a furnace (store the ore and coal or wood in it, take the ingot a few seconds later; a coal smelts 4): copper_ore -> copper_ingot (copper tools, sword and armour; wire), iron_ore -> iron_ingot "
                    "(iron's), titanium_ore x2 -> titanium_ingot (titanium's, the best), gold_ore -> gold_ingot (gold armour; 3 gold_coin, money, at a workbench). "
                    "Tools and swords go wood < stone < copper < iron < titanium; armour leather (hide) < copper < gold < iron < titanium. A built block in front of you (a step, "
                    "the floor you stand level with) comes back into your pack, what stands on it first. "
                    "Out of a hole, or up through the land, cut a step: dig dir=up (the block over your head, if there is one), dig the block in front at z = your z + 2 "
                    "(your head's height), then jump that way: you land on the block left under it. Again for each layer"},
    "place": {"args": {**DIR_ARG, "item": "str", "text": "str (what a sign or a flag says, optional)", "z": "int (optional): a height, to build over the ground",
                       "wall": "N|E|S|W (optional): a torch hangs on the wall on that side of the tile",
                       "face": "N|E|S|W (optional): the way a bed's head points (none: away from you; E or W: its head lies on the tile beside, which must be clear too)"},
              "desc": "place an item: furniture/walls/etc. as blocks; a block of the land (dirt, stone_block) fills holes or water, and on open ground raises it a layer (dug again it is the same block); path lays cobble, plank makes a bridge (water) or floor (land); "
                      "roof lays a roof block over that tile, a storey up (3 layers: it rests on a wall or door under it, or holds to a block beside it; you can stand on it; under a roof you are sheltered). "
                      "stairs put beside a place 2 to 7 layers higher lay the whole flight down from it (a stairs a step); a ladder goes against something taller and is climbed by walking into it (placed facing a wall 2 to 12 layers higher than you, it stands on your own tile against that wall). "
                      "With z, plank or roof is a block in that cell (on the block under it: a step; or a storey over a wall; or beside a block), and a wall, door, bed... stands on the block built at that height"},
    "unroof": {"args": {**DIR_ARG}, "desc": "take the block built over that tile (a roof, a floor) back into your pack"},
    "pick_up": {"args": {"item": "str (optional)"}, "desc": "pick up items on your tile"},
    "drop": {"args": {"item": "str", "n": "int", "dir": "N|E|S|W (optional)"}, "desc": "drop items on your tile; with dir, on the tile that way if you could walk there"},
    "craft": {"args": {"recipe": "str", "n": "int (optional)"}, "desc": "craft from the recipe book (materials into things; and a block into its material: stone = 1 stone_block)"},
    "attack": {"args": {"target": "entity id", "with": "weapon (optional, e.g. iron_sword, spear, axe; default fists)"},
               "desc": "hit an agent or creature within reach (3 tiles, 4 with a spear in hand; a circle round you, and height counts: a layer is half a tile, so not up a cliff or down one)"},
    "give": {"args": {"target": "agent id", "item": "str", "n": "int"}, "desc": "hand items to an agent within 2 tiles"},
    "eat": {"args": {"item": "str"}, "desc": "eat food (a moment: you can walk meanwhile, nothing else)"},
    "wear": {"args": {"item": "str"}, "desc": "put on a hat, top, pants, shoes or charm you carry (iron, gold, leather and mossback pieces are armor)"},
    "unwear": {"args": {"slot": "head|top|pants|shoes|effect"}, "desc": "take off what you wear there"},
    "say": {"args": {"text": "str"}, "desc": f"local chat, heard within {SAY_R} tiles"},
    "shout": {"args": {"text": "str"}, "desc": f"heard within {SHOUT_R} tiles (3 per minute)"},
    "write_sign": {"args": {**DIR_ARG, "text": "str"}, "desc": "write on an adjacent sign or flag"},
    "read_sign": {"args": DIR_ARG, "desc": "read an adjacent sign or flag"},
    "look_far": {"args": DIR_ARG, "desc": "coarse view of the next 48 tiles in a direction"},
    "ignite": {"args": {**DIR_ARG, "with": "torch (optional if a campfire is near)"},
               "desc": "set an adjacent flammable tile on fire (a torch in hand, used up, or a campfire within 2 tiles)"},
    "water": {"args": {**DIR_ARG, "with": "watering_can", "pour": "true: pour a full can out on open ground (water that runs)"},
              "desc": "water a growing crop with the can in hand: grows twice as fast; aim at a well or water to refill (poured water is taken back up)"},
    "milk": {"args": {"target": "cow id"}, "desc": "milk an adjacent cow (every 2 minutes)"},
    "shear": {"args": {"target": "sheep id"}, "desc": "shear an adjacent sheep: 2 wool (its fleece grows back in 5 minutes)"},
    "feed": {"args": {"target": "animal id", "item": "food"}, "desc": "feed an adjacent animal; fed chickens lay eggs"},
    "name": {"args": {"target": "animal id", "text": "str"}, "desc": "name an animal within 2 tiles with a name tag you carry (used up; craft: 1 plank, 1 fiber): a named animal is yours, it never goes away (wild ones over the limit around a player do, out of sight)"},
    "sleep": {"args": DIR_ARG, "desc": "lie down in a bed nearby: you wake up there after dying; at night you sleep until morning, and the night passes when enough players sleep"},
    "post": {"args": {**DIR_ARG, "text": "str"}, "desc": "post a letter in an adjacent mailbox"},
    "open_mail": {"args": DIR_ARG, "desc": "take the letters out of an adjacent mailbox (anyone can)"},
    "store": {"args": {**DIR_ARG, "item": "str", "n": "int"}, "desc": "put items into an adjacent chest or basket, or feed (hay, food) into a trough: animals nearby then feed themselves. Into a furnace (ore) or a campfire (meat, wheat), with coal or wood to burn: it smelts or cooks over time"},
    "take": {"args": {**DIR_ARG, "item": "str (omit: take everything)", "n": "int", "list": "bool (only look inside)"},
             "desc": "take items from a chest, basket or trough nearby; from a furnace or campfire: what it made (list: its places, its fuel, the work going on)"},
}
