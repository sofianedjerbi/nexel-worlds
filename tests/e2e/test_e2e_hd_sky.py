"""The HD look's sky (hd.js `eyeLine`, hd_view.js `skyOf`): fixed to the eye. Its horizon is where level ground at the
eye's own level meets it: the pitch and the screen alone. Land, however tall, covers it; it never moves with the land in
front of you, nor with how high you are. From a hill top the land ahead, lower, ends under it: that is the sky's EDGE
(the far hills stand on it, the sky goes on down to them: vox_sky.js), not the sky moved down.
(The owner: "if a big mountain is behind the player, the skybox bumps up in an unnatural way": the sky came down to the
lowest of the land's skylines north of you, eased: walking to a ridge the whole sky, sun, clouds and far hills, slid up
58 art px, a px or two a frame, and down again walking along it.)"""

import pytest

from game import Game, new_name

# each frame: the sky's line (art px from the picture's top), the eye's pitch, where you are
REC = """() => { window.__sk = []; window.__on = true; const f = () => { __sk.push([HdLook.sky(0).line / zoom, HdLook.cam.pitch, myPos().x, myPos().y]);
  if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


def ridge(g, cx, cy, z0, r=8, rx=30, step=4):
    """A stepped ridge 61 tiles across and 17 deep, 36 levels high at its crest."""
    by = {}
    for j in range(-r, r + 1):
        for i in range(-rx, rx + 1):
            by.setdefault(z0 + max(1, (r + 1 - max(-(-abs(i) * r // rx), abs(j))) * step), []).append([cx + i, cy + j])
    for h, t in by.items():
        g.rpc("dev_col", tiles=t, col=[h])


@pytest.mark.stepped
def test_walking_past_a_tall_mountain_the_sky_does_not_move(browser, server):
    g = Game(browser.new_page(viewport={"width": 1440, "height": 900}), server)
    g.join(new_name("sky"), 3)
    g.js("setOpt('names', false); setOpt('hints', false)")
    g.rpc("dev_creatures", clear=60)
    x, y = g.pos()
    z0 = g.js(f"topAt({x}, {y})")
    # (all the land the sky's line looks at made one meadow: the lowest land ahead (hd.js lowAhead) is read 6 to 64 tiles
    #  north of you, 24 east and west. Only 34 north were laid out, by dev_col, which leaves what stands: a pond, a pit
    #  another test dug, out there lowered the line a px as you walked, every run after the x-ray tests; and a tree at
    #  (x + 23, y) stopped the walk west, two runs in eight; and the eye looks down more steeply over land south of you
    #  taller than you (hd.js clear, out to 24 rows): another test's plateau south of the walk tilted it, the line with it)
    g.stamp(-60, -72, ["." * 121] * 106)
    g.rpc("dev_col", tiles=[[x + i, y + j] for j in range(-72, 34) for i in range(-60, 61)], col=[z0])
    ridge(g, x, y - 18, z0)
    g.rest()
    flat = g.js("HdLook.sky(0).line / zoom")
    # (each walk a way in tiles, waited for: it was 2.4 s and 4 s of the wall's clock, 16 frames of walking at a
    #  runner's 150 ms, the `len(steps) > 30` under it red with nothing wrong on the screen)
    for sx, sy, key, far in ((x, y + 8, "ArrowUp", 9), (x + 24, y, "ArrowLeft", 14)):   # to the ridge's foot; along it, its columns' heights coming and going north of you
        g.rpc("dev_teleport", x=sx, y=sy, z=z0); g.arrive(); g.rest()
        g.js(REC)
        g.page.keyboard.down(key)
        try:
            g.until(f"Math.abs(myPos().x - {sx}) + Math.abs(myPos().y - {sy}) >= {far}", 1200)
        finally:
            g.page.keyboard.up(key)
        g.rest()
        rec = g.js("(() => { __on = false; return __sk; })()")
        moved = abs(rec[-1][2] - sx) + abs(rec[-1][3] - sy)
        assert moved >= 8, (key, moved)
        steps = [(abs(b[0] - a[0]), a, b) for a, b in zip(rec, rec[1:]) if a[1] == b[1]]     # (frames with the same pitch)
        assert len(steps) > 30 and max(s[0] for s in steps) < 1, (key, max(steps))
        assert {r[0] for r in rec} == {flat}, (key, sorted({r[0] for r in rec}), flat)    # (the meadow's, before the ridge was there)
    # a hill top: the land round it is lower, and drops away past the bend lower on the screen: the sky's EDGE comes
    # down to where that land meets it (hd.js lowAhead), the far hills on it. The sky's line stays the eye's. (The edge
    # stayed where ground at your level would meet the sky, and the band between was the backdrop's flat colours, "that
    # blue mass behind": test_e2e_hd_horizon.py; then the whole sky came down with it, 9 art px a level climbed)
    g.rpc("dev_col", tiles=[[x + 20 + i, y + 2 + j] for j in range(-2, 3) for i in range(-2, 3)], col=[z0 + 12])
    g.rpc("dev_teleport", x=x + 20, y=y + 2, z=z0 + 12); g.arrive(); g.rest()
    # (eased down as the eye goes up: a quarter second's easing of the game's own clock (hd_eye.js lines), 1/60 s a frame
    #  here, some 60 frames for the 50 px it comes down. Waited 5 s of the wall's clock, that was 40 frames on a runner's
    #  130 ms frames: red there, the edge still on its way (#317). In frames, and what it read said)
    try:
        g.until(f"HdLook.low === {z0} && Math.abs(HdLook.sky(0).edge / zoom - HdLook.line[1] - 2) < 1", 1200)
    except AssertionError as e:
        raise AssertionError("the sky's edge is not down on the far land: %s; low %s (the meadow's %s), edge %s, line %s, the sky's line %s (flat %s), you %s, land at rest %s" % (
            e, g.js("HdLook.low"), z0, g.js("HdLook.sky(0).edge / zoom"), g.js("JSON.stringify(HdLook.line)"), g.js("HdLook.sky(0).line / zoom"), flat,
            g.js("JSON.stringify(myPos())"), g.js("!HdLook.busy"))
            + "; the land under the meadow's level that the line looks at (tile, level; from you, R): " + g.js(LOW, z0)) from None
    assert g.js("HdLook.sky(0).edge / zoom") > flat + 20
    assert g.js("HdLook.sky(0).line / zoom") == flat


# hd_eye.js lowAhead's own look, said: the columns lower than `z0` among those it reads (none there: the sea's level)
LOW = """(z0) => { const H0 = Voxels.host, R = HdLook.view.R, tx = Math.floor(myPos().x), ty = Math.floor(myPos().y), out = [];
  for (let dy = 6; dy <= R + 40; dy += 4) for (let dx = -R; dx <= R; dx += 4) { const x = tx + dx, y = ty - dy, c = H0.column(x, y),
    l = !c ? "none" : H0.water(x, y) ? "water " + H0.waterTop(x, y) : c.length ? c[c.length - 1] : "empty"; if (typeof l !== "number" || l < z0) out.push([x, y, l]); }
  return JSON.stringify(out.slice(0, 12)) + " of " + out.length + ", from " + [tx, ty] + ", R " + R; }"""


# each frame: the sky's line, the sun's height on the screen (vox_sky.js: the line less its share of the line), the
# edge, the pitch, how far north you are (art px; y)
CALM = """() => { window.__sk = []; window.__on = true; const f = () => { const s = HdLook.sky(0), l = s.line / zoom;
  __sk.push([l, l - Math.floor(Math.max(l, 8) * s.at[1]), s.edge / zoom, HdLook.cam.pitch, myPos().y]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


@pytest.mark.realtime
def test_sprinting_over_a_hill_of_steps_the_sky_stays_put(browser, server):
    """"the skybox moves wildly when the player travels": up a hill of steps 6 levels high and down again, at a sprint,
    the whole sky (its bands, the sun, the clouds) came down 9 art px a level climbed and up again: 55 px in 3 s (the
    eye's height over the land ahead, hd.js). A real sky does not move as you walk: under the open sky, the pitch
    the same all the way, the sky's line moves 1 art px a frame at the most and 4 in all, the sun with it (the bend
    counts a share of a height as distance, vox_curve.js lean: the eye's own horizon rises half a px a level climbed;
    the line is on whole px); the land's edge comes down from the top as it should."""
    g = Game(browser.new_page(viewport={"width": 1440, "height": 900}), server)
    g.join(new_name("calm"), 3)
    g.js("setOpt('names', false); setOpt('hints', false)")
    g.rpc("dev_creatures", clear=80)
    # (a meadow 81 wide out to 100 tiles north: the lowest land ahead is read 64 north and 24 east and west. On it, 10
    #  tiles north, steps a level each 2 tiles up to 6, 4 tiles of top, and down again; past them a mountain 30 high
    #  to the east of the way)
    def lev(t, i):
        if 40 <= t <= 64 and 5 <= i <= 25:
            return max(0, 30 - 2 * max(abs(i - 15), abs(t - 52)))
        return max(0, min(6, (t - 10) // 2 + 1, 6 - (t - 26) // 2)) if 10 <= t < 38 else 0
    ch = lambda v: str(v) if v < 10 else chr(55 + v)
    g.stamp(-40, -100, ["." * 81] * 100, ["".join(ch(lev(t, i)) for i in range(-40, 41)) for t in range(100, 0, -1)])
    g.stamp(-40, 0, ["." * 81] * 30)                    # (and 30 south: the eye looks 24 rows south for land over you, hd.js clear)
    g.rest()
    # (the eye settled to the open sky's pitch first: woken by another test's land, it was still tilting back from 54 degrees, one run in eight)
    g.wait("HdLook.cam.pitch === HdLook.cam.want && HdLook.cam.want === HdLook.cam.base && !HdLook.hid", 5000)
    g.js(CALM)
    g.hold(["Shift", "ArrowUp"], 6000)
    g.rest()
    rec = g.js("(() => { __on = false; return __sk; })()")
    y0 = rec[0][4]
    assert y0 - rec[-1][4] >= 45, (y0, rec[-1])                                      # (over the hill and past the mountain)
    pitch = [r[3] for r in rec]
    assert max(pitch) - min(pitch) < .5, (min(pitch), max(pitch))                   # (under the open sky all the way)
    line, sun, edge = ([r[i] for r in rec] for i in range(3))
    steps = max(abs(b - a) for a, b in zip(line, line[1:]))
    assert steps <= 1 and max(line) - min(line) <= 4, (steps, min(line), max(line), [(r[0], round(r[3], 1), r[4]) for r in rec[::6]])   # (the state all along: the line, the pitch, your row)
    assert max(sun) - min(sun) <= 4, (min(sun), max(sun))
    assert max(edge) > min(line) + 20 and all(e >= l for e, l in zip(edge, line)), (max(edge), min(line))   # (on the top the land ahead ends lower: the edge, not the sky)
    assert not g.errors, g.errors


PITCH = """() => { window.__pt = []; window.__on = true; const f = () => { const p = ents.get('agent' + myId); __pt.push([+HdLook.cam.pitch.toFixed(2), +p.x.toFixed(2), +p.y.toFixed(2)]);
  if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


@pytest.mark.realtime
@pytest.mark.parametrize("way", ["N", "S", "E", "W"])
def test_sprinting_down_a_stepped_hill_the_eye_does_not_nod(game, way):
    """"sprinting north down the spawn hill the pitch nods 36 -> 43 -> 36 on each step": down a hill of steps two tiles
    deep, each step just down had the one two levels up behind it, and the eye looked down more steeply to see your feet
    over its edge (hd.js clear), then back as you went on: a nod a step. Down six such steps, any way, under the open
    sky: the eye's pitch moves less than a degree a frame and stays within two of the open sky's."""
    # (meadow out to 30 tiles: the eye looks 24 rows south for land over you, and 6 tiles round for land shutting you in
    #  (hd_level.js steep); the ridge of the test above, 36 high, stood a few tiles north of the slope's foot: a valley)
    game.clear_area(30)
    d = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}[way]
    x, y = game.pos()
    lv = {t: max(0, 6 - max(0, t) // 2) for t in range(-3, 16)}          # (on the top, then six steps down, two tiles each)
    for t, h in lv.items():
        tiles = [[x + d[0] * t + d[1] * k, y + d[1] * t + d[0] * k] for k in range(-2, 3)]
        game.rpc("dev_col", tiles=tiles, col=[h])
    game.rpc("dev_teleport", x=x, y=y, z=6); game.arrive(); game.rest()
    open_sky = game.js("HdLook.cam.pitch")
    game.js(PITCH)
    # (sprinting until you are past the sixth step, 13 tiles on: where it ends is the game's: a wait on your place,
    #  not on time (1400 ms of a runner's frames took you 10 tiles, a step short of the foot))
    keys = ["Shift", {"N": "w", "S": "s", "E": "d", "W": "a"}[way]]
    for k in keys:
        game.page.keyboard.down(k)
    game.wait(f"(() => {{ const p = myPos(); return (p.x - {x}) * {d[0]} + (p.y - {y}) * {d[1]} >= 13; }})()", timeout=15000)
    for k in reversed(keys):
        game.page.keyboard.up(k)
    game.rest()
    rec = game.js("(() => { __on = false; return __pt; })()")
    assert game.server()["z"] == 0, game.server()
    # (on the meadow laid out here: past it, 14 tiles on, the land another test left there: a ridge north of you tilts the eye as it should)
    rec = [r for r in rec if (r[1] - x) * d[0] + (r[2] - y) * d[1] <= 13]
    jolts = [(a, b) for a, b in zip(rec, rec[1:]) if abs(b[0] - a[0]) >= 1]
    assert not jolts, (open_sky, jolts[:4])
    assert max(abs(r[0] - open_sky) for r in rec) < 2, (open_sky, max(rec), [r for r in rec if abs(r[0] - open_sky) >= 2][:6])
    assert not game.errors, game.errors


# the land's events of the page's own socket lost, as the server loses them for a page that is behind (views.py: its
# queue full, the land's events dropped, then "resync"); the ticks that come meanwhile counted
MUTE = """() => { const h = spec.onmessage; window.__mute = {h, ticks: 0, lost: 0};
  spec.onmessage = (m) => { const d = JSON.parse(m.data); if (d.type === "event") { __mute.lost++; return; } if (d.type === "tick") __mute.ticks++; h(m); }; return 1; }"""
# what the page holds of a tile: the HD look's column and water (Voxels.host: waterbed.js keeps them), the land's own, its block
HELD = """([x, y]) => { const H0 = Voxels.host, c = H0.column(x, y), b = blocks.get(bkey(Math.floor(x / B), Math.floor(y / B)));
  return JSON.stringify({top: c && c.length ? c[c.length - 1] : null, water: !!H0.water(x, y), land: colAt(x, y), char: combAt(x, y), block: b ? {drawn: b.drawn, age: Math.round(performance.now() - b.at)} : null, lost: window.__mute ? [__mute.lost, __mute.ticks] : null}); }"""


def test_far_land_changed_while_its_events_were_lost_is_the_new_land_after_a_resync(game):
    """#530: a pond far north of you, then a meadow laid over it while the page's land events are lost (a page behind:
    the server drops them and says "resync"). The page asks for its blocks again; the far block, held and never drawn by
    the classic picture, is put in whole (tiles.js onRegion). The HD look's column of the pond's tile is the meadow's
    then, as the land's own is, and so is the sky's line, read from it (hd_eye.js lowAhead)."""
    import json
    x, y = game.pos()
    z0 = game.js(f"topAt({x}, {y})")
    # (a tile in the middle of the nearest block the page holds that the classic picture never drew: far land)
    far = game.js("""() => { const p = myPos(); let best = null; for (const b of blocks.values()) { if (b.drawn) continue;
      const X = b.bx * B + B / 2, Y = b.by * B + B / 2, d = Math.abs(X - p.x) + Math.abs(Y - p.y); if (!best || d < best[2]) best = [X, Y, d]; }
      return best || "none of " + blocks.size + " blocks"; }""")
    assert isinstance(far, list), f"the page holds no far block: {far}"
    X, Y = far[:2]
    held = lambda: game.js(HELD, [X, Y])
    game.rpc("dev_stamp", x=X - 3, y=Y - 3, rows=["~" * 7] * 7)
    try:
        game.until(f"Voxels.host.water({X}, {Y}) && !!Voxels.host.column({X}, {Y}) && Voxels.host.column({X}, {Y}).slice(-1)[0] < {z0}")   # (its bed, under the land: kept by the HD look)
    except AssertionError as e:
        raise AssertionError(f"{e}; the page holds {held()}")
    pond = json.loads(held())
    assert pond["block"] and not pond["block"]["drawn"], f"the pond's block is not a far one: {pond}"
    game.js(MUTE)
    game.rpc("dev_stamp", x=X - 3, y=Y - 3, rows=["." * 7] * 7)
    game.rpc("dev_col", tiles=[[X + i, Y + j] for j in range(-3, 4) for i in range(-3, 4)], col=[z0])
    t0 = game.js("__mute.ticks")
    try:                                                         # (two of the world's ticks on: the meadow's events are sent, and lost)
        game.until(f"__mute.ticks >= {t0 + 2} && __mute.lost > 0")
    except AssertionError as e:
        raise AssertionError(f"{e}; the page holds {held()}")
    lost = json.loads(held())
    assert lost["water"] and lost["top"] < z0, f"the meadow's events reached the page: {lost}, the pond {pond}"
    game.js("(() => { spec.onmessage = __mute.h; spec.onmessage({data: JSON.stringify({type: 'resync'})}); return 1; })()")
    try:
        game.until(f"colAt({X}, {Y}) && combAt({X}, {Y}) === '.' && !Voxels.host.water({X}, {Y})")      # (its block asked again, and come)
        game.rest()
    except AssertionError as e:
        raise AssertionError(f"{e}; the page holds {held()}")
    now = json.loads(held())
    assert now["top"] == z0 and not now["water"], f"the HD look holds the pond's column under the meadow ({z0}): {now}, the pond {pond}"
