"""Draws the sheep's sheets (own art, not the pack's): sheep.png and sheep_shorn.png, 32 px frames facing right.
Rows: 0 idle (3), 1 walk (8), 2 graze (4), 3 sleep (4), 4 love (6, its hearts drawn in).
    python3 tools/sheep_art.py [out folder]     (by default the game's: src/nexel_worlds/web/assets)"""
import sys
from pathlib import Path
from PIL import Image

O, W, WS, WH = (0x90, 0x62, 0x5d, 255), (0xf7, 0xf1, 0xe4, 255), (0xdc, 0xd0, 0xc8, 255), (0xff, 0xfd, 0xf6, 255)   # outline, wool, its shade, its light
SK, SKS = (0xee, 0xd3, 0xc0, 255), (0xd9, 0xb3, 0xa3, 255)                                                          # shorn: skin, its shade
F, FD, EYE, HL = (0x6b, 0x52, 0x5e, 255), (0x52, 0x3d, 0x4a, 255), (0x2b, 0x20, 0x2a, 255), (0xff, 0xff, 0xff, 255)  # face, its dark, eye, glint
LID = (0xd8, 0xc2, 0xc4, 255)
SHADOW, HEART, HEARTD = (80, 64, 134, 30), (0xe8, 0x8f, 0xa0, 255), (0xc9, 0x6b, 0x82, 255)
FW = 32


def ellipse(px, cx, cy, rx, ry, col):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= x < FW and 0 <= y < FW and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                px[x, y] = col


def outline(im):
    """A one pixel outline round everything drawn (4-neighbours), as the pack's sprites have."""
    px, src = im.load(), im.copy().load()
    for y in range(FW):
        for x in range(FW):
            if src[x, y][3] == 0 and any(0 <= x + dx < FW and 0 <= y + dy < FW and src[x + dx, y + dy][3] == 255 and src[x + dx, y + dy] != O
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = O


def frame(shorn=False, bob=0, legs=(0, 0, 0, 0), head=(0, 0), eye="open", lie=False, heart=None):
    im = Image.new("RGBA", (FW, FW))
    px = im.load()
    base = 27                                                  # the ground line under its feet
    by = base - (4 if lie else 8) - bob                        # the body's centre
    if not lie:
        for i, lx in enumerate((8, 11, 17, 20)):               # four legs, the far pair darker
            up = legs[i]
            for y in range(base - 4, base - up + 1):
                px[lx + (1 if up and i % 2 else 0), y] = FD if i % 2 else F
                px[lx + 1 + (1 if up and i % 2 else 0), y] = FD if i % 2 else F
    body, shade, light = (SK, SKS, SK) if shorn else (W, WS, WH)
    rx, ry = (7.6, 4.2) if shorn else (9.2, 5.6)
    ellipse(px, 14, by, rx, ry, body)
    if not shorn:                                              # the fleece: bumps round it, a puff of a tail
        for bx, bdy in ((7, -5), (11, -6.4), (15, -6.6), (19, -5.4), (5, -1), (5.4, 3), (22.6, -2)):
            ellipse(px, bx, by + bdy, 2.3, 2.1, body)
        ellipse(px, 4, by - 1, 1.6, 1.6, body)
    else:
        ellipse(px, 5.6, by - 1, 1.2, 1.2, body)
    for y in range(FW):                                        # shade under the belly, light on the back
        for x in range(FW):
            if px[x, y] == body:
                if y >= by + ry - 2.2 - (0 if shorn else 0.4):
                    px[x, y] = shade
                elif not shorn and y <= by - ry - 0.4 and x % 3 != 0:
                    px[x, y] = light
    if not shorn:                                              # curls
        for cx, cy in ((9, 0), (13, -2), (17, 1), (12, 2), (7, -3), (16, -4)):
            if px[cx, int(by) + cy] == body:
                px[cx, int(by) + cy] = shade
    if lie and shorn:                                          # lying down, its legs folded under it (the fleece hides them; bare, they show)
        for x0, x1, hoof in ((8, 12, 12), (16, 20, 20)):       # the hind leg, the fore leg: along the ground, the hoof forward
            for x in range(x0, x1 + 1):
                px[x, base] = FD if x == hoof else F
            px[x0, base - 1] = px[x0 + 1, base - 1] = F        # the knee, bent up against the belly
    hx, hy = 23 + head[0], by - 2 + head[1]                    # the head: a dark face, an ear, a tuft of wool over it
    ellipse(px, hx, hy, 3.4, 3.2, F)
    ellipse(px, hx + 1.6, hy + 1.6, 2.2, 1.7, F)
    px[hx + 3, hy + 2] = FD; px[hx + 2, hy + 3] = FD           # the muzzle
    px[hx - 3, hy - 1] = FD; px[hx - 4, hy] = FD; px[hx - 4, hy - 1] = F   # the ear, hanging back
    if not shorn:
        ellipse(px, hx - 0.5, hy - 3.2, 2.4, 1.5, W)
    if eye == "open":
        px[hx + 1, hy - 1] = HL; px[hx + 1, hy] = EYE
    elif eye == "shut":
        px[hx, hy] = LID; px[hx + 1, hy] = LID
    elif eye == "glad":
        px[hx, hy] = LID; px[hx + 1, hy - 1] = LID; px[hx + 2, hy] = LID
    outline(im)
    for x in range(6, 25):                                     # its shadow on the ground
        for y in (base + 1, base + 2):
            if px[x, y][3] == 0 and not (y == base + 2 and x in (6, 7, 23, 24)):
                px[x, y] = SHADOW
    if heart:
        x0, y0, big = heart
        cells = ((0, 0), (1, 0), (3, 0), (4, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (2, 2), (3, 2), (2, 3)) if big else ((0, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2))
        for dx, dy in cells:
            if 0 <= x0 + dx < FW and 0 <= y0 + dy < FW:
                px[x0 + dx, y0 + dy] = HEARTD if dy >= (2 if big else 2) and dx >= (2 if big else 1) else HEART
    return im


def sheet(shorn):
    rows = [
        [frame(shorn), frame(shorn, bob=1), frame(shorn, eye="shut")],
        [frame(shorn, bob=b, legs=l) for b, l in ((0, (2, 0, 0, 2)), (1, (1, 0, 0, 1)), (0, (0, 0, 0, 0)), (0, (0, 1, 1, 0)),
                                                  (0, (0, 2, 2, 0)), (1, (0, 1, 1, 0)), (0, (0, 0, 0, 0)), (0, (1, 0, 0, 1)))],
        [frame(shorn, head=h) for h in ((1, 3), (1, 5), (2, 5), (1, 4))],
        [frame(shorn, lie=True, eye="shut", bob=b, head=(0, 1)) for b in (0, 0, 1, 1)],
        [frame(shorn, eye="glad", bob=b, heart=h) for b, h in ((0, (20, 8, False)), (1, (19, 5, True)), (0, (19, 4, True)),
                                                               (1, (19, 3, True)), (0, (20, 2, False)), (0, (20, 1, False)))],
    ]
    im = Image.new("RGBA", (FW * 8, FW * len(rows)))
    for j, row in enumerate(rows):
        for i, f in enumerate(row):
            im.alpha_composite(f, (i * FW, j * FW))
    return im


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "src" / "nexel_worlds" / "web" / "assets"
    sheet(False).save(out / "sheep.png")
    sheet(True).save(out / "sheep_shorn.png")
