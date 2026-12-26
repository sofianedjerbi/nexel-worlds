"""The pointer reads what the picture shows: inside the circle of sight it hits the ground you see through the opened hill, outside it the hill block's top. One answer for the picture, the pointer and the marks (hd.js lit, openAt): the same
screen points are read with a hill south of you and with flat ground there; inside the circle the two pick the same tile (the hill is not there for the eye), outside they differ (the hill is). Read on the game's state (the circle open
and at rest, the land made), never after a time: it holds at 16 ms and at 200 ms frames."""
import pytest

from test_e2e_hd_circle_floor import OPEN, SAY
from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
# client px offsets from the circle's centre: the clear middle (24 art px = 96 css px at the 320 px wide picture), and well past its edge (48 art px = 192 css px)
INSIDE = [(0, 40), (60, -20), (-60, 30), (30, 10)]
OUTSIDE = [(-320, 120), (-420, 60), (330, 100), (430, 140)]
PICKS = """(offs) => { const k = innerWidth / 320, c = HdLook.win.c, cx = c.x * k, cy = c.y * k;
  return offs.map(([dx, dy]) => { const q = HdLook.pick(cx + dx, cy + dy); return q && [q.x, q.y, Math.round(q.fy * 10) / 10]; }); }"""


def _picks(browser, server, hill):
    """The points read on a page of their own (a circle opened in one land is not shut by the next stamp's: the picture is read where it began)."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-10, -10, ["." * 21] * 12, levels=["5" * 21] * 7 + [str(hill) * 21] * 5)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive()
    g.rest()
    g.until(OPEN if hill > 5 else "HdLook.win.on <= 0 && HdLook.win.ce <= 0")   # (flat ground hides nobody: the circle is shut)
    g.until("!HdLook.busy")
    g.rest()
    out = g.js(PICKS, INSIDE), g.js(PICKS, OUTSIDE), g.js(SAY), g.errors
    g.page.close()
    return out


def test_the_pointer_inside_the_circle_hits_the_ground_you_see_outside_it_the_hill(browser, server):
    flat_in, flat_out, _, e0 = _picks(browser, server, 5)
    hill_in, hill_out, say, e1 = _picks(browser, server, 8)
    assert hill_in == flat_in, f"inside the circle the pointer hits what the opened hill hides ({hill_in}), not the ground you see ({flat_in}): {say}"
    assert all(a != b for a, b in zip(hill_out, flat_out)), f"outside the circle the pointer hits the hill's top ({hill_out}), not the ground behind it ({flat_out}): {say}"
    assert not e0 and not e1


PICK_AT = """([x, y, z]) => { const s = HdLook.screenOf(x + .5, y + .5, z), q = s && HdLook.pick(s[0], s[1]); return q && [q.x, q.y]; }"""


def test_the_pointer_in_a_long_room_hits_the_floor_inside_the_circle_and_the_land_over_the_far_end(browser, server):
    """A room of 21 by 4 in a stone mass: the circle opens the rock round you, the far end of the room is under the land the picture shows (its tiles are of your space, outside the circle: the pointer hits the
    land's top there, not the floor the picture does not show)."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-14, -10, ["," * 29] * 12, levels=["4" * 29] * 12)
    g.stamp(-14, -5, ["," * 29] * 4, levels=["1" * 29] * 4, roofs=["3" * 29] * 4, heads=["2" * 29] * 4)
    g.rpc("dev_teleport", x=x, y=y - 3, z=1)
    g.arrive()
    g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    g.rest()
    say = g.js(SAY)
    near = g.js(PICK_AT, [x + 1, y - 3, 1])
    far = {(dx, dy): g.js(PICK_AT, [x + dx, y + dy, 4]) for dx in range(7, 13) for dy in (-5, -4, -3, -2)}
    assert near == [x + 1, y - 3], f"inside the circle the pointer misses the floor you see: {near} ({say})"
    wrong = {k: v for k, v in far.items() if v != [x + k[0], y + k[1]]}
    assert not wrong, f"outside the circle the pointer misses the land's top over the far end of the room, {{(dx, dy): picked}}: {wrong} ({say})"
    assert not g.errors


def _room(browser, server):
    """The 21 by 4 room page of the tests above, the circle open and the land at rest."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-14, -10, ["," * 29] * 12, levels=["4" * 29] * 12)
    g.stamp(-14, -5, ["," * 29] * 4, levels=["1" * 29] * 4, roofs=["3" * 29] * 4, heads=["2" * 29] * 4)
    g.rpc("dev_teleport", x=x, y=y - 3, z=1)
    g.arrive()
    g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    g.rest()
    return g, x, y


# art px from the circle's centre: the clear middle's edge (r0 24) and the fading edge (r1 48), a px each side of them
RING = """([r, ang]) => { const u = innerWidth / 320, c = HdLook.win.c, px = (c.x + r * Math.cos(ang)) * u, py = (c.y + r * Math.sin(ang)) * u, q = HdLook.pick(px, py);
  const inq = (P, v) => { let s = 0; for (let i = 0; i < 4; i++) { const a = v[i], b = v[(i + 1) % 4], d = (b[0] - a[0]) * (P[1] - a[1]) - (b[1] - a[1]) * (P[0] - a[0]); if (d && s && Math.sign(d) !== s) return false; if (d) s = Math.sign(d); } return true; };
  const quad = (x, y, z) => [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]].map(([a, b]) => HdLook.screenOf(a, b, z));
  const w = q && HdLook.winAt(q.x, q.y);
  return {lit: HdLook.litPx(px, py), tile: q && [q.x, q.y], onFloor: !!(w && inq([px, py], quad(q.x, q.y, w[0]))), onTop: !!(q && inq([px, py], quad(q.x, q.y, topAt(q.x, q.y))))}; }"""


def test_the_pointer_ring_a_px_inside_the_edge_is_open_a_px_outside_it_is_the_land(browser, server):
    """The pointer asks about its own px: inside the circle's edge (r1) the land is drawn less than whole and the click goes to the floor you see; a px past it the land is whole and the click goes to its top. No margin."""
    g, x, y = _room(browser, server)
    say = g.js(SAY)
    ins = [g.js(RING, [47.5, a / 4 * 3.14159265]) for a in range(8)]
    out = [g.js(RING, [48.5, a / 4 * 3.14159265]) for a in range(8)]
    mid = [g.js(RING, [23.5, a / 4 * 3.14159265]) for a in range(8)]
    assert all(r["lit"] for r in ins + mid), f"a px inside the edge is not open: {ins} {mid} ({say})"
    assert not any(r["lit"] for r in out), f"a px past the edge is open: {out} ({say})"
    assert not any(r["onFloor"] for r in out), f"a click a px past the edge hits the floor of your space, which the picture does not show there: {out} ({say})"
    assert any(r["onFloor"] for r in mid), f"no click in the clear middle hits the floor you see: {mid} ({say})"
    assert not g.errors


