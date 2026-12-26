"""Under the land, the floors on your way are seen (#716): the x-ray window shows, at each px, a floor of your space
where one is there, else the box nearest the eye (vox_style_win.js). At the foot of a stair, a passage
turning north beside its tall last tread: the rock over the passage's ceiling, the tread's north wall, lay over the
passage's floors (the window's depth was the box nearest the eye: the tread's); now those floors are seen. No land is cut
away for it: what shows is the floors' own px. And the torch you put beside you stays seen while you stand there (the owner: lights stay
visible): what stands in your space is left out only for the nearest box the eye sees, not for a floor shown behind it."""

from test_e2e_hd_stair import spot
from test_e2e_hd_sun import hd
from test_e2e_hd_trench import calm, warm

lum = lambda c: c[0] + c[1] + c[2]


def foot(g):
    """A meadow at 0; under it: you on a floor at -6 (air to -4); just east the stair's last tread, its floor at -5, open up to -1
    (the stair comes down over it); from that tread a passage goes north, floor -5, air to -3. -> (x, y): your tile"""
    x, y = g.pos()
    g.stamp(-6, -7, ["." * 13] * 12)
    g.rest()
    g.rpc("dev_col", tiles=[[x, y]], col=[-6, -4, 0])
    g.rpc("dev_col", tiles=[[x + 1, y]], col=[-5, -1, 0])
    g.rpc("dev_col", tiles=[[x + 2, y]], col=[-3, -1, 0])
    g.rpc("dev_col", tiles=[[x + 1, y - j] for j in (1, 2, 3)], col=[-5, -3, 0])
    g.rest()
    return x, y


def test_at_the_foot_of_a_stair_the_next_floors_of_the_passage_beside_it_are_seen(browser, server):
    g = hd(browser, server)
    calm(g)
    g.js("Target.off = true")                                                       # (the keys' boxes lie on the floors read here: target.js)
    x, y = foot(g)
    try:
        g.rpc("dev_teleport", x=x, y=y, z=-6)
        g.arrive()
        g.wait(f"HdLook.win.a === 1 && !HdLook.busy && HdLook.level[1] === -6 && [[{x + 1}, {y}], [{x + 1}, {y - 1}], [{x + 1}, {y - 2}]].every(([a, b]) => HdLook.win.tiles.some((t) => t[0] === a && t[1] === b))", timeout=8000)   # (#729: the window is the circle's reach now, not 6 tiles of the passage: the floors read here are in it)
        g.js("(() => { WayShow.paint = () => {}; return 1; })()")
        g.rest()
        tread = spot(g, x + 1.5, y + .5, -5)                                        # the tread east of you: a floor of your space, seen
        way = {j: spot(g, x + 1.5, y - j + .5, -5) for j in (1, 2)}                  # the passage's next two floors north of it
        state = f"place {g.js('myPos()')} tread {tread} way {way} win {g.js('HdLook.win.tiles')}"
        assert warm(tread), state
        assert all(warm(c) and lum(c) > lum(tread) * .7 for c in way.values()), state   # floors, as lit as the tread or nearly: not the tread's wall of rock over them
        assert not g.errors
    finally:
        g.stamp(-6, -7, ["." * 13] * 12)                                            # (the land laid back flat for the tests after this one)


# the torch's flame px in its tile's screen box, on every frame from now: window._fl gets one count a frame
FLAME = """([x, y, z]) => { const k = devicePixelRatio, c = [];
  for (const i of [0, 1]) for (const j of [0, 1]) for (const h of [0, 2]) c.push(HdLook.screenOf(x + i, y + j, z + h));
  const x0 = Math.floor(Math.min(...c.map((p) => p[0])) * k), y0 = Math.floor(Math.min(...c.map((p) => p[1])) * k);
  const w = Math.ceil(Math.max(...c.map((p) => p[0])) * k) - x0, h = Math.ceil(Math.max(...c.map((p) => p[1])) * k) - y0;
  const count = () => { const d = HdLook.read(x0, y0, w, h).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 180 && d[i] - d[i + 2] > 90) n++; return n; };
  window._fl = []; const f0 = frame; frame = function (now) { f0(now); window._fl.push(count()); }; return [x0, y0, w, h]; }"""


def torch_stays(g, x, y, z, place):
    g.rpc("dev_teleport", x=x, y=y, z=z)
    g.arrive()
    g.wait(f"HdLook.win.a === 1 && !HdLook.busy && HdLook.level[1] === {z}", timeout=8000)
    g.give(torch=2)
    assert g.act("place", dir="W", item="torch").get("ok")
    g.wait(f"HdLook.stands().some((s) => s[0] === {x - 1} && s[1] === {y})", timeout=8000)
    g.js("(() => { WayShow.paint = () => {}; return 1; })()")
    g.rest()
    box = g.js(FLAME, [x - 1, y, z])
    g.until("window._fl.length >= 60")
    fl = g.js("window._fl")
    state = f"{place}: place {g.js('myPos()')} torch {[x - 1, y, z]} box {box} flame px a frame {fl} stands {g.js('HdLook.stands()')} win {g.js('HdLook.win.tiles')}"
    g.js("(() => { frame = window._f0 || frame; return 1; })()")
    assert min(fl) > 0, state                                                       # the flame on every frame you stand there


def test_the_torch_you_put_beside_you_stays_seen_at_the_foot_of_the_stair_and_in_a_mine(browser, server):
    g = hd(browser, server)
    calm(g)
    g.js("Target.off = true")
    g.js("window._f0 = frame")
    x, y = foot(g)
    try:
        g.rpc("dev_col", tiles=[[x - 1, y], [x - 1, y - 1]], col=[-6, -5, 0])       # west of you: a low niche, and one behind it (a floor shown behind the torch)
        g.rest()
        torch_stays(g, x, y, -6, "stair foot")
        g.stamp(-6, -7, ["." * 13] * 12)
        g.rest()
        g.rpc("dev_col", tiles=[[x + i, y] for i in range(-4, 5)], col=[-4, -2, 0])  # a mine: a tunnel east-west, floor -4, air to -2, the meadow over it
        g.rest()
        torch_stays(g, x, y, -4, "mine")
        assert not g.errors
    finally:
        g.stamp(-6, -7, ["." * 13] * 12)
