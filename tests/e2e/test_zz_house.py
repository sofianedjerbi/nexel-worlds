import json, os
import pytest
from test_e2e_hd import PUT
from test_e2e_hd_cover_px import set_up
pytestmark = pytest.mark.e2e
HOUSE = ["WWW+WWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"]
def house(g, x, y):
    x0, y0 = x - 3, y - 9
    g.stamp(-3, -9, HOUSE)
    g.rpc("dev_give", items={"roof": 40})
    cells = [[x0 + i, y0 + j, 3, "roof"] for j in range(4, -1, -1) for i in range(7)]
    assert g.js(PUT, [cells, [[x0 + i, y0 + j, 0] for j in (1, 2, 3) for i in range(1, 6)]]) == []
def test_house():
    pass
@pytest.mark.parametrize("at", ["inside", "sill"])
def test_vals(browser, server, at):
    g, x, y = set_up(browser, server)
    g.hour(.9, still=True)
    house(g, x, y)
    ty = y - 7 if at == "inside" else y - 5
    g.rpc("dev_teleport", x=x, y=ty, z=0); g.arrive(); g.rest()
    g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()") if at == "inside" else None
    g.until("!HdLook.win || !(HdLook.win.ce > 0 && HdLook.win.ce < .999) && !(HdLook.win.on > 0 && HdLook.win.on < .999)")
    g.frames(30)
    if at == "inside":
        pts = [[x + .5 + i, y - 6.5 + j, 0] for j in (-2, -1, 0) for i in (-2, -1, 0, 1, 2) if (i, j) != (0, 0)]
    else:
        pts = [[x + .5, y - 3.5, 0], [x + 1.5, y - 4.5, 0], [x - .5, y - 3.5, 0], [x + .5, y - 2.5, 0], [x + .5, y - 1.5, 0]]
    cols, words = g.snap(pts, say="'under ' + HdLook.under + ' kind ' + (HdLook.win && HdLook.win.kind) + ' ce ' + (HdLook.win && HdLook.win.ce)")
    print("OPEN", g.js("(() => { const H = Light.now(); return JSON.stringify({open: H.open, k: H.k, lamps: H.lamps, lit: H.lit, dark: H.dark}); })()"))
    print("VALS", at, json.dumps(cols), words[-80:])


def test_force(browser, server):
    g, x, y = set_up(browser, server)
    g.hour(.9, still=True)
    house(g, x, y)
    g.rpc("dev_teleport", x=x, y=y - 5, z=0); g.arrive(); g.rest()
    g.until("HdLook.win.ce === 0")
    print("STATE0", g.js("JSON.stringify([HdLook.win.kind, HdLook.win.ce, HdLook.win.on, HdLook.under, HdLook.force])"))
    g.js("(() => { HdLook.force = 1; return 1; })()")
    g.frames(20)
    print("STATE1", g.js("JSON.stringify([HdLook.win.kind, HdLook.win.ce, HdLook.win.on, HdLook.under, HdLook.force])"))


def test_lit(browser, server):
    from test_e2e_hd_circle_light import SHAFT
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-5, -3, ["." * 11] * 7, **SHAFT)
    g.rpc("dev_teleport", x=x, y=y, z=0); g.arrive(); g.rest()
    g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()")
    g.frames(60)
    print("LIT", g.js("JSON.stringify([window.__d, HdLook.win.kind, HdLook.win.ce, HdLook.under, HdLook.win.boxes.length, HdLook.win.boxes.slice(0,3)])"))
