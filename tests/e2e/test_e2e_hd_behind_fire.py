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
    west = lambda: go(g, x + 1, y, -14, "HdLook.win.a === 1 && !HdLook.busy")     # (the tile west of where the fire will stand (#729: the circle of sight is round you, a tile and a half: the room's floor shows only there, so you stand by the fire; your own lantern is the same before and after it)
    g.hour(.9, still=True)
    up = lambda: go(g, x + 1, y, 0, "HdLook.win.a === 0 && !HdLook.busy")     # (#729: the eye never tilts, so from 14 levels down the meadow is far over the top of the screen (CI read it at screen y -496: 0, pure black, both before and after, a test of nothing). The meadow is read from the surface, over the fire's tile)
    lum = lambda c: c[0] + c[1] + c[2]
    M = [x + 2.5, y + .5, 0]                                               # the meadow over the tile the fire will stand on, as the screen has it from the surface (tufts and all: the same px before and after)
    F = [x + 1.5, y + 1.5, -14]                                            # the room's floor beside the fire and you (inside the circle, lens < .5)
    WHY = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth; return "screen " + p.map(Math.round) + " canvas " + cv.width + "x" + cv.height + " px " + Array.from(HdLook.read(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data); }"""
    LAND = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth, t = document.createElement("canvas"); t.width = cv.width; t.height = cv.height;
      const c = t.getContext("2d"); c.imageSmoothingEnabled = false; c.drawImage(HdView.el, 0, 0, t.width, t.height);
      return Array.from(c.getImageData(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data).slice(0, 3); }"""     # (the land's picture alone: the game's canvas (marks, words, sparks of a place) is laid over it in AT_, and a white mark on the px read as the floor)
    def land(c, name):
        over = g.js(AT_, M if name == 'meadow' else F)
        assert 0 < lum(c) < 765, f"{name} is not land: {c}; with the game's canvas over it {over}; marks {g.js('HdView.marks && HdView.marks.length')} ({g.js(WHY, M if name == 'meadow' else F)})"   # (a px of land is neither pure black, off the canvas, nor pure white)
        return lum(c)
    up()
    meadow0 = land(g.js(LAND, M), "meadow")                                 # the SAME px before the fire and with it (two px of a meadow differ by its tufts, and the fire flickers)
    west()
    floor0 = land(g.js(LAND, F), "floor")
    r = g.js("(a) => rpc('act', a)", {"tool": "place", "args": {"x": x + 2, "y": y, "item": "campfire", "z": -14}})
    assert r.get("ok"), r
    west()
    floor1 = floor0
    for _ in range(60):                                                    # until its light is in the picture (the server's tick, the tile on the page, the light's picture made again)
        g.frames(3)
        floor1 = land(g.js(LAND, F), "floor")
        if floor1 > floor0 + 15:
            break
    state = g.js(f"[clock.phase, HdLook.win.a, combAt({x + 2}, {y}), HdLook.stands(), HdLook.lens({x + 1.5}, {y + 1.5}, -14)]")   # (the last: the floor's lens, in the circle < .5)
    assert floor1 > floor0 + 15, (floor0, floor1, state)                   # the room's floor by the fire: lit
    up()
    meadow1 = land(g.js(LAND, M), "meadow")
    assert abs(meadow1 - meadow0) <= 6, (meadow0, meadow1, state)          # the meadow over it: as it was (it had a warm ring, 14 levels over the fire)
    tidy(g, x, y)