REC_OPEN = """(() => { window.__bad = []; window.__n = 0; window.__on = true; const f = () => { const t = HdLook.win && HdLook.win.on > 0 ? HdLook.win.tiles : [];
  for (const [x, y, lo] of t) { const o = !!HdLook.openAt(x, y), l = HdLook.lit(x, y, lo); if (o !== l && __bad.length < 6) __bad.push([x, y, o, l, myPos().x]); }
  if (t.length) __n++; if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""


def test_the_open_tiles_follow_the_circle_over_the_land_as_you_walk(browser, server):
    """Walking along the room the body stays at the same px while the tiles slide under the circle: the set of open tiles (openAt) is on each drawn frame the circle's own answer (lit) for every tile of your space, not the
    set of where you began. Read on every frame the circle is open, from the first step to the sixth tile; the walk ends on the body's tile, not on a time."""
    g, x, y = _room(browser, server)
    say = g.js(SAY)
    g.js(REC_OPEN)
    g.page.keyboard.down("ArrowRight")
    g.until(f"myPos().x >= {x + 6}")
    g.page.keyboard.up("ArrowRight")
    g.until("!walking && !HdLook.busy")
    r = g.js("(() => { __on = false; return [__bad, __n]; })()")
    assert r[1] > 0 and not r[0], f"the open tiles are not the circle's answer on each frame, [x, y, openAt, lit, you at x] {r[0]} over {r[1]} frames ({say})"
    assert not g.errors


def test_a_mark_behind_a_hill_north_of_you_stays_hidden_with_the_circle_open_one_in_the_open_air_is_seen(browser, server):
    """The circle fades the land between the eye and you, never the land north of you: you in a lane between a hill south (your head hidden: the circle opens) and a hill
    north, a mark of the way on the far side of the north hill, on the screen inside the circle, is hidden (the land over it is drawn whole); one on your own floor is not.
    Read on the game's state, not a time: the circle fully open (OPEN), the marks asked of the way's own hider."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-2, -6, ["." * 5] * 8, levels=["33333"] * 3 + ["55555", "33333", "33333", "55555", "33333"])
    g.rpc("dev_teleport", x=x, y=y - 2, z=0)
    g.arrive()
    g.rest()
    g.wait(OPEN, 8000)
    far = f"WayShow.hides({x}, {y - 4}, 3)"
    state = g.js(SAY)
    assert g.js(far) is True and g.js(f"HdLook.lit({x}, {y - 4}, 3)") is True, (state, g.js(far), g.js(f"HdLook.lit({x}, {y - 4}, 3)"))
    assert g.js(f"WayShow.hides({x}, {y - 2}, 3)") is False, state
    under = f"WayShow.hides({x}, {y - 2}, 1)"
    assert g.js(under) is True and g.js(f"HdLook.lit({x}, {y - 2}, 1)") is True, (state, g.js(under))   # (a mark in the rock under your floor, in the circle: your floor is drawn whole)
