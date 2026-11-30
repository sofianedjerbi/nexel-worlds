"""Build mode: the land's x-ray window follows the cursor (#466; hd_level.js `aim`, hd.js, vox_land_space.js `pt.at`).
With the cursor's cell under the land (a cave, a room dug in a hill) the window opens round that cell's space as it does
round your body; with the cursor back in the open it shuts. The eye stays yours: its pitch does not move."""

from test_e2e_hd_behind import tidy
from test_e2e_hd_sun import hd


def held(g, want, state):
    """Until `want` holds, asked once a frame; a red says the whole state it read."""
    try:
        g.until(want)
    except AssertionError as e:
        raise AssertionError(f"{e}: {g.js(state)}") from None
    return g.js(state)


def test_in_build_mode_the_lands_window_opens_round_the_cursor_under_the_land_and_shuts_in_the_open(browser, server):
    g = hd(browser, server)                                                # (no hour set: the world's hour is the next test's too, and no px is read here)
    x, y = g.pos()
    g.stamp(3, -1, ["..."] * 3, levels=["000"] * 3, roofs=["444"] * 3)     # a room 3 x 3 under a hill four high, east of you: shut on all sides
    g.rest()
    room = [[x + i, y + j] for j in (-1, 0, 1) for i in (3, 4, 5)]
    state = (f"JSON.stringify({{aim: HdLook.aim, n: HdLook.win.n, a: HdLook.win.a, pitch: HdLook.cam.pitch, level: Build.on && Build.level(), "
             f"room: {room}.map(([i, j]) => HdLook.winAt(i, j)), you: HdLook.winAt({x}, {y}), me: myPos(), busy: HdLook.busy}})")
    win = f"{room}.map(([i, j]) => HdLook.winAt(i, j))"
    before = g.js("HdLook.cam.pitch")
    assert g.js("HdLook.win.a") == 0 and not any(g.js(win)), g.js(state)   # you in the open, no build mode: no window
    g.js(f"(() => {{ Build.toggle(true); Build.S.at = {{x: {x + 4}, y: {y}}}; Build.S.plane = 0; Build.S.deep = null; return 1; }})()")   # the cursor on the room's floor, its middle
    held(g, f"HdLook.win.a === 1 && !HdLook.busy && {win}.every((b) => b && b[0] === 0)", state)   # open round the cursor's cell: the whole room, from its floor
    assert g.js(f"HdLook.winAt({x}, {y})") is None and g.js("HdLook.cam.pitch") == before, g.js(state)   # not round you, and the eye is yours: no tilt
    g.js(f"(() => {{ Build.S.at = {{x: {x - 2}, y: {y}}}; Build.S.plane = Build.S.deep = null; return 1; }})()")   # back in the open
    held(g, f"HdLook.win.a === 0 && !HdLook.busy && !HdLook.aim && !{win}.some((b) => b)", state)   # shut again
    assert g.js("HdLook.cam.pitch") == before, g.js(state)
    g.js("Build.toggle(false)")
    tidy(g, x, y)
