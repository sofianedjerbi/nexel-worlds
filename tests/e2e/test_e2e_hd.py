"""The HD look (hd.js, the default Look): the pointer aims at the tile drawn under it, and walking down a stair into
the land (the owner's kind: a trench, then steps under a roof) you are never hidden."""

from conftest import Game, new_name


def hd(browser, server):
    g = Game(browser.new_page(viewport={"width": 960, "height": 540}), server)
    g.join(new_name(), 3)
    g.js("setOpt('names', false); setOpt('hints', false)")
    g.rpc("dev_creatures", clear=60)
    g.clear_area(12)
    # (the meadow at level 0, as these tests point at it and read it: a player waking where another test had left its land
    #  (the x-ray tests' plateau at 5) read the px of level 0 under the ground, every run after them)
    g.stamp(-12, -12, ["." * 25] * 25, levels=["0" * 25] * 25)
    g.rest()
    return g


def test_the_pointer_aims_at_the_tile_drawn_under_it(browser, server):
    """Points on the tops of tiles round you, as the HD camera draws them: tileAtScreen names that very tile."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.stamp(3, -2, ["..."] * 2, levels=["222"] * 2); g.rest()             # (a raised step too: its top, not the land behind it)
        for dx, dy in [(0, 2), (-3, 1), (2, -1), (4, -2), (-2, -3)]:
            got = g.js("""([x, y]) => { const z = Voxels.host.column(x, y).at(-1), p = HdLook.screenOf(x + .5, y + .5, z);
              return p && tileAtScreen(p[0], p[1]); }""", [x + dx, y + dy])
            assert got and (got["x"], got["y"]) == (x + dx, y + dy), (dx, dy, got)
    finally:
        g.page.close()


def test_walking_down_a_stair_under_a_roof_keeps_you_seen(browser, server):
    """A stair of five steps down to the south, the lower three under the land (a roof two levels over each); at every
    step the cat is on the screen, px for px as it is drawn."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.stamp(-1, -6, ["..."] * 6, levels=["666"] * 6)
        g.stamp(0, -5, ["."] * 5, levels=["5", "4", "3", "2", "1"], roofs=["", "", "6", "6", "6"], heads=["", "", "2", "2", "2"]); g.rest()
        for i in range(5):
            g.rpc("dev_teleport", x=x, y=y - 5 + i, z=5 - i); g.arrive()    # (the cut opens round you in a little over a second)
            seen = g.js("HdLook.catSeen()")
            # (the two open steps are under the sky: no window there; the land over the lower steps, three or four levels over
            # you just south, is between the eye and you: you show through it one px in two, as behind any hill. Under the roof: whole)
            assert seen > ((.15, .4)[i] if i < 2 else .8), (i, seen, g.js("({u: HdLook.u, win: HdLook.win.n, pitch: HdLook.cam.pitch})"))
    finally:
        g.page.close()


