"""Under the open sky, land in front of you that hides you (#359 drew your outline through it, #281 kept the land whole in front of your legs): the
owner's one rule now (#729): land is blocks, and blocks that hide you open the x-ray, you whole in the window, the land round it whole. No outline."""

import pytest

from test_e2e_hd_behind import calm
from test_e2e_hd_cover_px import WHOLE, look
from test_e2e_hd_open_terrace import seed12  # noqa: F401 (the fixture: the owner's world, seed 12)
from test_e2e_hd_sun import hd

pytestmark = pytest.mark.e2e


def test_on_a_hillside_one_step_high_does_not_hide_you_so_no_window_and_you_show_whole(browser, seed12):  # noqa: F811
    """At the news clip's climb's end (13, -72, level 5) the step south of you (level 6) hides only 0.64 of you from the 36 degree eye (0.20 from the 58
    one; the rule is the whole body, MOST): blocks that do not hide you open nothing. No window (win.a 0), no outline or checker (hid 0), you whole
    as drawn: the same at 16 ms a frame as at 200 (read standing, the land at rest)."""
    g = hd(browser, seed12)
    try:
        calm(g)
        g.rpc("dev_teleport", x=13, y=-72, z=5)
        g.arrive()
        g.rest()
        g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")   # (the way out's marks and the keys' boxes are painted over these px)
        g.until("!HdLook.busy")
        n_you, shown, at, _o, drawn = look(g, lambda: None, WHOLE)
        state = g.js("JSON.stringify({a: HdLook.win.a, on: HdLook.win.on, ce: HdLook.win.ce, hid: HdLook.hid})")
        assert state == '{"a":0,"on":0,"ce":0,"hid":0}', f"blocks that hide only part of you open no window and no outline: {state}"
        assert n_you > 400 and shown == n_you, f"the step: {shown} of {n_you} px of you show (first not shown {at}; window {state}; drawn: {drawn})"
    finally:
        g.page.close()
