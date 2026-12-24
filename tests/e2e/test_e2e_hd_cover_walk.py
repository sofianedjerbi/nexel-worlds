"""Walking behind a built wall and out keeps the eye's pitch (the owner, #729): the x-ray opens at the pitch you have."""
import pytest

from test_e2e_hd_behind import tidy
from test_e2e_hd_cover_px import set_up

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
