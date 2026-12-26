"""The circle of sight's look in the HD view (vox_style_glsl.js lens, vox_style_win.js, vox_style_land.js): one circle round you, the land clear to 24 art px from it and
gone at 48, the cave floor in it and the land's own outside it (the window's data, HdLook.winAt, is your space within SIGHT tiles); its fading edge in whole art px, no checker; under the open sky no dark arc at its top (a gorge's far cliff); a pit's floor shaded by its own walls, no
flat squares of corner shade; down a passage a level floor has no band across it, a step up shows its riser, a step down its lip. (Before #729 the window was your WHOLE space, a cave's every branch as far as the screen goes.)"""

import pages
from test_e2e_hd_sun import LIGHT, hd
from test_e2e_hd_window import PX

# the picture with the window and without it (HdLook.nowin): which px it changes, in the box of CSS px [x0, y0, x1, y1] -> rows of 0/1.
# Without it twice, before and after: a px that changes between those two changes by itself (the land still made, water), not by the
# window, and is not counted (#138: once a whole earth face, 1287 px, came between the two pictures). Each when the look is not busy.
CHANGED = """async ([x0, y0, x1, y1]) => { const k = devicePixelRatio, X0 = Math.round(x0 * k), Y0 = Math.round(y0 * k), W = Math.round((x1 - x0) * k), H = Math.round((y1 - y0) * k), frame = () => new Promise(requestAnimationFrame);
  const shot = async (off) => { HdLook.nowin = off; for (let i = 0; i < 90 && (HdLook.win.a !== (off ? 0 : 1) || HdLook.busy); i++) await frame(); for (let i = 0; i < 4; i++) await frame(); return HdLook.read(X0, Y0, W, H).data; };
  const a = await shot(true), b = await shot(false), c = await shot(true), rows = [], diff = (p, q, i) => Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 30;
  HdLook.nowin = false; for (let i = 0; i < 90 && HdLook.win.a !== 1; i++) await frame();
  for (let y = 0; y < H; y++) { let r = ""; for (let x = 0; x < W; x++) { const i = 4 * (y * W + x); r += diff(a, b, i) && !diff(a, c, i) ? "1" : "0"; } rows.push(r); }
  return rows; }"""
SCR = "(([x, y, z]) => HdLook.screenOf(x, y, z))"
# the picture over a box of CSS px [x0, y0, x1, y1]: a colour an art px, rows an art px apart
ROWS = """([x0, y0, x1, y1]) => { const k = devicePixelRatio, z = zoom, out = [];
  for (let y = Math.round(y0 / z) * z + z / 2; y < y1; y += z) { const r = []; for (let x = Math.round(x0 / z) * z + z / 2; x < x1; x += z) r.push([...HdLook.read(Math.round(x * k), Math.round(y * k), 1, 1).data.slice(0, 3)]); out.push(r); }
  return out; }"""
# the same tiles' px with your window shut (HdLook.nowin): [[x, y, z]...] -> [colour...]
SHUT = """async (pts) => { const frame = () => new Promise(requestAnimationFrame); HdLook.nowin = true; for (let i = 0; i < 90 && (HdLook.win.a !== 0 || HdLook.busy); i++) await frame(); for (let i = 0; i < 4; i++) await frame();
  const k = devicePixelRatio, out = pts.map(([x, y, z]) => { const [sx, sy] = HdLook.screenOf(x, y, z); return [...HdLook.read(Math.round(sx * k), Math.round(sy * k), 1, 1).data.slice(0, 3)]; });
  HdLook.nowin = false; for (let i = 0; i < 90 && (HdLook.win.a !== 1 || HdLook.busy); i++) await frame(); for (let i = 0; i < 4; i++) await frame(); return out; }"""
# the whole picture with the window and without it, as PNG data URLs (kept in the run's shots when the gorge's arc is
# seen: #138, an arc drawn on some runs only, not by land changing between the pictures)
PICS = """async () => { const frame = () => new Promise(requestAnimationFrame), W = cv.width, H = cv.height, out = [];
  for (const off of [false, true]) { HdLook.nowin = off; for (let i = 0; i < 90 && (HdLook.win.a !== (off ? 0 : 1) || HdLook.busy); i++) await frame(); for (let i = 0; i < 4; i++) await frame();
    const d = HdLook.read(0, 0, W, H).data, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), im = x.createImageData(W, H);
    im.data.set(d); for (let i = 3; i < d.length; i += 4) im.data[i] = 255; x.putImageData(im, 0, 0); out.push(c.toDataURL('image/png')); }
  HdLook.nowin = false; return out; }"""


