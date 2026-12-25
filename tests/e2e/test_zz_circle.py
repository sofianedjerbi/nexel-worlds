"""The owner's x-ray demo (NOT committed): walks there and back; every drawn frame logged, one in four pictured."""
import json
import os
import pathlib

import pytest

from test_e2e_hd import PUT
from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OUT = pathlib.Path(os.environ["CIRCLE_OUT"])
REC = """(() => { window.__r = []; const f = () => { const e = ents.get('agent' + myId); if (e) __r.push([e.x, e.y, HdLook.catSeen(), HdLook.cam.pitch, HdLook.hid, HdLook.win.on, HdLook.win.a, HdLook.win.boxes.length, HdLook.win.n, JSON.stringify([HdLook.win.c, HdLook.win.ce, HdLook.win.wp, HdLook.rawHid ? 1 : 0, HdLook.rawShare, HdLook.win.kind, [[-1, 0], [-2, 0], [0, 0]].map(([x, y]) => { const b = HdLook.win.boxes.find((q) => q[0] === __o[0] + x && q[1] === __o[1] + y); return b ? b[3] : null; })])]); requestAnimationFrame(f); }; f(); return 1; })()"""
HOUSE = ["WWW+WWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"]


def house(g, x, y):
    x0, y0 = x - 3, y - 9
    g.stamp(-3, -9, HOUSE)
    g.rpc("dev_give", items={"roof": 40})
    cells = [[x0 + i, y0 + j, 3, "roof"] for j in range(4, -1, -1) for i in range(7)]
    assert g.js(PUT, [cells, [[x0 + i, y0 + j, 0] for j in (1, 2, 3) for i in range(1, 6)]]) == []


# name -> (what is laid, start dx dy, legs: (key, axis, sign, how far from the origin))
R, L, U, D = "ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown"
CLIPS = {
    "ridge": (lambda g, x, y: g.stamp(-3, 1, ["T.T.....T."], levels=["4444444444"]), (-5, 0), [(R, "x", 1, 8), (L, "x", -1, -5)]),
    "wall": (lambda g, x, y: g.stamp(-2, 1, ["WWWWW"]), (-5, 0), [(R, "x", 1, 5), (L, "x", -1, -5)]),
    "lowhill": (lambda g, x, y: g.stamp(-3, 1, ["......."], levels=["2222222"]), (-6, 0), [(R, "x", 1, 6), (L, "x", -1, -6)]),
    "house-behind": (house, (-6, -10), [(R, "x", 1, 6), (L, "x", -1, -6)]),
    "house-through": (house, (0, -1), [(U, "y", -1, -12), (D, "y", 1, -1)]),
    "tunnel": (lambda g, x, y: g.stamp(-2, -1, ["........."] * 3, levels=["444444444", "000000000", "444444444"], roofs=["000000000", "444444444", "000000000"]), (-5, 0), [(R, "x", 1, 9), (L, "x", -1, -5)]),
    "tree": (lambda g, x, y: g.stamp(-2, 1, ["T.T.T"]), (-4, 0), [(R, "x", 1, 4), (L, "x", -1, -4)]),
    "cow": (lambda g, x, y: g.spawn("cow", 0, 1, still=100000), (-3, 0), [(R, "x", 1, 3), (L, "x", -1, -3)]),
    "jitter": (lambda g, x, y: g.stamp(-3, 1, ["T.T.....T."], levels=["4444444444"]), (0, 0), [(R, "x", 1, .6), (L, "x", -1, -.6)] * 4),
    "cave-room": (lambda g, x, y: g.stamp(-4, -3, ["........."] * 7, levels=["444444444"] + ["400000004"] * 5 + ["444444444"], roofs=["000000000"] + ["044444440"] * 5 + ["000000000"]), (0, 0), [(R, "x", 1, 3), (L, "x", -1, -3)]),
    "shaft": (lambda g, x, y: g.stamp(-3, -3, ["......."] * 7, levels=["4444444"] + ["4000004"] * 5 + ["4444444"]), (0, 0), [(R, "x", 1, 1), (L, "x", -1, -1)]),
    "cave-shaft": (lambda g, x, y: g.stamp(-5, -3, ["." * 11] * 7, levels=["44444444444"] + ["40000000004"] * 5 + ["44444444444"], roofs=["00000000000"] + ["04444444440"] * 2 + ["04444044440"] + ["04444444440"] * 2 + ["00000000000"]), (-3, 0), [(R, "x", 1, 3), (L, "x", -1, -3)]),
    "terrace": (lambda g, x, y: g.stamp(-10, -8, ["." * 21] * 12, levels=["3" * 21] * 6 + ["4" * 21] * 6), (-8, -3), [(R, "x", 1, 8), (U, "y", -1, -7), (D, "y", 1, -3), (L, "x", -1, -8)]),
    "terrace-stone": (lambda g, x, y: g.stamp(-10, -8, ["." * 21] * 12, levels=["5" * 21] * 6 + ["6" * 21] * 6), (-8, -3), [(R, "x", 1, 8), (U, "y", -1, -7), (D, "y", 1, -3), (L, "x", -1, -8)]),
    "stone-hill": (lambda g, x, y: g.stamp(-10, -8, ["." * 21] * 12, levels=["5" * 21] * 6 + ["7" * 21] * 6), (-8, -3), [(R, "x", 1, 8), (U, "y", -1, -7), (D, "y", 1, -3), (L, "x", -1, -8)]),
    "steps": (lambda g, x, y: g.stamp(-8, -8, ["." * 17] * 11, levels=["0" * 17] * 6 + ["1" * 6 + "2" * 5 + "3" * 6] * 5), (-7, -3), [(R, "x", 1, 7), (L, "x", -1, -7)]),
}


@pytest.mark.parametrize("name", CLIPS)
def test_demo(browser, server, name):
    OUT.mkdir(parents=True, exist_ok=True)
    lay, (dx, dy), legs = CLIPS[name]
    g, x, y = set_up(browser, server)
    g.js("setOpt('shadows', 1)")
    if os.environ.get("HEADV"):
        g.js(f"HdLook.headMin = {os.environ['HEADV']}")
    g.stamp(-14, -14, ["." * 29] * 29)
    g.rpc("dev_creatures", clear=40)
    g.hour(float(os.environ.get("HOUR", .375)), still=True)
    lay(g, x, y)
    g.rpc("dev_teleport", x=x + dx, y=y + dy, z=0)
    g.arrive()
    g.rest()
    g.page.set_viewport_size({"width": 720, "height": 450})
    g.frames(40)
    g.rest()
    g.js("(() => { WayShow.paint = () => {}; return 1; })()")
    g.js(f"window.__o = [{x}, {y}]")
    g.js(REC)
    shots, stuck = [], False
    for key, ax, sg, far in legs:
        g.page.keyboard.down(key)
        for _ in range(160):
            g.frames(4)
            n = len(shots)
            g.page.screenshot(path=str(OUT / f"{name}-{n:03d}.png"))
            shots.append(g.js("__r.length"))
            if sg * (g.js(f"ents.get('agent' + myId).{ax}") - (x if ax == "x" else y)) >= sg * far:
                break
        else:
            stuck = True
        g.page.keyboard.up(key)
        g.frames(12)
    print('PAGEERR', g.errors[:3])
    log = g.js("__r")
    (OUT / f"{name}.json").write_text(json.dumps({"stuck": stuck, "shots": shots, "frames": log}))
    g.page.close()
    assert not stuck