# the colour of the screen at a point of the land (x, y: tiles, z: levels), as the HD camera draws it: [r, g, b]
AT = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth;
  return Array.from(HdLook.read(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data).slice(0, 3); }"""
green = lambda c: c[1] > c[0] + 12 and c[1] > c[2] + 20   # (the meadow is 192, 212, 112: 20 over red exactly once the desktop's bloom no longer lit it)


# A pond's water as words for a red: all 16 px one light colour says the water is drawn over something else than its
# bed, and these say what the page holds there (#551)
WATER = """([x, y]) => { const b = blocks.get(bkey(Math.floor(x / B), Math.floor(y / B)));
  // (and the tile read, the pond's corner, north-west of the bridge: its bed, and the game's own picture of the water over
  //  it, 4 px across its middle: all one colour there too says the picture is wrong, else what lays it on the water)
  const at = () => { const wx = x - 1, wy = y - 1, v = waterView, c = WaterBed.column(wx, wy);
    const px = v && waterCv ? [2, 6, 10, 14].map((i) => Array.from(waterCv.getContext('2d').getImageData(wx * P + i - v.x, wy * P + P / 2 - v.y, 1, 1).data).join(' ')).join(' / ') : 'none';
    return `the tile read: ground ${gndAt(wx, wy)}, its bed ${WaterBed.depth(wx, wy)} deep, a column of ${c && c.length}, clear water ${WaterBed.on}, the water's picture from ${v && [v.x, v.y]}, ${waterCv && [waterCv.width, waterCv.height]} px, its px there ${px}`; };
  return `the water's top ${Voxels.host.waterTop(x, y)}, the ground ${gndAt(x, y)}, its top ${topAt(x, y)}, standing at ${standAt(x, y)}, its block's ver ${b && b.ver}, water made at ${b && b.seaAt}, made ${b && Voxels.made(b)}, the water's picture ${Voxels.wver}, busy ${HdLook.busy}, bare ${HdLook.bare()}, zoom ${zoom}, the hour ${clock.phase}, ${at()}`; }"""


def test_two_walls_side_by_side_touch_and_a_bridge_is_drawn(browser, server):
    """Built walls were a card a tile, drawn px for px: between two neighbours the meadow showed. They stand in the
    land, a tile wide (vox_style.js `flat`): across the join of two, at half their height, no px is the meadow's.
    And a bridge (a model: boxes, models.js) was not drawn at all: its tile is planks, not the water's blue."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        join = [[x + 3 + d / 16, y - 2, 1] for d in range(-4, 5)]    # (the walls' face: the south edge of row y - 3, a level up)
        before = []
        for _ in range(60):                                          # (the meadow there, before: once it is drawn, up to 60 looks
            before = [g.js(AT, p) for p in join]                     #  5 frames apart; the land laid out round the place comes in
            if sum(map(green, before)) >= 7:                         #  over frames, later on a busy runner: #205. Two of the nine
                break                                                #  may be what grows on it, a flower, a tuft: still the meadow)
            g.frames(5)
        assert sum(map(green, before)) >= 7, str((before, g.js("[HdLook.busy, HdLook.bare(), HdLook.why, clock.phase]")))
        g.stamp(2, -3, ["%%"]); g.stamp(-4, 2, ["~~~", "~:~", "~~~"]); g.rest()
        seen = [g.js(AT, p) for p in join]
        assert not any(green(c) for c in seen), seen
        top = g.js(f"Voxels.host.waterTop({x - 3}, {y + 3})")
        deck = g.js(AT, [x - 2.5, y + 3.5, top])
        # (the water: its tint, the median of 16 px over its tile, each channel: its picture's waves and glints move with
        #  the clock, and a px under a crest is lighter, 151, 182, 161, whatever its tint: the median is the tint, #412)
        reads = [g.js(AT, [x - 4 + (i + .5) / 4, y + 2 + (j + .5) / 4, top]) for j in range(4) for i in range(4)]
        water = [sorted(r[c] for r in reads)[len(reads) // 2] for c in range(3)]
        assert water[2] > water[0] + 12 and deck[0] > deck[2] + 20, str((deck, water, reads, g.js(WATER, [x - 3, y + 3])))          # (water over its bed: teal, blue 19 to 30 over red by which variant of the bed's wall is under it, voxpaint.js front: 20 was its edge, one place in four; the deck's planks: red far over blue)
    finally:
        g.page.close()


def test_the_build_cursor_is_on_the_tile_you_point_at(browser, server):
    """Build mode stays in the HD look (it went back to the classic picture): the cursor is the tile under the pointer
    as this camera draws it, on a raised step too, and its mark is drawn round that tile on the screen.
    (In build mode the view goes half way to the cursor (Build.pan): the tile under a pointer moved once is another
    tile when the view has moved. The pointer is put on the tile again till the view is still, then it is read: a
    sleep of 400 ms read it while the view was going, two tiles off, one run in a few.)"""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.stamp(3, -2, ["..."] * 2, levels=["222"] * 2); g.rest()
        g.page.keyboard.press("b")
        g.wait("Build.on", 3000)
        for dx, dy, z in [(-2, 1, 0), (4, -2, 2), (1, -3, 0)]:
            at = "([x, y, z]) => HdLook.screenOf(x + .5, y + .5, z)"
            for _ in range(40):
                p = g.js(at, [x + dx, y + dy, z])
                g.page.mouse.move(p[0], p[1])
                g.frames(2)
                q = g.js(at, [x + dx, y + dy, z])
                if abs(q[0] - p[0]) + abs(q[1] - p[1]) < .5:
                    break
            g.frames(2)
            on, at, r = g.js("[HdLook.on && Build.on, Build.S.at, Build.S.rect]")
            assert on and (at["x"], at["y"]) == (x + dx, y + dy), (dx, dy, at)
            assert r["x"] - 2 <= p[0] <= r["x"] + r["w"] + 2 and r["y"] - 2 <= p[1] <= r["y"] + r["h"] + 2, (p, r)
    finally:
        g.page.close()


def test_the_night_is_darker_than_the_day_but_for_your_lamp(browser, server):
    """The land was as bright at night as at noon. The hour's light is the game's own (daylight.js): the meadow far
    from you is much darker at night; by you, in your lamp, it is lighter than out there."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        lum = lambda dx: sum(g.js(AT, [x + dx + .5, y + 2.5, 0]))
        g.hour(.3); day = lum(9)
        g.hour(.9); night, near = lum(9), sum(g.js(AT, [x - .5, y + 1.5, 0]))      # (near: beside the box of the cell X digs, south of you: a cube now, its front lay on the px two tiles south)
        assert night < .7 * day and near > night + 30, (day, night, near)
    finally:
        g.page.close()


def test_a_campfire_the_land_hides_lights_nothing_in_front_of_it(browser, server):
    """A lamp's light is a picture laid over the land with no depth: a campfire behind a wall lit the wall's top and
    the meadow in front of it, a round glow through the land (the owner: "moonlight shouldn't be visible through
    blocks"). With a wall six levels high just south of it, the land in front is as dark as with no fire at all."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.hour(.9); near = [x + 6.5, y - 4.5, 0]                                   # (with no wall: the fire lights the meadow south of it)
        g.stamp(4, -6, ["..^..", "....."], levels=["00000"] * 2); g.rest(); on = sum(g.js(AT, near))
        g.stamp(4, -6, ["....."], levels=["00000"]); g.rest(); off = sum(g.js(AT, near))
        assert on > off + 30, (on, off)
        wall = ["....."] * 3, ["66666"] * 3
        g.stamp(4, -6, ["..^..", *wall[0]], levels=["00000", *wall[1]]); g.rest()
        pts = [[x + 6.5, y - 4.5, 6], [x + 5.5, y - 3.5, 6], [x + 7.5, y - 2.2, 0]]   # (the wall's top over the fire, and the meadow just south of the wall)
        lit = [sum(g.js(AT, p)) for p in pts]
        g.stamp(4, -6, ["....."], levels=["00000"]); g.rest()
        dark = [sum(g.js(AT, p)) for p in pts]
        assert all(a <= b + 12 for a, b in zip(lit, dark)), (lit, dark)
    finally:
        g.page.close()


far = lambda a, b: sum(abs(p - q) for p, q in zip(a, b)) > 40
# the colour of the screen `up` art px over a point of the land
UP = """([x, y, z, up]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth;
  return Array.from(HdLook.read(Math.round(p[0] * k), Math.round((p[1] - up * zoom) * k), 1, 1).data).slice(0, 3); }"""
# a bed's card (hd_things.js) for a place X art px right of the screen's middle: [its lean, its width, how many of its px are not the sprite's own]
CARD = """([x, y, X]) => { const s = objectSprite('B', x, y, 0), c = HdThings.card('B', x, y, s, X), g = c.canvas.getContext('2d').getImageData(0, 0, c.canvas.width, c.canvas.height).data;
  const q = document.createElement('canvas'); q.width = 16; q.height = 32; const h = q.getContext('2d'); h.drawImage(s[0], s[1], s[2], 16, 32, 0, 0, 16, 32); const d = h.getImageData(0, 0, 16, 32).data;
  let off = 0; if (c.canvas.width === 16) for (let i = 0; i < d.length; i += 4) if (d[i + 3] >= 128 && (d[i] !== g[i] || d[i + 1] !== g[i + 1] || d[i + 2] !== g[i + 2])) off++;
  return [c.lean, c.canvas.width, off, c.y]; }"""


def test_a_bed_is_its_own_picture_px_for_px_with_a_top_a_side_and_a_shadow(browser, server):
    """Furniture was its flat picture stood up on tilted ground; then boxes that squeezed its art. A bed is a card
    (hd_things.js): every px of it is the sprite's own, wherever it is on the screen (it leant off to a side: it read
    as broken); on the screen its foot board and its blanket are there, one over the other, and a shadow lies on the
    ground under it."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        bx, by = x + 1, y - 2
        g.stamp(1, -2, ["B"]); g.rest()
        lean0, w0, off, foot = g.js(CARD, [bx, by, 0])
        assert (lean0, w0, off) == (0, 16, 0)
        assert g.js(CARD, [bx, by, 140])[:3] == [0, 16, 0]
        board, blanket = g.js(UP, [bx + .5, by + foot, 0, 2]), g.js(UP, [bx + .5, by + foot, 0, 9])
        assert not green(board) and far(board, blanket), (board, blanket)
        assert any(b.get("shade") for b in g.js("([x, y]) => HdThings.at(x, y)", [bx, by]))
        shade, meadow = [g.js(AT, [bx + d, by + foot + .12, 0]) for d in (.3, .5, .7)], [g.js(AT, [bx + d, by + 2.6, 0]) for d in (.3, .5, .7)]
        assert max(map(sum, shade)) < max(map(sum, meadow)) - 40, (shade, meadow)
    finally:
        g.page.close()


PUT = """async ([list, stand]) => { const bad = [];
  for (const [x, y, z, item] of list) { const s = stand.find((q) => (q[0] - x) ** 2 + (q[1] - y) ** 2 + ((z - q[2]) * .5) ** 2 <= 6 && !(q[0] === x && q[1] === y));
    await rpc('dev_teleport', {x: s[0], y: s[1], z: s[2]}); const r = await rpc('act', {tool: 'place', args: {x, y, item, z}}); if (!r.ok) bad.push([x, y, z, item, r.detail || r.error]); } return bad; }"""
ROOF = "([x, y]) => (HdThings.at(x, y) || []).some((b) => b.z >= 16)"
ROOFS = """`the roof's tiles' boxes [z, h] ${JSON.stringify([[%d, %d], [%d, %d]].map(([x, y]) => (HdThings.at(x, y) || []).map((b) => [b.z, b.h])))}, the things' key ${HdThings.key()}, floors ver ${Floors.ver}, the built place you are in ${JSON.stringify(Floors.eye())}`"""   # (...as words, read with the picture: waits.py snap)
# until the HD look's land is made (not being made, the look live), `n` frames at the most -> the frames it took, -1 if it was not
MADE = """(n) => new Promise((ok) => { let k = 0; const f = () => { if (HdLook.live && !HdLook.busy) ok(k); else if (++k > n) ok(-1); else requestAnimationFrame(f); }; f(); })"""


def test_a_built_house_has_its_roof_outside_and_is_open_inside(browser, server):
    """Walls, a door, a roof laid block by block (floors.js). From outside the roof is drawn, over walls that stand
    up to it; inside it the roof is open (the game's own rule for what is over your head) and you see the room."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        x0, y0 = x - 1, y - 5
        g.stamp(-1, -5, ["WWWW", "WnnW", "W+WW"])
        g.rpc("dev_give", items={"roof": 12})
        room = [[x0 + 1, y0 + 1, 0], [x0 + 2, y0 + 1, 0]]
        assert g.js(PUT, [[[x0 + i, y0 + j, 3, "roof"] for j in (2, 1, 0) for i in range(4)], room]) == []
        over = [x0 + 1.5, y0 + 1.5, 3]                                      # (a point of the roof's top, over the room)
        g.rpc("dev_teleport", x=x, y=y, z=0); g.arrive()
        # (outside: read once the page has the roof, the window you had in the room while it was laid is shut, and the land is
        # made again: read before, it was the meadow under it, [174, 212, 153]: the roof came a tick later, or still cut by the window)
        g.wait(f"({ROOF})([{x0 + 1}, {y0 + 1}]) && HdLook.win.a === 0", timeout=8000)
        g.rest(); (out,), said = g.snap([over], say=(say := ROOFS % (x0 + 1, y0 + 1, x0 + 3, y0 + 2)))   # (the px with the state its frame was drawn from, in one task: AT read one frame's picture with another's projection and land, the meadow under the roof with the roof in the look's things, [174, 212, 153] then [151, 187, 142], #606)
        assert g.js(ROOF, [x0 + 1, y0 + 1]) and not green(out), f"outside, the roof's top {out}: {said}"   # outside: the roof, drawn
        wall = max(b["z"] + b["h"] for b in g.js("([x, y]) => HdThings.at(x, y)", [x0, y0 + 1]) if b["z"] < 32)
        assert wall == 32                                                    # (the wall under it: up to the roof block's underside, two blocks of 16 px)
        g.rpc("dev_teleport", x=x0 + 1, y=y0 + 1, z=0); g.arrive()
        # (the view come to the room: read once you are seen whole. Read the frame you arrived, a runner's view was still opening
        # over you, the roof's cut on its way: 0.59 of you seen)
        # (the land made again with you in the room, then the eye and the disc at rest, then read: the look makes its land a few
        # ms a frame, so at 200 ms frames that takes seconds where 16 ms frames take a fraction: waited for in frames, not in a
        # time. Read on a fixed 8 s, the land shown was the last one finished, from before you came in: its south wall whole
        # over you, 0.6 of you seen, busy still: #291)
        made = g.js(MADE, 900)
        g.rest()
        try:
            assert made >= 0 and g.js("HdLook.catSeen()") > .8
        except Exception:
            probe = g.js(f"""(() => {{ const dx = {x0} + 1, dy = {y0} + 2, me = myPos(); return {{
              seen: HdLook.catSeen(), me: me && [me.x, me.y], door: combAt(dx, dy), occ: [...occupied].join(" "),
              doorTile: HdLook.win.tiles.some((t) => t[0] === dx && t[1] === dy), win: [HdLook.win.n, HdLook.win.a], tiles: HdLook.win.tiles.map((t) => t.slice(0, 4).join(",")).join(" "),
              roof: HdLevel.cover.roof, key: HdThings.key(), builds: HdLook.builds, busy: HdLook.busy, rise: Floors.rise(ents.get("agent" + myId)),
              place: HdLevel.place && [HdLevel.place.tx, HdLevel.place.ty, HdLevel.place.L, HdLevel.place.free], fver: Floors.ver, landVer: typeof landVer !== "undefined" ? landVer : null,
              doorBoxes: (HdThings.at(dx, dy) || []).map((b) => [b.z, b.h]), wallBoxes: (HdThings.at(dx + 1, dy) || []).map((b) => [b.z, b.h]),
              cells: [...(Floors.cells(dx, dy) || new Map()).keys()], thing0: Floors.thingAt(dx, dy, 0) }}; }})()""")
            raise AssertionError(("you are not seen whole in the room", g.js("HdLook.catSeen()"), "frames to make the land", made, probe)) from None
        (inside,), isaid = g.snap([over], say=say)
        assert not g.js(ROOF, [x0 + 1, y0 + 1]) and not g.js(ROOF, [x0 + 3, y0 + 2]), f"the roof is still there inside: {isaid}"
        assert sum(abs(p - q) for p, q in zip(out, inside)) > 20, f"outside {out}, inside {inside}; outside: {said}; inside: {isaid}"   # (the roof's wood, then the north wall's planks seen crisp: nothing nearer than ten tiles is under the lens now)
    finally:
        g.page.close()


def test_the_aim_goes_round_the_piece_as_it_is_drawn(browser, server):
    """Pointing at a chest (a card) and at a wall (a box in the land): the aim's corners go round what is drawn, not
    round the old flat picture's place: the chest's own px (14 wide, 11 high), the wall's block that is aimed at (a tile
    wide, one block high, its top over its front: a wall is blocks, #457, and the aim is one of them: corners round both
    blocks of the wall are "way much taller than a block", the owner, #535)."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.stamp(1, -1, ["C"]); g.stamp(-2, -1, ["W"]); g.rest()
        z = g.js("zoom")
        p = g.js("([x, y]) => { const s = objectSprite('C', x, y, 0), c = HdThings.card('C', x, y, s), f = HdLook.screenOf(x + .5, y + c.y, 0); return [f[0], f[1] - 5 * zoom, c.b]; }", [x + 1, y - 1])
        g.page.mouse.move(p[0], p[1]); g.until(f"(() => {{ const r = HdLook.aim; return !!r && r.x - {z} <= {p[0]} && {p[0]} <= r.x + r.w + {z} && r.y - {z} <= {p[1]} && {p[1]} <= r.y + r.h + {z}; }})()")   # (the aim round what the pointer is on)
        r, b = g.js("HdLook.aim"), p[2]
        assert r and abs(r["w"] - (b[2] - b[0] - 1) * z) <= z and abs(r["h"] - (b[3] - b[1] - 1) * z) <= z, (r, b)
        assert r["x"] - z <= p[0] <= r["x"] + r["w"] + z and r["y"] - z <= p[1] <= r["y"] + r["h"] + z, (r, p)
        q = g.js("([x, y]) => HdLook.screenOf(x + .5, y + .6, 1)", [x - 2, y - 1])
        g.page.keyboard.down("Shift"); g.page.mouse.move(q[0] + 1, q[1]); g.page.mouse.move(q[0], q[1]); g.until(f"(() => {{ const a = aimedTile(); return !!a && a.p.x === {x - 2} && a.p.y === {y - 1}; }})()"); n = g.js("HdLook.n"); g.until(f"HdLook.n > {n}")      # (Shift: take it down: the wall itself is aimed at; the aim is written as a frame is drawn, hd_marks.js, and aimedTile() reads the pointer at once: the aim read is one drawn once it was on the wall, not the frame before, still round the chest, #699)
        r = g.js("HdLook.aim"); g.page.keyboard.up("Shift")
        assert g.js("([x, y]) => { const a = aimedTile(); return a && a.p.x === x && a.p.y === y; }", [x - 2, y - 1]), "the pointer on a wall's front names the wall"
        assert r and 16 * z <= r["w"] <= 19 * z and 19 * z <= r["h"] <= 24 * z and r["x"] - z <= q[0] <= r["x"] + r["w"] + z, f"the aim {r}, the pointer {q}, zoom {z}"   # (16 px wide and the lean of its sides; the one block aimed at, the wall's top one: its 13 px up, and its top's 16 px seen from the south, 9 px: 22, the same 3 under and 2 over as the two blocks' 32 to 37 had, #535)
    finally:
        g.page.close()


def test_a_block_beside_a_roof_shows_its_side(browser, server):
    """Planks north, west and east of a roof block on their level: each keeps the side that faces the roof (a roof is
    7 px of shingles and a pitch, it does not cover a side of 16), and the north one's is seen over the roof: wood,
    where the meadow behind showed through (#492)."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        bx, by = x + 3, y - 4
        g.rpc("dev_give", items={"plank": 3, "roof": 1})
        blocks = [[bx + 1, by, 1, "plank"], [bx, by + 1, 1, "plank"], [bx + 2, by + 1, 1, "plank"], [bx + 1, by + 1, 1, "roof"]]
        assert g.js(PUT, [blocks, [[bx + 1, by + 3, 0], [bx + 1, by - 2, 0]]]) == []
        g.rpc("dev_teleport", x=x, y=y, z=0); g.arrive()
        g.until(f"(([x, y]) => [[x + 1, y], [x, y + 1], [x + 2, y + 1], [x + 1, y + 1]].every(([i, j]) => (HdThings.at(i, j) || []).length))([{bx}, {by}]) && HdLook.win.a === 0", 1200)
        made = g.js(MADE, 900)
        g.rest()
        sides = g.js("""([x, y]) => [[x + 1, y], [x, y + 1], [x + 2, y + 1]].map(([i, j]) => (HdThings.at(i, j) || []).filter((b) => b.z === 0 && b.h === 16)
          .map((b) => [!!b.front, !!b.west, !!b.east]))""", [bx, by])
        face = g.js(AT, [bx + 1.5, by + 1, .8])                               # (the north block's south side, 13 px up it: over the roof's shingles, which end 9 px up)
        said = str(("sides [front, west, east] of the blocks north, west, east of the roof", sides, "the north one's side, 13 px up", face, "frames to make the land", made,
                    "cells", g.js("([x, y]) => [[x + 1, y], [x, y + 1], [x + 2, y + 1], [x + 1, y + 1]].map(([i, j]) => JSON.stringify([...(Floors.cells(i, j) || new Map()).entries()]))", [bx, by])))
        assert made >= 0 and [len(s) for s in sides] == [1, 1, 1], said
        assert sides[0][0][0] and sides[1][0][2] and sides[2][0][1], said     # the side facing the roof: north block's front, west block's east, east block's west
        assert not green(face) and face[0] > face[2] + 20, said               # wood (the planks' face), not the meadow behind the block
    finally:
        g.page.close()
