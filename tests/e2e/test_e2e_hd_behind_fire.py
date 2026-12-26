"""A fire under the land does not light the meadow over it (hd_level.js `under`; vox_style_glsl.js; hd_lamps.js paint): a room 14 down, a
campfire placed on its floor at night; the meadow is the same px it was (it had a warm ring, 14 levels over the fire). Its own file, out of
test_e2e_hd_behind.py whose helpers it uses: the room drawn at night is two to three minutes on a runner, and one file is one runner's
(tools/e2e_shards.py, #422).

#729, the owner's one rule: the old second claim, "the room's floor by the fire is lighter", is gone. Your own lantern is whole to 3 tiles and the circle
clears about 1 to 3 tiles, so every floor px you can see is already at full light and the fire's ring is added to a light that is full (the room under
the land takes no light from the hour: hd_lamps.js HdEarth). What stays is what the title says: the fire burns (its lamp is lit), and the meadow
round where its glow would reach the screen is the same px with it and without (a), (b), (c) below."""

from test_e2e_hd_behind import go, tidy
from test_e2e_hd_land import AT_
from test_e2e_hd_sun import hd

# (b) the px of the screen (HdView.el, in its own px) that are the meadow OUTSIDE the circle (litPx false) and inside the fire's glow (64 px round its px): the dark meadow all round the circle.
# The warm ring was on that meadow; with the glow reaching the outside layer it would be there again. Not the px within a tile of your own column (you stand one tile west of the fire):
# the way-out's dots and sparks run up it and pulse (WayShow marks on el), a sample there is red or green by the beat
RING = """([fx, fy, fz]) => { const f = HdLook.screenOf(fx, fy, fz), me = HdLook.screenOf(fx - 1, fy, fz), t = Math.abs(HdLook.screenOf(fx + 1, fy, fz)[0] - f[0]);
  const k = cv.width / innerWidth, e = HdView.el, q = e.getBoundingClientRect().width * k / e.width, P = [f[0] * k / q, f[1] * k / q], col = me[0] * k / q, tile = t * k / q;
  const out = [];
  for (let a = 0; a < 360; a += 15) for (const d of [58, 50, 42]) { const X = P[0] + Math.cos(a * Math.PI / 180) * d, Y = P[1] + Math.sin(a * Math.PI / 180) * d;
    if (X > 2 && Y > 2 && X < e.width - 2 && Y < e.height - 2 && Math.abs(X - col) >= tile && !HdLook.litPx(X * q, Y * q)) out.push([Math.round(X), Math.round(Y), d]); }
  return out; }"""
PICPX = """([X, Y]) => Array.from(HdView.el.getContext("2d").getImageData(X, Y, 1, 1).data)"""


def test_a_fire_under_the_land_does_not_light_the_meadow(browser, server):
    g = hd(browser, server)
    g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0)")
    x, y = g.pos()
    g.rpc("dev_col", tiles=[[x + i, y + j] for j in range(-2, 3) for i in range(-3, 4)], col=[-14, -11, 0])
    g.give(campfire=1)
    g.rest()
    room = lambda: go(g, x + 1, y, -14, "HdLook.win.a === 1 && !HdLook.busy")     # (in the room, the circle round you open: the circle of sight is round you, a tile and a half)
    g.hour(.9, still=True)
    up = lambda: go(g, x + 1, y, 0, "HdLook.win.a === 0 && !HdLook.busy")     # (#729: the eye never tilts, so from 14 levels down the meadow is far over the top of the screen: read from the surface)
    lum = lambda c: c[0] + c[1] + c[2]
    FIRE = [x + 2.5, y + .5, -14]
    M = [x + 2.5, y + .5, 0]                                               # (c) the meadow over the tile the fire will stand on, from the surface (tufts and all: the same px before and after)

    def land(c, name, at):
        assert 0 < lum(c) < 765, f"{name} is not land: {c} (at {at}: a px of land is neither pure black, off the canvas, nor pure white)"
        return lum(c)
    up()
    meadow0 = land(g.js(AT_, M), "meadow", M)
    room()
    ring = g.js(RING, FIRE)
    spots = ring[::max(1, len(ring) // 8)]
    assert len(ring) >= 8, f"no px of the picture outside the circle within the fire's glow (nothing to prove): {ring}"
    ring0 = [g.js(PICPX, p[:2]) for p in spots]                           # (b) before the fire
    for p, c in zip(spots, ring0):
        assert c[3] == 255 and 0 < c[0] + c[1] + c[2] < 765, f"px {p} outside the circle is not the meadow (land: alpha 255, not black, not white): {c}"
    assert g.js("HdLook.lamps().length") == 0, g.js("HdLook.lamps()")
    r = g.js("(a) => rpc('act', a)", {"tool": "place", "args": {"x": x + 2, "y": y, "item": "campfire", "z": -14}})
    assert r.get("ok"), r
    room()
    g.until(f"HdLook.lamps().some((l) => l[0] === {x + 2} && l[1] === {y} && l[2] === -14 && l[3] > 1) && !HdLook.busy")     # (a) the fire burns: its body stands and its lamp is lit, then the picture made again
    stands = g.js("HdLook.stands()")
    assert [x + 2, y, -14] in stands, (stands, g.js("HdLook.lamps()"))     # (a) its body stands on the room's floor
    ring1 = [g.js(PICPX, p[:2]) for p in spots]
    for p, c in zip(spots, ring1):
        assert c[3] == 255 and 0 < c[0] + c[1] + c[2] < 765, f"px {p} outside the circle is not the meadow with the fire (land: alpha 255, not black, not white): {c}"
    state = g.js(f"[clock.phase, HdLook.win.a, combAt({x + 2}, {y}), HdLook.lamps()]")
    moved = [(p, a, b) for p, a, b in zip(spots, ring0, ring1) if max(abs(u - v) for u, v in zip(a, b)) > 6]
    assert not moved, f"the fire's glow reached the picture outside the circle: px (X, Y, distance), before, with the fire: {moved}; {state}"      # (b)
    up()
    meadow1 = land(g.js(AT_, M), "meadow", M)
    assert abs(meadow1 - meadow0) <= 6, (meadow0, meadow1, state)          # (c) the meadow over it: as it was (it had a warm ring, 14 levels over the fire)
    tidy(g, x, y)
