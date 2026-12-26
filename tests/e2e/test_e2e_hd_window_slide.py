"""The x-ray window's box slides with your body: one width on every drawn frame behind a ridge, a wall; a house's doorways show one small box round you, no second hole (the owner, #729)."""
import pytest

from test_e2e_hd import PUT
from test_e2e_hd_behind import tidy
from test_e2e_hd_cover_px import set_up
from test_e2e_hd_ridge_walk import RIDGE, WALL, lay

pytestmark = pytest.mark.e2e

# a frame: the body's x, y, the share of it seen, how open the window is, and the boxes of the mask as they are drawn (x, y, lo, hi)
REC = """(() => { window.__r = []; window.__on = true; const f = () => { const e = ents.get('agent' + myId); if (e) __r.push([e.x, e.y, HdLook.catSeen(), HdLook.win.a, HdLook.win.boxes.map((t) => t.slice(0, 4))]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""
HOUSE = ["WWW+WWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"]      # seven wide, five deep: a door in the south wall and one in the north, a floor inside, a roof over all of it


def walk(g, key, until):
    g.js(REC)
    g.page.keyboard.down(key)
    g.wait(until, timeout=30000)
    g.page.keyboard.up(key)
    g.rest()
    return g.js("(() => { __on = false; return __r; })()")


@pytest.mark.parametrize("name, spec, span", [("ridge", RIDGE, (-3, 6)), ("wall", WALL, (-2, 2))])
@pytest.mark.parametrize("east", [True, False])
def test_behind_a_ridge_or_a_wall_the_opening_keeps_one_width_and_slides_with_you(browser, server, name, spec, span, east):
    """On every drawn frame with the window open, its boxes span one tile whatever your x, and sit on your body (not on the tile's edges)."""
    g, x, y = set_up(browser, server)
    lay(g, spec)
    a, b = x + span[0], x + span[1]
    g.rpc("dev_teleport", x=(a - 3) if east else (b + 3), y=y, z=0)
    g.arrive()
    g.rest()
    got = walk(g, "ArrowRight" if east else "ArrowLeft", f"ents.get('agent' + myId).x {'>=' if east else '<='} {(b + 3) if east else (a - 3)}")
    tidy(g, x, y)
    open_ = [r for r in got if r[3] > .99 and r[4] and a <= r[0] <= b]
    wide = [[round(r[0] - x, 2), round(max(t[0] for t in r[4]) + 1 - min(t[0] for t in r[4]), 2), round(min(t[0] for t in r[4]) - r[0], 2)] for r in open_]
    bad = [w for w in wide if abs(w[1] - 1) > .01 or abs(w[2]) > .3]
    assert len(open_) > 8 and not bad, f"{name} {'east' if east else 'west'}: (x - x0, width of the opening, its left edge - your x) off on {len(bad)} of {len(open_)} frames: {bad[:12]}; all: {wide[::4]}"


def house(g, x, y):
    x0, y0 = x - 3, y - 9
    g.stamp(-3, -9, HOUSE)
    g.rpc("dev_give", items={"roof": 40})
    cells = [[x0 + i, y0 + j, 3, "roof"] for j in range(4, -1, -1) for i in range(7)]
    assert g.js(PUT, [cells, [[x0 + i, y0 + j, 0] for j in (1, 2, 3) for i in range(1, 6)]]) == []
    return x0, y0


def test_walking_through_a_house_the_doorways_show_one_small_box_round_you(browser, server):
    """In by the front door and out by the back, every drawn frame: you are seen (> .9 of your px), and the mask is either the one box round your body (a level or two high)
    or the room's own tiles once it has opened: never two or three tiles (a second hole), never a tall slot."""
    g, x, y = set_up(browser, server)
    x0, y0 = house(g, x, y)
    g.rpc("dev_teleport", x=x0 + 3, y=y0 + 8, z=0)
    g.arrive()
    g.rest()
    got = walk(g, "ArrowUp", f"ents.get('agent' + myId).y <= {y0 - 3}")
    tidy(g, x, y)
    under = [r for r in got if r[3] > 0 and r[4] and y0 - 1 <= r[1] <= y0 + 6]
    room = 12      # (the room's tiles, three by five: fewer than that is the box round you)

    def shape(r):
        if len(r[4]) == 1:
            t = r[4][0]
            return abs(t[0] - r[0]) < .3 and abs(t[1] - r[1]) < .3 and t[3] - t[2] <= 3
        return len(r[4]) >= room
    bad = [[round(r[0] - x0, 2), round(r[1] - y0, 2), round(r[2], 2), round(r[3], 1), [[round(c - o, 2) for c, o in zip(t[:2], (x0, y0))] + t[2:] for t in r[4]][:6]] for r in under if not shape(r) or r[2] <= .9]
    assert len(under) > 8 and not bad, f"(x - x0, y - y0, seen, window, boxes) off on {len(bad)} of {len(under)} frames: {bad[:10]}"
