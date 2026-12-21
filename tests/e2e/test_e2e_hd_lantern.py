"""#716, the owner's pick for the underground view: "Lantern". Under the land it is the dark of the earth whatever the
hour, in the window only (the land outside it is drawn as ever), the deeper the darker; your space stays dimly seen
all through it (DIM, hd_lamps.js: the whole cave you are in is read); your lantern lights it round you (whole to 3 tiles,
a tenth at 9); every
light placed (a fire, a campfire, a lit furnace, a torch) shows from afar, even outside your own light, and lights
the tiles round it; the day comes in at a way out. One light model for every px: the HD look's light picture
(hd_lamps.js hour), laid over the land as the night's is.
Each test lays a meadow TOP levels high and a tunnel through it, a level floor at 0 with three levels of air, west to
east along your row; the floor is read as the colour most of a row of px at a tile's middle has (BAND: the floor's own,
not a torch's or a body's), and its light as the sum of the three channels."""

import json

from test_e2e_hd_sun import hd
from test_e2e_hd_window import BAND, ROW

TOP = 8
WIDE = (1440, 810)                                              # (thirteen tiles east of you on the screen: 960 px show ten)


def tunnel(g, west, east, open_=()):
    """The meadow round you, and the tunnel from `west` to `east` tiles of you along your row; `open_`: tiles of it
    under the open sky (a way out). You on its floor at your own tile, once the window is open and the land at rest."""
    x, y = g.pos()
    g.stamp(-16, -6, ["." * 33] * 13, levels=[str(TOP) * 33] * 13)        # (wider than the tunnel: past the meadow its end is a way out)
    g.rest()
    g.rpc("dev_col", tiles=[[x + i, y] for i in range(west, east + 1) if i not in open_], col=[0, 3, TOP])
    if open_:
        g.rpc("dev_col", tiles=[[x + i, y] for i in open_], col=[0])
    g.rest()
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")   # (the way out's marks and the keys' boxes are painted over these px)
    g.rest()
    return x, y


def floor(g, x, y):
    """The light on the floor of tile (x, y) at level 0: [sum, colour, where on the screen]."""
    c, at = g.js(BAND, [x + .5, y + .6, 0, ROW]), g.js(f"HdLook.screenOf({x + .5}, {y + .6}, 0)")
    assert ROW < at[0] < g.js("innerWidth") - ROW and 0 < at[1] < g.js("innerHeight"), f"tile {x}, {y} is off the screen: {at}"
    return [sum(c), c, at]


def test_under_the_land_your_lantern_lights_your_space_the_rest_of_it_is_dim_the_land_outside_as_ever(browser, server):
    g = hd(browser, server, WIDE)
    g.hour(.3, still=True)                                                    # (the day's middle: none of it under the land)
    x, y = tunnel(g, -2, 12)
    near, far = floor(g, x + 1, y), floor(g, x + 10, y)                       # (a tile from you; ten, past your light)
    rock = g.js(BAND, [x + 4.5, y - 2.5, TOP, ROW]) + g.js(f"HdLook.screenOf({x + 4.5}, {y - 2.5}, {TOP})")   # (the meadow's top north of the tunnel: land outside your space, never cut, drawn as ever)
    said = "near, far, rock: " + json.dumps([near, far, rock])
    assert near[0] > 2.5 * far[0] + 30, "your lantern does not light your space: " + said   # (far: your space's dim floor, under half the lit one)
    assert 60 < far[0] < 150 and sum(rock[:3]) > 2 * far[0] and 0 < rock[3] < 1440 and 0 < rock[4] < 810, "your space past your light is not dim, or the land outside is not drawn as ever: " + said
    assert not g.errors


