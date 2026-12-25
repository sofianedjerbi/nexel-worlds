"""Walking behind a built wall and out keeps the eye's pitch (the owner, #729): the x-ray opens at the pitch you have."""
import pytest

from test_e2e_hd_behind import tidy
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
