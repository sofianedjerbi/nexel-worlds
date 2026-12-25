"""The circle opens a block of land and shows the ground at your level under it, one rule for every block it opens (a hill of two, three or four blocks over you): the cell at your floor level under the opened block is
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


@pytest.mark.parametrize("hill", [7, 8, 9], ids=["two-block-hill", "three-block-hill", "four-block-hill"])
def test_the_circle_over_a_stone_hill_shows_the_stone_under_it_never_the_meadow_behind(browser, server, hill):
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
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


def _cave(g):
    """A room of 9 by 4 dug in a stone mass at 4 (its floor at 1, two cells of air, the land over it at 4), rock five tiles deep north of it, all of dirt (brown): the only green tile in the picture is the meadow beyond the stamp."""
    g.stamp(-10, -10, ["," * 21] * 12, levels=["4" * 21] * 12)
    g.stamp(-4, -5, ["," * 9] * 4, levels=["1" * 9] * 4, roofs=["3" * 9] * 4, heads=["2" * 9] * 4)
    return -3, 1


def _house(g):
    """A house of 7 by 5 on flat stone at 5, a hill of 8 north of it, its door south."""
    g.stamp(-10, -10, ["," * 21] * 12, levels=["8" * 21] * 4 + ["5" * 21] * 8)
    g.stamp(-3, -6, ["WWWWWWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"], levels=["5" * 7] * 5)
    return -4, 5


@pytest.mark.parametrize("scene", [_cave, _house], ids=["cave-room", "house"])
def test_the_circle_in_a_cave_room_or_a_house_never_shows_the_tile_behind_solid_land(browser, server, scene):
    """The same by tile, from inside: the rock north of you is opened by the circle and what lies behind it (the meadow
    past the stone) is not seen through it, whether you stand under the open sky or under a roof."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    dy, z = scene(g)
    g.rpc("dev_teleport", x=x, y=y + dy, z=z)
    g.arrive()
    g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")   # (the way out's dashed block and the keys' boxes are painted over the land, inside the circle: the cream dashes of the way out's block read as green; only the land is read)
    g.rest()
    r = g.js(GREEN, [x + .5, y + dy + .5, z])
    say = g.js(SAY)
    assert r["all"] > 500 and r["n"] == 0, f"{r['n']} of {r['all']} px inside the circle below the feet are meadow green, the tile behind solid land: {r} ({say})"
    assert not g.errors
