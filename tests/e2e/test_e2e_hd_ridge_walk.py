"""Walking behind a ridge or a wall shows you whole on every drawn frame, and the window's dark never rises over the ridge's top (the owner, #729)."""
import pytest

from test_e2e_hd_behind import tidy
from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e

REC = """(() => { window.__r = []; window.__on = true; const f = () => { const e = ents.get('agent' + myId); if (e) __r.push([e.x, HdLook.catSeen(), HdLook.win.a, HdLook.making ? 1 : 0, HdLook.win.tiles.map((t) => t.slice(0, 4).join(':')).join(' ')]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""
# the px of the game's canvas that are near black, in a band over your column from the top of the screen to your head: sky, rock and leaves are never that dark; the window's dark of the earth is
DARK = """(() => { const k = devicePixelRatio, w = Math.round(120 * k), x = Math.round(innerWidth * k / 2 - w / 2), h = Math.round(innerHeight * k * .4), d = HdLook.read(x, 0, w, h).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 0 && Math.max(d[i], d[i + 1], d[i + 2]) < 60) n++; return n; })()"""

RIDGE = (-3, 1, ["." * 10], ["4444444444"])
WALL = (-2, 1, ["WWWWW"], None)
ROOF = (-2, -1, ["........."] * 3, ["444444444", "000000000", "444444444"], ["000000000", "444444444", "000000000"])      # a way through a hill four high, nine long, open at both ends (what lies over its floor is the roof)


def lay(g, spec):
    ox, oy, rows, levels, *roofs = spec
    if roofs:
        g.stamp(ox, oy, rows, levels=levels, roofs=roofs[0])
    elif levels:
        g.stamp(ox, oy, rows, levels=levels)
    else:
        g.stamp(ox, oy, rows)


@pytest.mark.parametrize("name, spec, span", [("ridge", RIDGE, (-3, 6)), ("wall", WALL, (-2, 2)), ("roof", ROOF, (-2, 6))])
@pytest.mark.parametrize("east", [True, False])
def test_walking_behind_a_ridge_a_wall_or_a_roof_you_are_seen_whole_on_every_drawn_frame(browser, server, name, spec, span, east):
    """From fully behind to coming out, both ways (stepped clock: the same whatever a frame takes): the share of your px the screen shows (HdLook.catSeen) is over
    .9 on every drawn frame while your body is over the thing's span or at its end, the window open while behind: the opening follows your body, not your tile."""
    g, x, y = set_up(browser, server)
    lay(g, spec)
    a, b = x + span[0], x + span[1]
    g.rpc("dev_teleport", x=(a - 3) if east else (b + 3), y=y, z=0)
    g.arrive()
    g.rest()
    g.js(REC)
    g.page.keyboard.down("ArrowRight" if east else "ArrowLeft")
    g.wait(f"ents.get('agent' + myId).x {'>=' if east else '<='} {(b + 3) if east else (a - 3)}", timeout=20000)
    g.page.keyboard.up("ArrowRight" if east else "ArrowLeft")
    g.rest()
    got = g.js("(() => { __on = false; return __r; })()")
    tidy(g, x, y)
    under = [r for r in got if a - 1 <= r[0] <= b + 1]
    bad = [[round(r[0] - x, 2), round(r[1], 2), round(r[2], 1), r[3], r[4]] for r in under if r[1] <= .9]
    assert len(under) > 8 and not bad, f"{name} {'east' if east else 'west'}: seen <= .9 on {len(bad)} of {len(under)} frames at (x - x0, seen, window, land being made, window tiles): {bad[:12]}; every frame: {[[round(r[0] - x, 1), r[1], round(r[2], 1)] for r in got[::5]]}"


def test_behind_a_ridge_the_window_dark_never_rises_above_the_ridge_top(browser, server):
    """The opening's far end is under the ridge's top line, and the screen shows no near-black px over your head, on your tile's middle."""
    g, x, y = set_up(browser, server)
    lay(g, RIDGE)
    g.page.set_viewport_size({"width": 720, "height": 450})
    g.rpc("dev_teleport", x=x + 3, y=y, z=0)
    g.arrive()
    g.rest()
    g.wait("HdLook.win.a > .99")
    top = g.js("Math.max(...HdLook.win.tiles.map((t) => t[3]))")
    n = g.js(DARK)
    tidy(g, x, y)
    assert top < 4 and n == 0, f"window top level {top} (the ridge top is level 4); near-black px over your head: {n}"
