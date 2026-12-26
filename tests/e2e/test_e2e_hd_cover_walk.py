"""Walking behind a built wall and out keeps the eye's pitch (the owner, #729): the x-ray opens at the pitch you have."""
import pytest

from test_e2e_hd_behind import go, tidy
from test_e2e_hd_cover_px import ON_TOP, set_up

pytestmark = pytest.mark.e2e

REC = """(() => { window.__r = []; window.__on = true; const f = () => { const e = ents.get('agent' + myId); if (e) __r.push([e.x, HdLook.cam.pitch, HdLook.win.a]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""


def test_walking_behind_a_house_wall_and_out_the_eye_keeps_its_pitch_on_every_frame(browser, server):
    """A built wall opens the x-ray at the pitch you have (the owner, #729): behind it and out of it the eye never tilts (a hill tilts it, a wall does not: today
    none). Every frame of a walk along the wall's north side carries the one pitch, and the window was open while you were behind it."""
    g, x, y = set_up(browser, server)
    g.stamp(-2, 1, ["WWWWW"])
    g.rpc("dev_teleport", x=x - 6, y=y, z=0)
    g.arrive()
    g.rest()
    g.js(REC)
    g.page.keyboard.down("ArrowRight")
    g.wait(f"ents.get('agent' + myId).x >= {x + 6}", timeout=15000)
    g.page.keyboard.up("ArrowRight")
    g.rest()
    got = g.js("(() => { __on = false; return __r; })()")
    tidy(g, x, y)
    pitches = sorted({round(r[1], 3) for r in got})
    assert len(pitches) == 1, f"pitch moved while walking behind a wall: {pitches} over {len(got)} frames (x, pitch, window: {[[round(r[0], 1), round(r[1], 1), r[2]] for r in got[::6]]})"
    assert any(r[2] > .5 for r in got), f"the window never opened behind the wall: {[round(r[2], 1) for r in got[::6]]}"


@pytest.mark.parametrize("name", ["tree", "cow"])
@pytest.mark.parametrize("column, drawn", [(0, False), (1, False), (5, True)])
def test_a_thing_on_the_hill_you_are_behind_is_hidden_in_the_circle_and_drawn_outside_it(browser, server, name, column, drawn):
    """The one x-ray rule (the owner, #729): the circle of sight sees through the blocks of its own reach, and what stands on them goes with them ("what stands on blocks seen through is not
    drawn at all while the block under it is inside the circle, whole, never half"). A tree or a cow on your column or the next (inside the circle) is in no frame's list while the window
    is open or opening; five columns aside (outside it, blocks drawn solid) it is in every frame's list, whole. (The old claim, the next column drawn, was the window of your column alone:
    gone with it.) Read on every drawn frame (stepped clock, the same whatever a frame takes), from the hill's raising to the window whole."""
    g, x, y = set_up(browser, server)
    g.js("(() => { HdLook.freeze = performance.now(); return 1; })()")
    g.stamp(-1, 1, ["." * 8], levels=["2" * 8])
    if name == "tree":
        g.stamp(-1 + 1 + column, 1, ["T"], levels=["2"])
    else:
        g.spawn("cow", column, 1, still=100000)
    tiles = [[x + column, y + 1]]
    opened, listed, through = 0, [], []
    for _ in range(40):
        g.frames(1)
        if g.js("HdLook.win.a") > 0:
            opened += 1
            listed.append(g.js(ON_TOP, [tiles, None]))
            through.append(bool(listed[-1]) and g.js(f"HdLook.lens({x + column + .5}, {y + 1.5}, 2)") < .5)   # (listed while the circle drawn is clear on its tile: a frame of it is a half-seen thing)
    shown = sum(1 for e in listed if e)
    lens = g.js(f"HdLook.lens({x + column + .5}, {y + 1.5}, 2)")
    g.js("(() => { HdLook.freeze = undefined; return 1; })()")
    tidy(g, x, y)
    assert opened > 5, f"the window opened on {opened} frames"
    assert not any(through), f"{name} on column +{column}: listed on {sum(through)} frames where the circle drawn is clear on its tile (frames with the window open: {opened}, first listed {listed[:1]})"
    assert (shown == opened) if drawn else (shown == 0), f"{name} on column +{column}: drawn on {shown} of {opened} frames with the window open (first {listed[:1]}; the circle on its tile: {lens})"


