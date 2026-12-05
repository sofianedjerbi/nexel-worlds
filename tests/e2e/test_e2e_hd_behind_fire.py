"""A fire under the land does not light the meadow over it (hd_level.js `under`; vox_style_glsl.js): a room 14 down, a
campfire placed on its floor at night; the room's floor by it is lit, the meadow over it is the same px it was (it had a
warm ring, 14 levels over the fire). Its own file, out of test_e2e_hd_behind.py whose helpers it uses: the room drawn at
night is two to three minutes on a runner, and one file is one runner's (tools/e2e_shards.py, #422)."""

from test_e2e_hd_behind import go, tidy
from test_e2e_hd_land import AT_
from test_e2e_hd_sun import hd


def test_a_fire_under_the_land_does_not_light_the_meadow(browser, server):
    g = hd(browser, server)
    g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0)")
    x, y = g.pos()
    g.rpc("dev_col", tiles=[[x + i, y + j] for j in range(-2, 3) for i in range(-3, 4)], col=[-14, -11, 0])
    g.give(campfire=1)
    g.rest()
    west = lambda: go(g, x - 3, y, -14, "HdLook.win.a === 1 && !HdLook.busy && HdLook.cam.pitch > HdLook.steep - .1")     # the room's west end: your own lantern does not reach its east end
    g.hour(.9, still=True)
    west()
    lum = lambda c: c[0] + c[1] + c[2]
    P = {"meadow": [x + 4.5, y + 3.5, 0], "floor": [x + 3.5, y + 1.5, -14]}   # the meadow two tiles from where the fire will be, as the screen has them; the room's floor beside it
    read = lambda: {k: lum(g.js(AT_, v)) for k, v in P.items()}
    dark = read()                                                          # the SAME px before the fire and with it (two px of a meadow differ by its tufts, and the fire flickers: it was one px against another, with a margin)
    go(g, x, y, -14)
    r = g.js("(a) => rpc('act', a)", {"tool": "place", "args": {"x": x + 2, "y": y, "item": "campfire", "z": -14}})
    assert r.get("ok"), r
    west()
    lit = dark
    for _ in range(60):                                                    # until its light is in the picture (the server's tick, the tile on the page, the light's picture made again)
        g.frames(3)
        lit = read()
        if lit["floor"] > dark["floor"] + 15:
            break
    state = g.js(f"[clock.phase, HdLook.win.a, HdLook.cam.pitch, combAt({x + 2}, {y}), HdLook.stands()]")
    assert lit["floor"] > dark["floor"] + 15, (dark, lit, state)           # the room's floor by the fire: lit
    assert abs(lit["meadow"] - dark["meadow"]) <= 6, (dark, lit, state)    # the meadow over it: as it was (it had a warm ring, 14 levels over the fire)
    tidy(g, x, y)
