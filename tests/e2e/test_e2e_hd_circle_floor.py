"""The circle opens a block of land and shows the ground at your level under it, one rule for every block it opens (a step of one block, a hill of two or three): the cell at your floor level under the opened block is
solid land, so it has a top face at your level, painted as the ground you stand on. Without it the eye ran through the rock under your feet to whatever lay behind it: the meadow seven tiles north, a strip of grass
inside a circle of stone. Read by TILE: the land here is stone to the north edge of the stamp and the only green tile in the picture is the meadow beyond it, so a green px inside the circle, below your feet's row, is
a tile behind solid land. Read on the game's state (the circle at rest, the land at rest, the body on its tile), never after a time: it holds at 16 ms and at 200 ms frames."""
import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OPEN = "HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.rawHid"
SAY = "'share ' + HdLook.rawShare + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on + ' circle ' + JSON.stringify(HdLook.win.c)"
# the circle's px below the feet's row that are meadow-green: stone is grey, the meadow's grass is not
GREEN = """async ([x, y, z]) => { const frame = () => new Promise(requestAnimationFrame); await frame(); await frame();
  const k = cv.width / innerWidth, s = HdLook.screenOf(x, y, z), feet = Math.round(s[1] * k), m = cv.width / 320, c0 = HdLook.win.c, c = {x: c0.x * m, y: c0.y * m}, r = c0.r0 * m, seen = [];   // (the circle is in the 320 px wide picture's px)
  const d = HdLook.read(Math.max(0, Math.round(c.x - r)), Math.max(0, feet), Math.round(2 * r), Math.max(1, Math.round(c.y + r - feet)));
  let n = 0, all = 0, bx = [1e9, -1, 1e9, -1]; for (let j = 0; j < d.height; j++) for (let i = 0; i < d.width; i++) { const X = i - r, Y = Math.max(0, feet) + j - c.y; if (X * X + Y * Y > r * r || (Math.abs(i - s[0] * k + Math.round(c.x - r)) < 20 && j < 14)) continue; all++;   // (not the body's own px: its feet are on that row)
    const o = (j * d.width + i) * 4, R = d.data[o], G = d.data[o + 1], B = d.data[o + 2]; if (G > B + 40 && G > R - 10) { n++; const X2 = Math.round(c.x - r) + i, Y2 = feet + j; bx = [Math.min(bx[0], X2), Math.max(bx[1], X2), Math.min(bx[2], Y2), Math.max(bx[3], Y2)]; if (seen.length < 6) seen.push([Math.round(c.x - r) + i, feet + j, R, G, B]); } }
  return {n, all, bx, feet, c: [c.x, c.y, r], seen}; }"""


@pytest.mark.parametrize("hill", [6, 7, 8], ids=["one-block-terrace", "two-block-hill", "three-block-hill"])
def test_the_circle_over_a_stone_hill_shows_the_stone_under_it_never_the_meadow_behind(browser, server, hill):
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.js("HdLook.headMin = .5")
    g.stamp(-10, -10, ["." * 21] * 12, levels=["5" * 21] * 7 + [str(hill) * 21] * 5)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive()
    g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    g.rest()   # (the opening of the circle may make the land again: read it when that is done too)
    r = g.js(GREEN, [x + .5, y - 3.5, 5])
    say = g.js(SAY)
    assert r["all"] > 500 and r["n"] == 0, f"{r['n']} of {r['all']} px inside the circle below the feet are meadow green, the tile behind solid land: {r} ({say})"
    assert not g.errors
