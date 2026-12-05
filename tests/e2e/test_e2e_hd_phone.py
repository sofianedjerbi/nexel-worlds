"""The HD look on a phone (390 x 844 held upright, 3 device px a CSS px, touch): it was only ever looked at on a desk's
screen at 1 device px a CSS px. There the land was half the size it should be, two fifths of the screen were sky, the
land ran out under you, and what stood more than six rows south of you was not drawn."""

import pytest
from game import Game, new_name

AT = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth;
  return Array.from(HdLook.read(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data).slice(0, 3); }"""
meadow = lambda c: c[1] > c[0] and c[1] > c[2] + 50          # (the meadow's green; a wall is grey)


def phone(browser, server, w=390, h=844):
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True, device_scale_factor=3)
    g = Game(ctx.new_page(), server)
    g.join(new_name("hp"), 2)
    g.js("setOpt('names', false); setOpt('hints', false)")
    g.rpc("dev_creatures", clear=60)
    g.clear_area(12)
    g.rest()
    cdp = ctx.new_cdp_session(g.page)
    g.touch = lambda kind, pts=(): cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    return ctx, g


def test_the_land_is_the_size_the_zoom_says_and_fills_a_screen_held_upright(browser, server):
    ctx, g = phone(browser, server)
    try:
        x, y = g.pos()
        assert g.js("HdLook.on && devicePixelRatio === 3 && zoom === 2")
        a, b = (g.js("([x, y]) => HdLook.screenOf(x, y, 0)", [x + d, y + .5]) for d in (0, 1))
        assert abs(b[0] - a[0] - 16 * 2) < 1.5, (a, b)                 # a tile where you stand: 16 art px of `zoom` CSS px each (it was half that)
        me = g.js("([x, y]) => HdLook.screenOf(x + .5, y + .5, 0)", [x, y])
        assert abs(me[0] - 195) < 2 and 380 < me[1] < 470, me          # you: in the middle
        assert g.js("HdLook.catSeen()") > .8                           # and drawn there, px for px
        g.js("setOpt('view', 17)"); g.rest()                           # (the old Normal on a phone: 17 tiles; the default, 13, is the desk's, more sky here)
        assert g.js("HdLook.sky(0).line") < .3 * 844                   # the sky: under three tenths of the screen (it was two fifths)
        g.js("setOpt('view', OPT_DEFAULT.view)")
        g.stamp(0, 10, ["%"]); g.rest()                           # a wall ten rows south of you, near the bottom: drawn (nothing was past six rows)
        foot = g.js("([x, y]) => HdLook.screenOf(x + .5, y + 11, 0)", [x, y])
        assert 600 < foot[1] < 844, foot
        seen = g.js(AT, [x - 2.5, y + 10.5, 0]), g.js(AT, [x + .5, y + 10.68, 1])      # (the wall's front: a wall is a thin box in the middle of its tile, hd_things.js, not a card at its south edge)
        assert meadow(seen[0]) and not meadow(seen[1]), seen
        assert not g.errors, g.errors
    finally:
        ctx.close()


def test_a_tap_goes_to_the_tile_under_the_finger(browser, server):
    ctx, g = phone(browser, server)
    try:
        x, y = g.pos()
        for dx, dy in [(2, -1), (-3, 4), (4, 6)]:
            p = g.js("([x, y]) => HdLook.screenOf(x + .5, y + .5, 0)", [x + dx, y + dy])
            got = g.js("([a, b]) => tileAtScreen(a, b)", p)
            assert (got["x"], got["y"]) == (x + dx, y + dy), (dx, dy, got)
        p = g.js("([x, y]) => HdLook.screenOf(x + .5, y + .5, 0)", [x + 2, y - 1])
        g.page.touchscreen.tap(p[0], p[1])
        g.wait(f"myPos().x === {x + 2} && myPos().y === {y - 1}", 15000)
        g.rest()                                                                          # (the body and the camera at rest there: the next tile's px is where it will stay)
        p = g.js("([x, y]) => HdLook.screenOf(x + .5, y + .5, 0)", [x - 1, y + 3])      # (left of you: the stick's side of the screen: a tap there is a tap on the tile too)
        assert g.js("([a, b]) => document.elementFromPoint(a, b).id", p) == "pad"
        g.page.touchscreen.tap(p[0], p[1])
        try:
            g.wait(f"myPos().x === {x - 1} && myPos().y === {y + 3}", 20000)
        except Exception as e:  # noqa: BLE001 - where you are: walked part of the way (slow), or the tap was not a walk
            raise AssertionError((g.js("[myPos(), !!walking]"), [x - 1, y + 3])) from e
        assert not g.errors, g.errors
    finally:
        ctx.close()


def test_a_pinch_with_one_finger_on_the_sticks_side_zooms_and_does_not_walk(browser, server):
    """Held upright, the left of the screen is the stick's: a pinch across the middle put a finger on it, walked you
    away and did not zoom."""
    ctx, g = phone(browser, server)
    try:
        pos = g.pos()
        pts = lambda d: [(195 - d, 420), (195 + d, 420)]
        assert g.js("(() => { const r = $('pad').getBoundingClientRect(); return 195 - 40 < r.right && 420 > r.top; })()")   # (the left finger is on the stick's side)
        g.touch("touchStart", pts(40))
        for i in range(1, 9):
            g.touch("touchMove", pts(40 + 10 * i)); g.sleep(40)
        g.touch("touchEnd"); g.until("zoom > 2 && !stick"); g.rest()   # (the zoom glided to the pinch's, the page settled)
        assert g.js("zoom") > 2 and g.pos() == pos and not g.js("!!stick")
        g.touch("touchStart", [(80, 600)])                            # and the stick still walks, alone
        for i in range(1, 6):
            g.touch("touchMove", [(80 + i * 8, 600)]); g.sleep(30)
        g.wait(f"myPos().x > {pos[0]}", 4000)
        g.touch("touchEnd")
        assert not g.errors, g.errors
    finally:
        ctx.close()


# What 60 frames ask of the GPU: the largest picture any WebGL draw paints into, the draws of a frame that was drawn, how often something
# the screen's size was painted on a 2D canvas, how many frames were not drawn at all
COST = """() => new Promise((done) => { const P = WebGL2RenderingContext.prototype, D = CanvasRenderingContext2D.prototype, C = {gl: 0, calls: 0, big: 0, same: 0, n: 0, draws: 0, why: {}};   // (why: what made each frame be drawn again, counted (vox_style.js why; '': the land's picture is the last one, the sky's, the sea's or the marks' is new): what a red of the still frames says, #470)
  const keep = [P.drawArrays, D.drawImage, D.fillRect, D.clearRect], area = (g, px) => { const t = g.getTransform(); if (Math.min(px * Math.abs(t.a * t.d), g.canvas.width * g.canvas.height) > 300000) C.big++; };
  P.drawArrays = function (...a) { const v = this.getParameter(this.VIEWPORT); C.gl = Math.max(C.gl, v[2] * v[3]); C.draws++; return keep[0].apply(this, a); };
  D.drawImage = function (...a) { area(this, a.length >= 9 ? a[7] * a[8] : a.length >= 5 ? a[3] * a[4] : a[0].width * a[0].height); return keep[1].apply(this, a); };
  D.fillRect = function (...a) { area(this, a[2] * a[3]); return keep[2].apply(this, a); }; D.clearRect = function (...a) { area(this, a[2] * a[3]); return keep[3].apply(this, a); };
  const f1 = frame; frame = function (now) { const d0 = C.draws; f1(now); C.n++; if (HdLook.drew) { C.calls = Math.max(C.calls, C.draws - d0); const y = HdLook.why || 'sky, sea or marks'; C.why[y] = (C.why[y] || 0) + 1; } else C.same++;
    if (C.n >= 60) { frame = f1; [P.drawArrays, D.drawImage, D.fillRect, D.clearRect] = keep; done(C); } }; })"""


def test_a_frame_costs_a_phone_little_one_small_picture_nothing_the_screens_size_few_draws_few_chunks(browser, server):
    """"Very laggy on phone": the classic frame was still painted under this look (its sky through a shader at the screen's size,
    1.3 million px; its pictures sent to the GPU every frame), and the look's own picture was laid on the game's canvas at that
    size; every tile walked made the whole land again."""
    ctx, g = phone(browser, server)
    try:
        g.hour(.3, still=True)                            # (by day: at dusk and night the hour's light is one draw more a frame, the light's picture: the count is read at a named hour, #397, and the night's below, #399)
        g.wait("HdLook.live && !HdLook.busy && HdView.el")
        g.known()                                          # (the chunks counted below are the ones this test's tiles make: nothing of the join's land is still to be told, waits.py)
        g.js("(() => { window.__told = []; const t = HdLook.touch, w = HdLook.wet, bx = HdLook.touchBox; HdLook.touch = (x, y) => { __told.push(x + ',' + y); t(x, y); }; HdLook.wet = (x, y) => { __told.push('water ran at ' + x + ',' + y); w(x, y); }; HdLook.touchBox = (...a) => { __told.push('a block came: ' + a); bx(...a); }; })()")   # (every tile the look is told of, for a red of the chunks' counts)   # (and the two other tellings that take chunks out of its store: water that ran, flow.js, a chunk each; a block come in, render.js: one chunk over the nine of a tile with neither says the chunks' own key moved, hd.js chunkKey, #538)
        assert g.js("[HdView.el.width, HdView.el.height, HdView.el.style.width, HdView.el.nextElementSibling === cv, getComputedStyle(HdView.el).imageRendering]") == [195, 422, "390px", True, "pixelated"]   # ONE canvas for the world, an art px a px, under the game's
        c = max(((g.page.evaluate(COST), g.frames(3))[0] for _ in range(3)), key=lambda c: c["same"])     # (the best of three rounds, README.md rule 6: on a busy machine a frame comes so late that something has always moved since the last: 1 still frame in 60, with two browsers at work. Three frames between two rounds: the count's last frame puts the game's own back)
        assert 0 < c["gl"] <= 195 * 422, c            # no WebGL draw into anything bigger than the art's own picture (the classic sky: 780 x 1688)
        assert 0 < c["calls"] <= 10, c                 # a frame's draws (they were 25, and the classic picture's)
        assert c["big"] <= 20, c                       # the game's canvas: wiped when what is written changed, not each frame (it was 4 screens of px a frame)
        # and a frame in which nothing moved is not drawn again. (Counted over sixty frames as they come, 3 or more on a free
        # machine; on a busy one a frame comes so late that something has always moved, 0 in three rounds with two browsers at
        # work: there, the same frame asked for twice, README.md rule 2: the second is not drawn)
        # (the same frame: the same instant on every clock the game reads, the wall's too, held for the two. Your body's breath is a picture every 140 ms of
        #  it: between the two frames, 100 ms and more of work apart on a runner, it changed one time in three: "pictures", "sprites", #470)
        twice = "(() => { const raf = window.requestAnimationFrame, T = performance.now(), clk = performance.now; window.requestAnimationFrame = () => 0; performance.now = () => T; try { frame(T); frame(T); } finally { window.requestAnimationFrame = raf; performance.now = clk; } (window.__twice = window.__twice || []).push(HdLook.drew ? HdLook.why || 'sky, sea or marks' : 'still'); return !HdLook.drew; })()"
        assert c["same"] >= 3 or any(g.js(twice) for _ in range(3)), f"sixty frames: {c}; the same frame twice, three times: {g.js('JSON.stringify([window.__twice, HdLook.busy, HdLook.builds, HdLook.made, clock.phase])')}"    # (three times: what the look looks for four times a second may fall between the two)
        READ = "JSON.stringify({builds: HdLook.builds, made: HdLook.made, busy: HdLook.busy, box: HdLook.box, far: HdLook.far, me: [myAt.x, myAt.y], hour: Light.now().dark, things: HdThings.key(), thingsFar: HdThings.key(false), floors: Floors.ver, told: __told.splice(0), remade: HdLook.work.remade, undrawn: [...blocks.values()].filter((b) => !b.drawn).map((b) => b.bx + ',' + b.by), view: viewRect(6)})"   # (what a red of the chunks' counts says: the lands made since, the tiles of the land round the eye before and after, #472; each chunk the last land made again and why, #660)
        was = g.js(READ); b0 = g.js("HdLook.builds"); g.stamp(1, 0, ["%"]); g.wait(f"HdLook.builds > {b0} && !HdLook.busy")
        assert 1 <= g.js("HdLook.made") <= 9, f"before the tile: {was}, after: {g.js(READ)}"       # a tile changed: its chunk and the ones round it, not the land (some 40 chunks)
        # and on a chunk's border as anywhere (chunks of 8 tiles: the tile whose x is a multiple of 8): the look is told the changed tile
        # alone, not the tiles the classic picture draws again round it, which reached a fourth column of chunks from there (12, #472)
        bx = 8 - g.pos()[0] % 8 + (8 if g.pos()[0] % 8 == 7 else 0)   # (the next border when the first tile, x + 1, is on one: the same tile walled twice changed nothing, no land was made, #538)
        was = g.js(READ); b0 = g.js("HdLook.builds"); g.stamp(bx, 0, ["%"]); g.wait(f"HdLook.builds > {b0} && !HdLook.busy")
        assert 1 <= g.js("HdLook.made") <= 9, f"a tile {bx} east, on a chunk's border: before it: {was}, after: {g.js(READ)}"
        x, y = g.pos(); b0 = g.js("HdLook.builds"); g.page.keyboard.down("a"); g.wait(f"myAt.x <= {x - 1}"); g.page.keyboard.up("a"); g.wait(f"HdLook.builds > {b0} && !HdLook.busy")
        assert g.js("HdLook.made") <= 16 and g.js("HdLook.catSeen()") > .8, f"from {(x, y)}, seen {g.js('HdLook.catSeen()')}: {g.js(READ)}"   # a tile walked: only the chunks coming into view (a column or a row of them at the most, and where a tile just changed)
        # and by night no more draws than that: the hour's wash is in the shaders, on each px as it is drawn, and the light's picture
        # (a lamp on you) is the one draw the night adds (they were two, 11 draws a frame, #399)
        for phase in (.75, 0):                               # (nightfall, and the night's end: the hours the wash and the lamps are both on)
            g.hour(phase, still=True); g.wait("!HdLook.busy")
            assert g.js("(() => { const h = Light.now(); return !!(h.lamps && h.wash[3] > .004); })()"), f"hour {phase}: no wash or no lamp's light, nothing is measured: " + g.js("JSON.stringify(Light.now())")
            n = max(((g.page.evaluate(COST), g.frames(3))[0] for _ in range(3)), key=lambda c: c["calls"])     # (the costliest of three rounds)
            assert 0 < n["calls"] <= 10, f"hour {phase}: a night frame's draws: {n}"
    finally:
        ctx.close()