def test_a_torch_lights_the_tunnel_round_it_far_past_your_own_light(browser, server):
    g = hd(browser, server, WIDE)
    g.hour(.3, still=True)
    x, y = tunnel(g, -2, 13)
    before = floor(g, x + 11, y)                                              # (eleven tiles from you: your lantern's light ends at nine)
    g.give(torch=1)
    g.rpc("dev_teleport", x=x + 11, y=y, z=0)
    g.wait(f"(() => {{ const m = myPos(); return m.x === {x + 11} && m.y === {y}; }})()", timeout=8000)
    r = g.act("place", dir="E", item="torch")
    assert r and r.get("ok"), "the torch was not placed: " + json.dumps(r)
    g.wait(f"Light.fire(combAt({x + 12}, {y}) || '')", timeout=8000)
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait(f"(() => {{ const m = myPos(); return m.x === {x} && m.y === {y}; }})() && HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    g.rest()
    after = floor(g, x + 11, y)                                               # (the same floor, a tile from the torch)
    said = "before, after: " + json.dumps([before, after])
    assert after[0] > 1.6 * before[0] + 30, "the torch's light is not seen past your own: " + said
    assert not g.errors


def test_the_day_comes_in_at_a_way_out(browser, server):
    g = hd(browser, server, WIDE)
    x, y = tunnel(g, -8, 6, open_=(-8, -7))                                   # (its west end under the open sky: a way out, seven tiles from you)
    g.hour(.3, still=True)
    g.rest()
    day = floor(g, x - 7, y)
    g.hour(.95, still=True)                                                   # (the night: the way out as dark as your lantern leaves it)
    g.rest()
    night = floor(g, x - 7, y)
    said = "day, night: " + json.dumps([day, night])
    assert day[0] > 1.2 * night[0] + 60, "no daylight at the way out: " + said
    assert not g.errors


# the px of a box of the picture in the pale cold tone of a floor over your head as it was drawn, one px in two, its tiles
# edged .84, .9, 1 (vox_style_fs.js cold): the dotted strip along the cut's top. No other px round you is that pale and that blue
PALE = """([x0, y0, w, h]) => { const k = devicePixelRatio, d = HdLook.read(Math.round(x0 * k), Math.round(y0 * k), Math.round(w * k), Math.round(h * k)).data; let n = 0;
  for (let i = 0; i < d.length; i += 4) if (d[i] > 150 && d[i + 2] > 180 && d[i + 2] >= d[i]) n++; return n; }"""


# doben00's tunnel in caves round (-27, -3, -14), its columns (cells.js colAt: [solid top, air top, ...] from the bottom)
# 14 levels up, the land's top TOP: dug down under a stair passage, whose floor is over your head
DOBEN = {(-3, 0): [-1, 2], (-2, 0): [0, 3], (-1, 0): [0, 1, 2, 5], (0, 0): [0, 2, 3, 5], (1, 0): [1, 5], (2, 0): [2, 5], (3, 0): [3, 5],
         (-3, 1): [-1, 0], (-2, 1): [-1, 0, 1, 2], (-1, -1): [0, 1], (0, -1): [0, 1], (1, -1): [1, 3], (1, -2): [1, 2], (2, -2): [1, 2],
         (1, -3): [1, 2], (2, -3): [1, 2]}


def test_the_cut_over_your_space_has_one_clean_edge(browser, server):
    """Rule 1: the cut over your space has one edge. A floor of your space over your head (the passage you dug under)
    was drawn one px in two, its tiles edged pale, beside the land cut whole: part dotted, part solid. It is cut as
    the land is: no px in the picture round you is one px in two."""
    g = hd(browser, server, WIDE)
    g.hour(.3, still=True)
    x, y = g.pos()
    g.stamp(-16, -6, ["." * 33] * 13, levels=[str(TOP) * 33] * 13)
    g.rest()
    for (dx, dy), c in DOBEN.items():
        g.rpc("dev_col", tiles=[[x + dx, y + dy]], col=c + [TOP])
    g.rest()
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")
    g.rest()
    a, b = g.js(f"HdLook.screenOf({x - 3}, {y - 3}, 5)"), g.js(f"HdLook.screenOf({x + 4}, {y - 1}, 0)")   # (your space north of you and over your head; within your lantern's whole light, 3 tiles: no edge of its rings)
    box = [a[0], max(0, a[1]), b[0] - a[0], b[1] - max(0, a[1])]
    n = g.js(PALE, box)
    assert box[2] > 40 and box[3] > 40 and n < 8, f"the dotted strip over your space: {n} pale px in {box}; window: " + json.dumps(g.js("HdLook.win"))
    assert not g.errors
