"""Draws the beds that are not the pack's own (#502: "a bed works in all 4 directions"): beds.png, the bed with its
head to the south, to the west and to the east, in the pack's three blankets (furniture.png's own bed, head to the
north, is the first of the four; its 8 colours are the only ones here).
    python3 tools/bed_art.py [out folder]     (by default the game's: src/nexel_worlds/web/assets)
One rule for every facing (the pack's bed's own): what stands is drawn straight up over the place it stands on. Head
south: the headboard is the near board, seen from behind, no taller than the north bed's footboard, and the whole
pillow shows over it. East and west: both end boards run the bed's depth, the headboard a head taller.
The sheet: a row of 20 px a blanket (green, blue, red); in it the south bed (16 x 19) at 0, the west bed (32 x 17) at
16, the east bed (the west one mirrored) at 48. web/js/sprites.js BED_AT reads it."""
import sys
from pathlib import Path

from PIL import Image

from pixel_art import hexc

WOOD = {"a": "90625d", "b": "c49a6c", "c": "aa7959", "d": "ded9ab", "e": "f0efb9"}     # outline, plank, its shade; the pillow's edge, the pillow
BLANKETS = [("a4c263", "c0d470", "d2e077"), ("8cbfc2", "9bd4c3", "b1e0be"), ("bd757e", "cc888d", "d99a9a")]   # (f, g, h: its edge, its fold, its top)
SOUTH = [
    "  aa        aa  ",
    " abbaaaaaaaabba ",
    " abfggggggggfba ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afghhhhhhhhgfa ",
    " afggggggggggfa ",
    " abdeeeeeeeedba ",
    " acdeeeeeeeedca ",
    " abbaddddddabba ",
    " abccbbbbbbccba ",
    " acccccccccccca ",
    " acccccccccccca ",
    " accaaaaaaaacca ",
    "  aa        aa  ",
]
WEST = [
    "  aa                            ",
    " abba                           ",
    " abba                           ",
    " abba                       aa  ",
    " abbaaaaaaaaaaaaaaaaaaaaaaaabba ",
    " abbaddeeefgggggggggggggggfabba ",
    " abbadeeeeghhhhhhhhhhhhhhhgabba ",
    " abbadeeeeghhhhhhhhhhhhhhhgabba ",
    " abbadeeeeghhhhhhhhhhhhhhhgabba ",
    " accadeeeeghhhhhhhhhhhhhhhgabba ",
    " accadeeeeghhhhhhhhhhhhhhhgabba ",
    " accaddeeefgggggggggggggggfacca ",
    " accaaddddfffffffffffffffffacca ",
    " accabbbbbbbbbbbbbbbbbbbbbbacca ",
    " accaccccccccccccccccccccccacca ",
    " accaaaaaaaaaaaaaaaaaaaaaaaacca ",
    "  aa                        aa  ",
]
ROW = 20


def sheet():
    im = Image.new("RGBA", (80, ROW * len(BLANKETS)))
    px = im.load()
    for v, blanket in enumerate(BLANKETS):
        pal = {k: hexc(c) for k, c in {**WOOD, **dict(zip("fgh", blanket))}.items()}
        for x0, rows in ((0, SOUTH), (16, WEST), (48, [r[::-1] for r in WEST])):
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch != " ":
                        px[x0 + i, v * ROW + j] = pal[ch]
    return im


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "src" / "nexel_worlds" / "web" / "assets"
    sheet().save(out / "beds.png")
