"""Behind a one-block step with the circle open (the hill of two blocks south of you hides your head, so the circle is open), the circle opens the step like any other block: inside it not one px is the step's, you see the ground you stand on (the
same px as with the step not there); far outside it the step is drawn as ever, and a hill of two blocks is as before. Read on the game's state (the circle at rest, the body on its tile), never after a time: it holds at 16 ms and at 200 ms frames."""
import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OPEN = "HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.rawHid"
SAY = "'share ' + HdLook.rawShare + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on + ' kind ' + HdLook.win.kind"
# the strip you walk (level 3), the step (4) south of it, the step (4) south of it from the row y-3 on, and in its two first rows a block of hill (5, two over the strip, five tiles wide) in your line, which hides your head: its far edge line is the row between the strip and the step
ROWS = 6
NEAR = [-1, 1]   # (inside the clear radius, 24 art px: a px in the fading edge past it is mixed with the step by the circle's own share)
FAR = [-8, -7, 7, 8]


def picture(browser, server, near, far):
    """The picture behind the strip's step with the circle at rest: the px along the step's far edge line, and the page's words. `near` is the level of the step's tiles in the circle's reach (the row next to you,
    seven tiles wide), `far` the level of the rest of the step; a hill of two blocks, five tiles wide, two rows behind it hides your head."""
    g, x, y = set_up(browser, server)   # (a page of its own: the circle opens on the land as stamped, not from the last picture's)
    g.hour(.375, still=True)
    row = str(far) * 6 + str(near) * 9 + str(far) * 6
    hill = str(far) * 8 + "55555" + str(far) * 8
    g.stamp(-10, -10, ["." * 21] * 12, levels=["3" * 21] * 7 + [row] + [hill] * 2 + [str(far) * 21] * 2)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive()
    g.rest()
    g.until(OPEN)   # (the hill hides your head in every picture: the circle is open in all)
    g.until("!HdLook.busy")
    pts = [[x + dx + .5, y - 3 + k / 24, 4] for dx in NEAR + FAR for k in range(-2, 4)]
    out = g.snap(pts, say=SAY)
    assert not g.errors
    g.page.close()   # (the next picture's page starts from the land as stamped)
    return out


def test_behind_a_one_block_step_the_open_circle_shows_the_ground_not_the_step(browser, server):
    with_step, w = picture(browser, server, 4, 4)
    no_near, _ = picture(browser, server, 3, 4)      # (the same land but the step in the circle's reach: not there)
    flat, _ = picture(browser, server, 3, 3)
    n = len(NEAR) * ROWS
    assert with_step[:n] == no_near[:n], f"inside the circle the step's px stay: with the step {with_step[:n]}, without {no_near[:n]} ({w})"
    assert with_step[n:] != flat[n:], f"far outside the circle the step is not drawn: with it {with_step[n:]}, without {flat[n:]} ({w})"
