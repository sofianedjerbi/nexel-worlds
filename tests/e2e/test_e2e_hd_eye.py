"""The eye (hd.js: one source, the cover, one easing): out in the open it looks from the surface's pitch whatever the land's
shape round you; it tilts to look from above only while land covers or hides you. doben00 walking north across a dip one
level deep: the eye tilted to 58 and back within a second, the mountain south of him sliding up the screen and down, "like
the mountain is moving". Every frame: the pitch, and where a fixed tile of the land is on the screen."""

import pytest
from test_e2e_hd_sun import hd

# (one recorder at a time: each is numbered, and one that is not the last stops. The second walk's started before the first
#  walk's loop had seen it was off: both went on, two tiles' rows in one list, 886 and 428 px in the same frame: "the eye flips")
REC = """([fx, fy, fz]) => { window.__r = []; window.__on = true; const id = window.__id = (window.__id || 0) + 1; const f = () => { if (window.__id !== id) return; const e = ents.get('agent' + myId), a = HdLook.screenOf(fx + .5, fy + .5, fz);
  if (e && a) __r.push([+e.x.toFixed(3), +e.y.toFixed(3), +HdLook.cam.pitch.toFixed(2), +a[1].toFixed(1), HdLevel.cover.roof ? 1 : 0]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


def walk(g, key, done, mark):
    g.js(REC, mark)
    g.page.keyboard.down(key)
    g.wait(done, timeout=8000)
    g.page.keyboard.up(key)
    g.wait("!walking && !pred && !HdLook.busy", timeout=6000)
    g.sleep(700)
    r = g.js("(() => { __on = false; return __r; })()")
    return [b for a, b in zip(r, r[1:]) if b != a]               # (a frame a row: rAF ran twice a picture)


def turns(v):
    d = [b - a for a, b in zip(v, v[1:]) if abs(b - a) > .05]
    return sum(1 for a, b in zip(d, d[1:]) if a * b < 0)


def test_across_a_dip_the_eye_keeps_its_pitch_and_under_a_hill_it_tilts_once(browser, server):
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = g.pos()
    g.rpc("dev_col", tiles=[[x + i, y - 3] for i in range(-6, 7)], col=[-1])                # (a dip a level deep across the way, a tile wide)
    g.rpc("dev_col", tiles=[[x + i, y - j] for j in range(9, 14) for i in range(-3, 4)], col=[4])   # (north: a hill four high ...)
    g.rpc("dev_col", tiles=[[x, y - j] for j in range(9, 14)], col=[0, 2, 4])                # (... a tunnel into it at the meadow's level)
    g.rest()
    r = walk(g, "ArrowUp", f"myPos().y <= {y - 6}", [x + 3, y + 1, 0])
    assert len(r) > 15 and {q[2] for q in r} == {r[0][2]}, [q[2] for q in r]                # across the dip: one pitch, every frame
    dy = [b[3] - a[3] for a, b in zip(r, r[1:])]
    assert sum(v for v in dy if v < 0) > -12, dy                                             # the land does not slide back up the screen: only the eye's own level down the dip and up (it slid 16 px a frame, then back. All told, not a frame's: frames of a slow machine are uneven)
    r = walk(g, "ArrowUp", f"myPos().y <= {y - 11}", [x + 2, y - 7, 0])                      # into the tunnel
    p = [q[2] for q in r]
    assert p[-1] > p[0] + 10 and turns(p) == 0, p                                           # under the hill: the eye tilts up, once, never back
    assert sum(1 for a, b in zip(r, r[1:]) if a[4] != b[4]) == 1, [q[4] for q in r]           # (the cover comes once)
    back = [b[3] - a[3] for a, b in zip(r, r[1:]) if b[3] - a[3] < -2]
    assert not back, (back, [q[3] for q in r])                                               # the land goes on one way through the tilt: never back up the screen (a frame's step is as long as the frame: uneven on a slow machine)               # the land moves on smoothly through the tilt: no jolt from one frame to the next 
    assert not g.errors


@pytest.mark.parametrize("north", [1, 3])
def test_in_a_dip_a_level_deep_the_eye_comes_back_to_its_pitch_after_a_moment_of_cover(browser, server, north):
    """A dip a level deep hides .64 of you (its rim over your legs): no tilt (hd.js MOST). Once the eye looked from above,
    the hole's lower bar (PART, a quarter of you) held it there: one frame of cover in the dip (land coming in round you, a
    roof for a moment) and the eye stayed at 58 for as long as you stood in it (test_e2e_build_aim dip-11: 58 where 37).
    A moment of cover makes no hole, in a dip or at a wall's foot (land three levels up north of you, north=3): a hole is come into
    where the land hides you (MOST) or a roof covers you, never by the eye's tilt alone. When the cover goes, the eye comes back
    to the surface's pitch. (Two levels deep all round, the land hides 1.64 of you: the eye looks from above whatever came before.)"""
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = g.pos()
    g.rpc("dev_col", tiles=[[x + i, y + j] for i in range(-3, 4) for j in range(-3, 4) if (i, j) != (0, 0)], col=[1])   # (the meadow a level over you all round: a dip, you in it)
    g.rpc("dev_col", tiles=[[x, y]], col=[0])
    g.rpc("dev_col", tiles=[[x + i, y - j] for i in range(-3, 4) for j in (1, 2, 3)], col=[north])         # (north of you: the meadow, or a wall three levels up)
    g.rest()
    base = g.js("HdLook.cam.base")
    assert abs(g.js("HdLook.cam.pitch") - base) < .01, (g.js("HdLook.cam.pitch"), base)    # in the dip: the surface's pitch
    g.js("HdLook.force = 1")                                                                 # a moment of cover: the eye looks from above
    g.until(f"HdLook.cam.pitch === HdLook.steep && HdLook.cam.want === HdLook.steep")
    g.js("HdLook.force = null")
    g.rest()                                                                                 # (waits for the eye at rest: pitch at what it wants, not held by the hold alone)
    state = f"pitch {g.js('HdLook.cam.pitch')} want {g.js('HdLook.cam.want')} base {base} steep {g.js('HdLook.steep')} place {g.js('myPos()')} tops {[g.js(f'topAt({x + i}, {y + j})') for j in (-1, 0, 1) for i in (-1, 0, 1)]}"
    assert abs(g.js("HdLook.cam.pitch") - base) < .01, state                                 # back at the surface's pitch
    assert not g.errors
