"""The sprites derived at build time (tools/derived_art.py) are the pack's own pixels, rearranged. (The PNGs read with the
standard library: Pillow is the `art` extra, not the tests'.)"""

import ast
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "src" / "nexel_worlds" / "web" / "assets"


def rows(path: Path) -> list[bytes]:
    """An 8-bit RGBA, non-interlaced PNG's rows of pixels (its filters undone)."""
    data, at, idat = path.read_bytes(), 8, b""
    while at < len(data):
        n, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + n]
        if kind == b"IHDR":
            w, h, depth, colour, _, _, lace = struct.unpack(">IIBBBBB", body)
            assert (depth, colour, lace) == (8, 6, 0), path
        elif kind == b"IDAT":
            idat += body
        at += 12 + n
    raw, stride, out, prev = zlib.decompress(idat), w * 4, [], bytes(w * 4)
    for j in range(h):
        f, line = raw[j * (stride + 1)], bytearray(raw[j * (stride + 1) + 1:(j + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = line[i - 4] if i >= 4 else 0, prev[i], prev[i - 4] if i >= 4 else 0
            p = a + b - c
            line[i] = (line[i] + (0, a, b, (a + b) // 2, a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c)[f]) & 255
        out.append(bytes(line))
        prev = line
    return out


def test_the_tall_fences_are_the_pack_s_rows_a_post_16_high():
    """Every row of every cell of fences_tall.png is the pack's fences.png row TALL[r] of the same cell: the post's 12 rows
    (2 to 13) made 16 with rows of its own body, nothing scaled (#609)."""
    tree = ast.parse((ROOT / "tools" / "derived_art.py").read_text())
    tall = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "TALL")
    pack, made = rows(ASSETS / "fences.png"), rows(ASSETS / "fences_tall.png")
    assert len(made) == len(pack) and len(made[0]) == len(pack[0])
    assert len(tall) == 16 and tall[0] == 2 and tall[-1] == 13 and list(tall) == sorted(tall)
    for cy in range(0, len(pack), 16):
        for r, sr in enumerate(tall):
            assert made[cy + r] == pack[cy + sr], (cy, r, sr)
