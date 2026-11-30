"""The furnace's sheet (web/assets/furnace.png, #506): a stone hearth, 16 px wide and 40 tall (8 rows of room for its
smoke, its top, its face), drawn here px by px. Frame 0: cold. Frames 1 to 12: lit, the fire in its mouth and the
smoke over its flue, one after the other (sprites.js).

    uv run python tools/furnace_art.py
"""

from pathlib import Path

from PIL import Image
from pixel_art import hexc

W, H, LIT = 16, 40, 12
C = {k: hexc(v) for k, v in {"ink": "754c60", "S": "b6bab1", "s": "8a8f8c", "d": "5d6260", "k": "2b2236", "r": "e8613a", "y": "f6c45a", "Y": "fff1a8"}.items()}
SMOKE = (244, 240, 230, 178)


def frame(lit: bool, t: int = 0) -> Image.Image:
    img = Image.new("RGBA", (W, H))

    def p(x, y, c, w=1, h=1, up=8):                         # (its own rows start under the smoke's room)
        for j in range(h):
            for i in range(w):
                if 0 <= x + i < W and 0 <= y + j + up < H:
                    img.putpixel((x + i, y + j + up), C[c] if isinstance(c, str) else c)

    def fire(x, y, w, h):
        p(x, y, "r" if lit else "k", w, h)
        if lit:
            p(x + 1, y + 1, "y", w - 2, h - 1)
            p(x + 2 + t % 2, y + h - 2, "Y", w - 4, 2)
            p(x + 1 + t % 3, y, "r", 1, 2)

    p(0, 0, "S", 16, 16); p(0, 16, "s", 16, 16)                          # its top, its face
    for y in (20, 25):
        p(0, y, "d", 16, 1)                                              # the stones' courses
    for x, y in ((4, 16), (11, 16), (7, 21), (13, 21), (2, 21), (5, 26), (10, 26)):
        p(x, y, "d", 1, 4)
    for x, y in ((1, 17), (6, 17), (9, 22), (3, 27)):
        p(x, y, "S", 2, 1)
    for x, y in ((3, 3), (11, 5), (5, 11), (12, 12)):
        p(x, y, "s", 2, 1)
    p(4, 22, "ink", 8, 9); p(5, 21, "ink", 6, 1); fire(5, 23, 6, 7); p(6, 22, "r" if lit else "k", 4, 1)   # its mouth
    if not lit:
        for x in (6, 8, 10):
            p(x, 24, "d", 1, 6)                                          # the grate, cold
    p(6, 5, "ink", 4, 5); p(7, 6, "r" if lit else "k", 2, 3)                  # its flue
    p(0, 0, "ink", 16, 1); p(0, 15, "ink", 16, 1); p(0, 31, "ink", 16, 1); p(0, 0, "ink", 1, 32); p(15, 0, "ink", 1, 32)
    if lit:
        s = t % 4
        p(7 + (s & 1), 10 - s * 2, SMOKE, 2, 2, up=0); p(8 - (s & 1), 6 - s, SMOKE, 1, 1, up=0)
    return img


def sheet() -> Image.Image:
    out = Image.new("RGBA", (W * (1 + LIT), H))
    out.alpha_composite(frame(False), (0, 0))
    for t in range(LIT):
        out.alpha_composite(frame(True, t), (W * (1 + t), 0))
    return out


if __name__ == "__main__":
    to = Path(__file__).resolve().parent.parent / "src" / "nexel_worlds" / "web" / "assets" / "furnace.png"
    sheet().save(to)
    print("wrote", to)