calm = lambda g: [g.hour(.3, still=True)] + [g.js(f"setOpt('{o}', 0)") for o in ("clouds", "rays", "shimmer")]
far = lambda a, b: sum(abs(p - q) for p, q in zip(a, b))
lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]


def quiet(g):
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")
    g.rest()


# a plateau of stone 5 high; in it, floors at 0 under two cells of air: a corridor west to east, a branch north, two south, a room
# north-east, and a separate cave south-west no way joins (dx, dy from where you were)
CAVE = {(dx, -2) for dx in range(-8, 9)} | {(0, dy) for dy in range(-6, -2)} | {(dx, dy) for dx in (-5, 5) for dy in range(-1, 3)} | \
       {(dx, dy) for dx in range(6, 10) for dy in range(-6, -3)} | {(8, -3)}
SIGHT = 7                                                                   # (vox_land_space.js SIGHT: tiles of your space made, the circle's reach and a margin)
APART = {(dx, dy) for dx in (-9, -8) for dy in (2, 3)}


def test_the_circle_shows_the_cave_floor_where_it_is_clear_and_the_stone_where_it_is_gone(browser, server):
    """The owner in a cave under a stone plateau, the porthole round him: "the whole point of x-ray is to unlock the whole view
    of a cave entirely, not a little circle. I'm blind in that cave!" Its sides cut in whole art px, no checker (owner: "that x-ray you
    did created awful borders": a 4x4 dither down every side).

    #729, the owner's one rule (circle-spec.md point 3, "the window in your space's whole shape ... delete them"): the cave is no longer seen whole,
    one circle of sight round you is: the land is clear to 24 art px from it, gone at 48 (about 1.5 and 3 tiles), stone beyond. Three claims on the picture, tile by tile
    (HdLook.lens of the tile's floor point): where the lens is under .02 the px is the cave floor's own colour, not the stone's; where it is 1 the px is the land's own,
    the same as with the window shut (the other cave too); in between nothing is claimed. And one on the window's data alone (HdLook.winAt): the floors of your cave in a straight line
    of air within SIGHT tiles of you are in it, the far ones past SIGHT + 1 tiles (the far end of the corridor, the room) and the other cave are not. Gone with the whole shape: every
    floor of the cave seen from one end; the edge looks B and C (HdLook.edge, nothing reads it since 46a58c91: B and C were one picture, A the checker's). The side's no-checker check
    now reads the circle's own fading edge, west of you and above you."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    rows = ["".join("-" if (dx, dy) in CAVE | APART else "." for dx in range(-10, 11)) for dy in range(-7, 9)]     # (the plateau 4 rows past the other cave: from 58 degrees its south face stood where that cave's floor projects)
    g.stamp(-10, -7, ["." * 21] * 16, levels=["5" * 21] * 16)
    g.stamp(-10, -7, rows, levels=[r.replace("-", "0").replace(".", "5") for r in rows], roofs=[r.replace("-", "5").replace(".", "0") for r in rows],
            heads=[r.replace("-", "2").replace(".", "0") for r in rows])
    g.rpc("dev_teleport", x=x, y=y - 2, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    W, H = g.js("[innerWidth, innerHeight]")
    on = lambda p: 8 < p[0] < W - 8 and 8 < p[1] < H - 60
    stone = g.js(PX, [x + 2.5, y + 4.5, 5])                                 # (the plateau's top south of you, in the land's own colour: far from the cave and from the circle)
    body = {(0, -2), (0, -3)}                                               # (your sprite stands over them)
    tiles = [t for t in sorted(CAVE | APART) if t not in body and on(g.js(SCR, [x + t[0] + .5, y + t[1] + .5, 0]))]
    assert len([t for t in tiles if t in CAVE]) >= 30, tiles                # (most of the cave is on the screen)
    info = {t: (g.js(f"HdLook.lens({x + t[0]}, {y + t[1]}, 0)"), g.js(PX, [x + t[0] + .5, y + t[1] + .5, 0]), g.js(f"HdLook.winAt({x + t[0]}, {y + t[1]})")) for t in tiles}
    shut = dict(zip(tiles, g.js(SHUT, [[x + t[0] + .5, y + t[1] + .5, 0] for t in tiles])))
    report = "; ".join(f"{t}: lens {l:.2f} px {c} win {w is not None} shut {shut[t]}" for t, (l, c, w) in info.items()) + f"; stone {stone}"
    clear = [t for t, (l, c, w) in info.items() if l < .02]
    gone = [t for t, (l, c, w) in info.items() if l == 1]
    assert clear and gone, report
    floor = g.js(PX, [x + .5, y - 6 + .5, 0])                               # (the north branch's floor, in the middle of the circle's clear part: the cave floor's own colour)
    wrong = [(t, info[t][1]) for t in clear if far(info[t][1], stone) <= 40 or far(info[t][1], floor) > 50]
    assert not wrong, f"where the circle is clear (lens under .02) the px is not the cave floor's colour {floor} (stone {stone}): {wrong}; all: {report}"
    land = [(t, info[t][1], shut[t]) for t in gone if far(info[t][1], shut[t]) > 12]
    assert not land, f"where the circle is gone (lens 1) the px is not the land's own, as with the window shut: {land}; all: {report}"
    floors = [(t, info[t][1]) for t in gone if t in CAVE and far(info[t][1], floor) <= 40]               # (the shut look moves with the shader too: the land over the cave is not the cave floor's colour, whatever is forced)
    assert not floors, f"where the circle is gone (lens 1) a floor of the cave shows its own colour {floor}: {floors}; all: {report}"
    inside = [t for t in CAVE if t in info and (t[0] == 0 or t[1] == -2) and max(abs(t[0]), abs(t[1] + 2)) <= SIGHT and info[t][2] is None]
    leak = [(t, info[t][2]) for t in CAVE if t in info and max(abs(t[0]), abs(t[1] + 2)) > SIGHT + 1 and info[t][2] is not None]
    other = [(t, info[t][2]) for t in APART if t in info and info[t][2] is not None]
    assert not inside, f"a floor of your cave in a straight line of air within {SIGHT} tiles is not in the window: {inside}; {report}"     # (#729) the window's data
    assert not leak, f"a floor of your cave past {SIGHT + 1} tiles is in the window: {leak}"                                                 # (#729) the cave's far branches and room are not looked through
    assert not other, f"the other cave is in the window: {other}"                                                                            # the other cave: no window on it
    # the side: the circle's fading edge, 24 to 48 art px from it, west of you along your floor and above you along the branch north, art px by art px
    me = g.js(SCR, [x + .5, y - 2 + .5, 0])
    z = g.js("zoom")
    checker = {}
    for name, box in {"west": [me[0] - 52 * z, me[1] - 10 * z, me[0] - 20 * z, me[1] + 10 * z], "north": [me[0] - 16 * z, me[1] - 56 * z, me[0] + 16 * z, me[1] - 20 * z]}.items():
        rs = g.js(ROWS, box)
        bad = [(j, i) for j, r in enumerate(rs) for i in range(len(r) - 3)
               if far(r[i], r[i + 2]) < 12 and far(r[i + 1], r[i + 3]) < 12 and far(r[i], r[i + 1]) > 40]
        if bad:
            checker[name] = (bad[:5], [r[max(0, bad[0][1] - 3):bad[0][1] + 6] for r in rs], f"over {len(rs)} rows of {len(rs[0])}")
    assert not checker, f"a checker (px alternating with another along a row, the dither did, a px each) in the circle's fading edge: {checker}"


# the owner's gorge (doben8, caves -11,-40): cliffs 12 high, a river in two depths and a cliff's corner in it
GORGE = ["C" * 19] * 2 + ["C" * 10 + "b" * 9, "C" + "a" * 10 + "b" * 8, "a" * 2 + "b" * 17, "b" * 19, "b" * 6 + "a" * 13, "a" * 7 + "C" * 12] + ["C" * 19] * 5


def test_in_a_gorge_the_window_has_no_dark_arc_at_its_top(browser, server):
    """doben8 in the gorge: a dark brown arc at the window's top: the section over its boxes' north edge (a roof's depth band) laid on
    the far cliff's face, which hides nothing, and that face's foot darkened as a hole's wall. Under the open sky neither is drawn."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    g.stamp(-9, -6, ["." * 19] * 13, levels=GORGE)
    g.stamp(-9, -6, ["".join("." if c == "C" else "~" for c in r) for r in GORGE], levels=GORGE)
    g.rpc("dev_teleport", x=x, y=y)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    a, b = g.js(SCR, [x - 3, y - 4, 0]), g.js(SCR, [x + 3, y + .5, 0])     # (the window's upper half: the river to the far cliff's foot, and over it as far as the window goes)
    ch = g.js(CHANGED, [a[0], 0, b[0], b[1]])
    k = g.js("devicePixelRatio")
    d = g.js(f"Array.from(HdLook.read({round(a[0] * k)}, 0, {round((b[0] - a[0]) * k)}, {round(b[1] * k)}).data)")
    W = round((b[0] - a[0]) * k)
    px = [d[4 * (r * W + c):4 * (r * W + c) + 3] for r, row in enumerate(ch) for c, v in enumerate(row) if v == "1" and 4 * (r * W + c) + 3 <= len(d)]
    brown = [c for c in px if c[0] > c[2] + 25 and c[0] > c[1] and lum(c) < 110]
    black = [c for c in px if lum(c) < 40]
    if not (len(brown) < 20 and len(black) < 40):
        pages.keep("gorge_arc", dict(zip(("window", "no_window"), g.js(PICS), strict=True)), {"box": [a, b], "k": k, "brown": len(brown), "black": len(black), "rows_changed": sum(r.count("1") for r in ch),
                              "state": g.js("[HdLook.win, HdLook.busy, HdLook.why, clock.phase]")})
    assert len(brown) < 20 and len(black) < 40, (len(brown), len(black), brown[:5], black[:5])


def test_a_pit_s_floor_is_shaded_by_its_walls_not_in_tile_squares(browser, server):
    """A pit 3 x 3, 2 deep, shadows off: its corners and its north edge were flat darker squares (the corners' shade of each tile,
    in steps). The floor's shade is the land's own corner shade, the one every top has (vox_style_land.js AO): it runs on across
    a tile's edge, no step there; along a wall's foot it is darker than in the middle."""
    g = hd(browser, server)
    calm(g)
    g.js("setOpt('shadows', 0)")
    x, y = g.pos()
    g.rpc("dev_col", tiles=[[x + i, y + j] for j in (-1, 0, 1) for i in (-1, 0, 1)], col=[-2])
    g.rpc("dev_teleport", x=x, y=y, z=-2)
    g.wait("!HdLook.busy", timeout=8000)
    quiet(g)
    for row, n in ((1.5, 56), (-.45, 19)):                                    # (across the south row, west to east past two tiles' edges; the north one to past its first, short of your body)
        r = [lum(g.js(PX, [x - .9 + i * .05, y + row, -2])) for i in range(n)]
        jumps = [abs(b - a) / max(a, b) for a, b in zip(r, r[1:])]
        assert max(jumps) < .1, f"{row} {max(jumps):.2f} {[round(v) for v in r]}"   # no step at a tile's edge: no squares
    mid = lum(g.js(PX, [x + .5, y + .5, -2]))
    foot = lum(g.js(PX, [x + .5, y - 1 + .04, -2]))
    assert foot < mid * .9, (foot, mid)                                       # at the north wall's foot: its shade


def test_a_strip_under_a_plateau_is_clear_of_the_corners_where_the_circle_is_clear(browser, server):
    """doben1 on a strip of meadow at the foot of a stone plateau south of him: the window showed his strip through the plateau, but
    the plateau's top-left corner block still stood over the strip's west end ("x-ray should also apply to left/right back corners"):
    a corner leans over the floor beside it as the eye sees it, and only land straight south counted. No px of the plateau (cobble,
    its sides) over any px of the strip's floor, from one end past its corners to the other.

    #729, the owner's one rule: the strip is no longer opened whole, the circle of sight round you is. Where it is clear (HdLook.lens of the tile's floor under .02) no px of the
    plateau is over the strip's floor, the corners included: the old claim, kept where the circle is. Where it is gone (lens 1) the px is the land's own, as with the window shut:
    the plateau's corners stand over the strip's far ends again, the old claim "from one end to the other" gone by the rule. In between nothing."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    rows = ["." * 21] * 6 + ["." * 6 + "_" * 9 + "." * 6] * 6                   # (his strip as it is: the cliff north of it too. A meadow open to the north is no strip: only your few
    g.stamp(-10, -5, rows, levels=["C" * 21] * 2 + [r.replace(".", "0").replace("_", "8") for r in rows[2:]])   #  tiles are opened there, test_e2e_hd_behind.py, the mountain's foot)
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    W, H = g.js("[innerWidth, innerHeight]")
    bad, outer, pts, clear = [], [], [], []
    for dy in (0, -1):
        for dx in range(-8, 9):
            if dx == 0:
                continue                                                      # (your own body stands there)
            for i in range(4):
                for j in range(4):
                    p = [x + dx + .15 + .23 * i, y + dy + .15 + .23 * j, 0]
                    lens = g.js(f"HdLook.lens({p[0] - .5}, {p[1] - .5}, 0)")                       # (at the px's own point: the circle's edge crosses a tile)
                    a = g.js(SCR, p)
                    if not (8 < a[0] < W - 8 and 8 < a[1] < H - 60):
                        continue
                    c = g.js(PX, p)
                    if lens < .02:
                        clear.append((dx, dy))
                    if lens < .02 and (max(c) - min(c) < 35 or c[0] > c[1] + 15):      # (grey cobble, its brown and grey sides; grass and its flowers are neither)
                        bad.append(((dx, dy), i, j, c))
                    elif lens == 1:
                        outer.append(((dx, dy), i, j, c)); pts.append(p)
    shut = g.js(SHUT, pts)
    land = [(t, c, w) for (t, i, j, c), w in zip(outer, shut) if far(c, w) > 12]
    stands = [(t, c) for t, i, j, c in outer if max(c) - min(c) < 35 or c[0] > c[1] + 15]                  # (the plateau's own px over the strip's far ends: the shut look moves with the shader too, this does not)
    assert len({t for t, *_ in outer}) >= 10 and len(stands) >= 3, f"{len(outer)} px where the circle is gone, {len(stands)} of the plateau's: {stands[:5]}"
    assert len(clear) >= 20, f"only {len(clear)} px where the circle is clear: 'nothing of the plateau over it' needs some to hold on"
    assert not land, f"where the circle is gone (lens 1) {len(land)} px are not the land's own, as with the window shut: {land[:8]}"
    # (a tile is the plateau's when 3 of its 16 px are: one px is not the ground (the meadow's own specks by the tile's place:
    #  one at [153, 153, 124], one run in six); a corner over the strip covers most of a tile)
    tiles = {}
    for t, *_ in bad:
        tiles[t] = tiles.get(t, 0) + 1
    assert not [t for t, n in tiles.items() if n >= 3], (len(bad), bad[:8])   # the strip is grass where the circle is clear: nothing of the plateau's corners over it
    g.stamp(-10, -5, ["." * 21] * 12, levels=["0" * 21] * 12)                     # (the meadow again: the cliff left standing shaded the next test's cave)


def test_under_the_open_sky_the_opened_strip_keeps_the_cut_land_s_sun_shade(browser, server):
    """doben1 on his strip of meadow between a cliff 12 high north of it and a plateau south of it, the morning sun: the meadow in
    the cliff's shade, the strip the window opens lit, a bright band. The shadow is the world's, the cut is only for the eye: the
    strip in the window is as dark as the meadow beside it, out of the window.

    #729: the strip is the part of it the circle of sight makes clear (HdLook.lens under .02, a tile beside you), not the strip's whole length: the claim is the same, the tile it is read on is the circle's."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    rows = ["." * 21] * 10 + ["." * 6 + "_" * 9 + "." * 6] * 6
    g.stamp(-10, -9, rows, levels=["C" * 21] * 4 + [r.replace(".", "0").replace("_", "8") for r in rows[4:]])
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    strip, meadow = [x + 1, y - 1], [x - 9, y - 1]                          # (the strip's own row, west past what the plateau hides from 58 degrees: in the cliff's shade, out of the window)
    lens = [g.js(f"HdLook.lens({t[0]}, {t[1]}, 0)") for t in (strip, meadow)]
    assert g.js(f"HdLook.winAt({strip[0]}, {strip[1]})") and not g.js(f"HdLook.winAt({meadow[0]}, {meadow[1]})") and lens[0] < .02 and lens[1] == 1, lens     # (the strip's tile in the clear of the circle, the meadow's out of it)
    out = []
    for much in (100, 0):
        g.js(f"setOpt('shadows', {much})")
        g.rest()
        out.append([g.js(LIGHT, [*strip, 0]), g.js(LIGHT, [*meadow, 0])])
    g.js("setOpt('shadows', 100)")
    (s1, m1), (s0, m0) = out
    assert m1 < m0 * .9, out                                                 # (the meadow is in the plateau's shade)
    assert abs(s1 / s0 - m1 / m0) < .04, out                                 # the strip as shaded as the meadow (it was lit: no shade in the window)



def test_in_a_gorge_a_bank_s_corner_far_east_of_the_river_is_cut(browser, server):
    """doben8 in the gorge: the south bank's corner, 13 levels over the river, stood in the window at its west edge, a half-faded
    grey block in the water. From the eye the bank's top leans west, three tiles past the river tiles beside it: it hides them and
    is cut. No px of the bank's grey top on the river's floor, as far west as the screen goes.

    #729, the circle of sight: the window is no longer the whole river, only the circle round you. Where the circle is clear
    (lens < .02) no px of the bank's grey top is on the river's floor; where it is gone (lens 1) the bank is the land's own, the
    same as with the x-ray shut. In between nothing is claimed. Gone by the owner's rule: "as far west as the screen goes"
    (the river 12 tiles off is no longer opened). Anchors: some px are clear, and some px at lens 1 do show the bank, so the
    claims are not met on nothing."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = ["C" * 25] * 3 + ["a" * 25] * 2 + ["a" * 7 + "K" * 18] + ["K" * 25] * 3   # (the river at dy -1 and 0, west to dx -6 at dy 1; the south bank 20 high, its corner at dx -5)
    g.stamp(-12, -4, ["." * 25] * 9, levels=lv)
    g.stamp(-12, -4, ["".join("~" if c == "a" else "." for c in r) for r in lv], levels=lv)
    g.rpc("dev_teleport", x=x, y=y - 1)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    W, H = g.js("[innerWidth, innerHeight]")
    bad, gone, pts, clear = [], [], [], 0
    for dy in (-1, 0):
        for dx in range(-12, 0):
            for i in range(3):
                p = [x + dx + .2 + .3 * i, y + dy + .5, -1]
                a = g.js(SCR, p)
                if not (8 < a[0] < W - 8 and 8 < a[1] < H - 60):
                    continue
                lens = g.js(f"HdLook.lens({p[0] - .5}, {p[1] - .5}, {p[2]})")                    # (at the px's own point: the circle's edge crosses a tile)
                c = g.js(PX, p)
                if lens < .02:
                    clear += 1
                    if c[2] < c[0] + 8:                                       # (the bank's stone, grey or pale; the river and its shallows are blue, blue-green)
                        bad.append(((dx, dy), i, c))
                elif lens == 1:
                    gone.append(((dx, dy), i, c)); pts.append(p)
    shut = g.js(SHUT, pts)
    land = [(t, i, c) for (t, i, c), w in zip(gone, shut) if far(c, w) > 12]
    stone = [t for t, i, c in gone if c[2] < c[0] + 8]
    assert clear >= 3 and len(stone) >= 3, f"{clear} px where the circle is clear, {len(gone)} where it is gone, {len(stone)} of them the bank's stone: {stone[:5]}"
    assert not bad, f"where the circle is clear {len(bad)} px are the bank's stone: {bad[:8]}"
    assert not land, f"where the circle is gone (lens 1) {len(land)} px are not the land's own, as with the window shut: {land[:8]}"
