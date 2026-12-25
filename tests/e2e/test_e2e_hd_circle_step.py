"""Behind a one-block step with the circle open (the head's share the owner may choose: HdLook.headMin .5), the circle opens the step like any other block: inside it not one px is the step's, you see the ground you stand on (the
same px as with the step not there); far outside it the step is drawn as ever, and a hill of two blocks is as before. Read on the game's state (the circle at rest, the body on its tile), never after a time: it holds at 16 ms and at 200 ms frames."""
import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OPEN = "HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.rawHid"
SAY = "'share ' + HdLook.rawShare + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on + ' kind ' + HdLook.win.kind"
# the strip you walk (level 3), the step (4) south of it from the row north of the edge on: its far edge line is the row between
ROWS = 6
NEAR = [-1, 1]   # (inside the clear radius, 24 art px: a px in the fading edge past it is mixed with the step by the circle's own share)
FAR = [-8, -7, 7, 8]


def picture(g, x, y, step):
    """The picture behind the strip's step (or the same land with no step) with the circle at rest: the px along the step's far edge line, and the page's words."""
    g.stamp(-10, -10, ["." * 21] * 12, levels=["3" * 21] * 7 + [("4" if step else "3") * 21] * 5)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive()
    g.rest()
    if step:
        g.until(OPEN)
    g.until("!HdLook.busy")
    pts = [[x + dx + .5, y - 3 + k / 24, 4] for dx in NEAR + FAR for k in range(-2, 4)]
    return g.snap(pts, say=SAY)


def test_behind_a_one_block_step_the_open_circle_shows_the_ground_not_the_step(browser, server):
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.js("HdLook.headMin = .5")
    with_step, w = picture(g, x, y, True)
    flat, _ = picture(g, x, y, False)
    n = len(NEAR) * ROWS
    assert with_step[:n] == flat[:n], f"inside the circle the step's px stay: with the step {with_step[:n]}, without {flat[:n]} ({w})"
    assert with_step[n:] != flat[n:], f"far outside the circle the step is not drawn: with it {with_step[n:]}, without {flat[n:]} ({w})"
    assert not g.errors
