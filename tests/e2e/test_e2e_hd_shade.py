"""A sun shade goes with the ground it lies on (#729): under the circle of sight's clear part the land and its shade are gone together."""
import pytest

from test_e2e_hd_sun import LIGHT, hd
from test_e2e_hd_xray import calm, quiet

pytestmark = pytest.mark.e2e


def test_behind_a_hill_the_shade_on_its_top_goes_where_the_circle_is_clear(browser, server):
    """#729: a shade lies on the ground it was cast on. You stand behind a hill, a mesa three levels higher standing on its top, its shade falling on the top
    south and west of it. Where the circle of sight is clear (HdLook.lens under .02) the hill's top is taken away, and its shade with it: those tiles are as light
    with the shadows on as off (within 8 of 500: the shade is 18 to 90 darker). Out of the circle (lens 1) the shade is there, on the same top, so the claim is not met on a shade that is not cast."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = ["4" * 21] * 5
    lv[1] = lv[2] = "4" * 9 + "999" + "4" * 9
    g.stamp(-10, 1, ["." * 21] * 5, levels=lv)
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    clear, shaded = [(x + dx, y + dy) for dy in (4, 5) for dx in (-1, 0, 1)], [(x - 3, y + 4), (x - 3, y + 5)]
    lens = [g.js(f"HdLook.lens({t[0]}, {t[1]}, 4)") for t in clear + shaded]
    assert all(v < .02 for v in lens[:6]) and all(v == 1 for v in lens[6:]), f"lens of the clear tiles, then the shaded: {lens}"
    out = []
    for much in (100, 0):
        g.js(f"setOpt('shadows', {much})")
        g.rest()
        out.append([g.js(LIGHT, [*t, 4]) for t in clear + shaded])
    g.js("setOpt('shadows', 100)")
    on, off = out
    assert all(abs(a - b) < 8 for a, b in zip(on[:6], off[:6])), f"the hill's top where the circle is clear, shadows on / off (x - x0, y - y0, light): {[(t[0] - x, t[1] - y, round(a), round(b)) for t, a, b in zip(clear, on, off)]}"
    assert all(b - a > 10 for a, b in zip(on[6:], off[6:])), f"the shade on the top out of the circle, on / off: {on[6:]} {off[6:]}"