@pytest.mark.parametrize("name", ["tree", "cow"])
def test_a_thing_on_the_hill_stays_hidden_while_the_circle_shuts_and_comes_back_with_the_land(browser, server, name):
    """The other end of the one x-ray rule (#729): the window turns off at once (win.on 0) and the circle takes its 0.15 s to shut (win.ce falls). What stands on the hill is hidden with its block while any of the
    circle is open on its tile, so it comes back only as the land does: on no drawn frame is it listed while the circle on its tile (HdLook.lens) is under .5. The window is turned off in place
    (HdLook.nowin, the hill stays over you), so the circle's centre does not move and the lens on the tile is the circle's own. Read on every drawn frame (stepped clock: the same whatever a frame takes)."""
    g, x, y = set_up(browser, server)
    g.js("(() => { HdLook.freeze = performance.now(); return 1; })()")
    g.stamp(-1, 1, ["." * 8], levels=["2" * 8])
    if name == "tree":
        g.stamp(0, 1, ["T"], levels=["2"])
    else:
        g.spawn("cow", 0, 1, still=100000)
    g.until("HdLook.win.ce > .999 && HdLook.win.on > .999 && !HdLook.busy")
    tiles = [[x, y + 1]]
    g.js("HdLook.nowin = true")
    rows = []
    for _ in range(40):
        g.frames(1)
        rows.append((g.js("[HdLook.win.on, HdLook.win.ce, HdLook.lens(%d.5, %d.5, 2)]" % (x, y + 1)), bool(g.js(ON_TOP, [tiles, None]))))
    g.js("(() => { HdLook.nowin = false; HdLook.freeze = undefined; return 1; })()")
    tidy(g, x, y)
    bad = [r for r in rows if r[1] and r[0][2] < .5]
    assert any(r[0][1] > 0 for r in rows), f"the circle never was open: {rows[:3]}"
    assert any(r[1] for r in rows) and not bad, f"{name}: listed on {len(bad)} frames while the circle on its tile was open (on, ce, lens; listed): first {bad[:3]}; the first frames {rows[:6]}"


@pytest.mark.parametrize("name", ["tree", "cow"])
def test_a_thing_on_the_hill_is_hidden_on_the_first_frame_the_circle_opens(browser, server, name):
    """The opening end of the same rule, forced (#731): the window is turned on in place (HdLook.nowin off, the hill stays over you), and on every drawn frame the thing is listed only while the circle
    on its tile (HdLook.lens) is over .5: the list of what stands and the picture read one opening, the first frame the circle's ce goes over 0 too (stepped clock, frames and time held: the same whatever a frame takes)."""
    g, x, y = set_up(browser, server)
    g.js("(() => { HdLook.freeze = performance.now(); HdLook.nowin = true; return 1; })()")
    g.stamp(-1, 1, ["." * 8], levels=["2" * 8])
    if name == "tree":
        g.stamp(0, 1, ["T"], levels=["2"])
    else:
        g.spawn("cow", 0, 1, still=100000)
    g.until("HdLook.win.ce === 0 && HdLook.win.a === 0 && !HdLook.busy")
    tiles = [[x, y + 1]]
    g.js("HdLook.nowin = false")
    rows = []
    for _ in range(40):
        g.frames(1)
        rows.append((g.js("[HdLook.win.on, HdLook.win.ce, HdLook.lens(%d.5, %d.5, 2)]" % (x, y + 1)), bool(g.js(ON_TOP, [tiles, None]))))
    g.js("(() => { HdLook.freeze = undefined; return 1; })()")
    tidy(g, x, y)
    bad = [r for r in rows if r[1] and r[0][2] < .5]
    assert any(r[0][1] > .999 for r in rows) and not rows[-1][1], f"{name}: the circle never opened whole, or the thing is still listed at the end: {rows[-3:]}"
    assert not bad, f"{name}: listed on {len(bad)} frames while the circle on its tile was open (on, ce, lens; listed): first {bad[:3]}; the first frames {rows[:6]}"


@pytest.mark.parametrize("name", ["tree", "cow"])
def test_a_thing_on_the_meadow_over_your_room_stays_hidden_while_the_circle_shuts(browser, server, name):
    """The shutting end of the one x-ray rule, for a room under the meadow (#729): the window's tiles stay after the shut and win.on is 0 at once, while the circle takes its 0.15 s to fall.
    A tree or a cow on the meadow over you is in no frame's list while the circle on its tile (HdLook.lens) is under .5, on every drawn frame of the shutting (stepped clock, time held: the
    same whatever a frame takes). The circle is shut in place (HdLook.nowin), you stay in the room."""
    g, x, y = set_up(browser, server)
    if name == "tree":
        g.stamp(1, 1, ["T"])
    else:
        g.spawn("cow", 1, 1, still=100000)
    g.rpc("dev_col", tiles=[[x + i, y + j] for j in range(-2, 3) for i in range(-3, 4)], col=[-2, -1, 0])
    go(g, x + 1, y + 1, -2, "HdLook.win.ce > .999 && HdLook.win.on > .999 && !HdLook.busy")
    g.js("(() => { HdLook.freeze = performance.now(); HdLook.nowin = true; return 1; })()")
    tiles = [[x + 1, y + 1]]
    rows = []
    for _ in range(40):
        g.frames(1)
        rows.append((g.js("[HdLook.win.on, HdLook.win.ce, HdLook.lens(%d.5, %d.5, 0)]" % (x + 1, y + 1)), bool(g.js(ON_TOP, [tiles, None]))))
    g.js("(() => { HdLook.nowin = false; HdLook.freeze = undefined; return 1; })()")
    tidy(g, x, y)
    bad = [r for r in rows if r[1] and r[0][2] < .5]
    assert any(r[0][1] > 0 for r in rows), f"the circle never was open: {rows[:3]}"
    assert any(r[0][2] < .5 for r in rows), f"the circle never was clear on the meadow's tile (nothing to prove): {rows[:6]}"
    assert rows[-1][1], f"{name}: not listed at the end, the thing is gone (it must come back with the land): {rows[-3:]}"
    assert not bad, f"{name}: listed on {len(bad)} frames while the circle on its tile was open (on, ce, lens; listed): first {bad[:3]}; the first frames {rows[:6]}"
