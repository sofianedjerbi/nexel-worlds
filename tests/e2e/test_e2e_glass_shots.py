"""The glass block's looks, shot for the owner's mockup page (#135): GLASS_SHOTS=<dir> keeps them."""

import base64
import os
from pathlib import Path

import pytest
from test_e2e_faces_shots import CROP
from test_e2e_hd_sun import hd

OUT = os.environ.get("GLASS_SHOTS")
ROWS = ["WWWWWWW....", "nnnnnnW....", "WnnnnnW....", "WWnnWnW...."]
GLASS = [(2, 3, 1, "S"), (2, 3, 2, "S"), (3, 3, 1, "S"), (3, 3, 2, "S"), (5, 3, 2, "S"), (0, 1, 1, "W"), (0, 1, 2, "W"),
         (9, 1, 1, "S"), (8, 3, 1, "S"), (9, 3, 1, "S"), (8, 3, 2, "S"), (9, 3, 2, "S")]     # (dx, dy, z, the side you stand on)


@pytest.mark.skipif(not OUT, reason="shots for a mockup page: GLASS_SHOTS=<dir>")
def test_shots(browser, server):
    g = hd(browser, server)
    for o in ("clouds", "rays", "shimmer"):
        g.js(f"setOpt('{o}', 0)")
    x, y = g.pos()
    X, Y = x - 5, y - 7
    Path(OUT).mkdir(parents=True, exist_ok=True)
    for look in (1, 2, 3, 4):
        g.js(f"(() => {{ window.__glass = {look}; return 1; }})()")
        g.hour(.3, still=True)
        g.rpc("dev_stamp", x=X - 1, y=Y - 1, rows=["." * 13] * 7)
        g.rpc("dev_stamp", x=X, y=Y, rows=ROWS)
        g.rpc("dev_stamp", x=X + 1, y=Y + 1, rows=["C"]); g.rpc("dev_stamp", x=X + 5, y=Y + 1, rows=["B"])
        g.give(glass=len(GLASS), plank=1)
        for dx, dy, z, side in GLASS:
            sx, sy = (X + dx, Y + dy + 1) if side == "S" else (X + dx - 1, Y + dy)
            g.rpc("dev_teleport", x=sx, y=sy, z=0); g.arrive()
            if (dx, dy, z) == (5, 3, 2):
                r = g.rpc("act", tool="place", args={"x": X + dx, "y": Y + dy, "item": "plank", "z": 1}); assert r.get("ok"), str(r)
            r = g.rpc("act", tool="place", args={"x": X + dx, "y": Y + dy, "item": "glass", "z": z})
            assert r.get("ok"), str((dx, dy, z, r))
        g.rpc("dev_teleport", x=X + 7, y=Y + 5, z=0); g.arrive(); g.rest()
        for name, hour in (("", .3), ("_night", .85)):
            g.hour(hour, still=True); g.rest()
            url = g.js(CROP, [X + 4, Y + 2, 1, 230, 150])
            Path(OUT, f"glass_{look}{name}.png").write_bytes(base64.b64decode(url.split(",", 1)[1]))
    assert not g.errors, str(g.errors)
