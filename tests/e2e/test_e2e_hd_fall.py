"""The HD look at a cliff and behind things (hd.js, vox_style_glsl.js, vox_style_land.js): the edge over a drop that
hurts is drawn as a step's, no dark rim; walking off it the eye stays while you fall and then comes down to you, no
frame of it a jump; and what stands in front of you is one px in two round you, you behind it."""


import pytest
from test_e2e_hd_sun import hd

# a px of the land's top at (x, y, z), a tile's fraction in: the sum of r, g, b
PX = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = devicePixelRatio, d = HdLook.read(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data; return d[0] + d[1] + d[2]; }"""
REC = """(() => { window.__r = []; window.__on = true; const f = () => { const p = ents.get('agent' + myId), fl = falling(p, performance.now());
  __r.push([HdLook.level[0], HdLook.level[1], (fl && fl.air) || Leap.on() || Leap.gliding() ? 1 : 0, performance.now(), Leap.on() || Leap.gliding() ? 1 : 0]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""


def cliff(g):
    """You on a terrace 9 levels over the meadow north of you: three tiles wide, its rim a tile north."""
    x, y = g.pos()
    g.stamp(-3, -4, ["......."] * 7, levels=["0000000"] * 3 + ["0099900"] * 3 + ["0000000"])
    g.rpc("dev_teleport", x=x, y=y)
    g.arrive()
    return x, y


def test_the_edge_over_a_drop_that_hurts_has_no_dark_rim_as_a_step_has_none(browser, server):
    """It had a dark rim 2 px wide all along it, to tell a cliff from a step: "ugly dark borders on cliffs and above
    holes". The edge is drawn as a step's, the cap's own outline; the faces under it show the drop."""
    g = hd(browser, server)
    g.js("setOpt('shader', 'off'); setOpt('clouds', 0); setOpt('shadows', 0)")
    x, y = cliff(g)
    g.stamp(-2, -1, ["."], levels=["8"])                                # a step of one level down, west of the terrace
    g.rest()
    mid = g.js(PX, [x + 1.5, y - .5, 9])
    # (a tile's edge is a px of the screen's on the screen's way down only where the picture's pin puts it: .97 of a tile
    #  in, the north rim was read one px past the edge, on the meadow far below, by where the pin lay (hd.js pin: since it
    #  is made at your feet's level). The rim is a px and a half wide there: read .93 in, inside it wherever the pin is)
    east, north = g.js(PX, [x + 1.93, y - .5, 9]), g.js(PX, [x + 1.5, y - .93, 9])
    step = g.js(PX, [x - .93, y - .5, 9])
    assert step > mid * .7 and east > mid * .7 and north > mid * .7, (mid, step, east, north)   # the cliff's edge as the step's: the cap's own outline, no more (the rim was 187 of 484)


@pytest.mark.stepped   # (the eye's move frame by frame: the page's time a 60th a frame, whatever the machine, #426)
@pytest.mark.parametrize("by", ["world", "key"])
def test_off_a_cliff_the_eye_stays_while_you_fall_and_comes_down_with_no_jump(browser, server, by):
    g = hd(browser, server)
    x, y = cliff(g)
    g.wait("HdLook.level[1] === 9", timeout=4000)                       # (the eye come up to you)
    g.js(REC)
    # (two ways off the rim, two falls. The world moving you, no key held: the body's own fall (jump.js fallOf, its `air`). Your own walk, ArrowUp held
    # until the world has you down: let go before the rim (the world's place leads yours) it is the body's own again, after it the walk's own through
    # the air (leap.js dropDue), by when the answer came. A frame "in the air" is either: read as the body's `air` alone, the walk's fall was "0 >= 3", #426)
    if by == "world":
        g.rpc("dev_teleport", x=x, y=y - 2)
    else:
        g.page.keyboard.down("ArrowUp")
        g.wait(f"myPos().y <= {y - 2} && !falling(ents.get('agent' + myId), performance.now()) && !Leap.on() && !Leap.gliding()", timeout=8000)
        g.page.keyboard.up("ArrowUp")
    g.wait("HdLook.level[1] === 0", timeout=8000)
    r = g.js("(() => { __on = false; return __r; })()")
    said = str({"[you, the eye, in the air, ms, in a leap] a frame": [[v[0], round(v[1], 3), v[2], round(v[3]), v[4]] for v in r]})
    air = [v for v in r if v[2]]
    assert by == "key" or not any(v[4] for v in r), said            # (the world's move: no leap, the fall is the body's own)
    assert len(air) >= 3, said                                          # it fell, over some frames (a desktop draws 9 or more of it, a renderer with no GPU 7)
    assert min(v[1] for v in air) >= 8.5, air                           # the eye stayed up while the body came down
    # the eye's way a 60th of a second, and how long it took to come down: it eases in time, and a slow frame holds more of it
    # (on the page's own clock, a 60th a frame (stepped): on the machine's, this recorder read the time after the look had drawn, so after a frame that
    # drew for 40 ms and one that drew for 5 it counted 7.7 ms for an eye the look had moved by 42: 1.69 "in a 60th", #426)
    steps = [(abs(b[1] - a[1]) * 1000 / 60 / max(1000 / 60, b[3] - a[3]), a[3], b[3]) for a, b in zip(r, r[1:])]
    assert max(s for s, _, _ in steps) < 1.5, str(max(steps)) + " " + said   # (it was 9 levels in one frame: over 8 the eye went there at once)
    moving = [(t0, t1) for s, t0, t1 in steps if s > .05]
    assert moving and moving[-1][1] - moving[0][0] >= 180, moving       # down to you over a fifth of a second or more (a dozen frames on a desktop)


# frames that take `ms` each (a slow phone, a busy machine): the page spins that long in every frame; 0: no more
SLOW = """(ms) => { const on = window.__slow; window.__slow = ms; if (!on && ms) { const f = () => { const t = performance.now(); while (performance.now() - t < window.__slow) { /* spin */ }
  if (window.__slow) requestAnimationFrame(f); }; requestAnimationFrame(f); } return 1; }"""
EYE = """(() => { window.__r = []; window.__on = true; const f = () => { __r.push(HdLook.level[1]); if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""


@pytest.mark.realtime                                       # (frames of chosen lengths, on purpose: the machine's time)
def test_with_frames_of_any_length_the_eye_comes_to_you_and_never_past_and_the_window_is_right(browser, server):
    """(the eye's spring was stepped a frame at a time: with frames over 83 ms it swung wider at each one, to 40 levels
    off, then jumped. Its exact answer now, hd.js)"""
    g = hd(browser, server)
    x, y = cliff(g)
    z = g.js(f"topAt({x + 8}, {y + 6})")
    g.rpc("dev_col", tiles=[[x + 8 + i, y + 6 + j] for j in (-1, 0, 1) for i in (-1, 0, 1)], col=[z - 14, z - 11, z])   # a room under 11 levels of land
    g.wait("HdLook.level[1] === 9", timeout=4000)
    for ms in (20, 100, 250):
        g.js(SLOW, ms)
        for to, lv in (((x, y + 3), 0), ((x, y), 9)):                   # down to the meadow, up to the terrace: 9 levels each way
            g.js(EYE)
            g.rpc("dev_teleport", x=to[0], y=to[1])
            g.wait(f"HdLook.level[0] === {lv} && HdLook.level[1] === {lv}", timeout=15000)
            r = g.js("(() => { __on = false; return __r; })()")
            assert min(r) >= -.01 and max(r) <= 9.01, (ms, lv, min(r), max(r))      # (never past where it was or where it goes)
            turns = sum(1 for a, b, c in zip(r, r[1:], r[2:]) if (b - a) * (c - b) < -1e-6)
            assert turns == 0, (ms, lv, turns, r)                                  # (one way only: no swing)
    g.js(SLOW, 100)
    g.rpc("dev_teleport", x=x + 8, y=y + 6, z=z - 14)
    g.wait(f"HdLook.win.a === 1 && !HdLook.busy && HdLook.cam.pitch === HdLook.steep && HdLook.level[1] === {z - 14}", timeout=20000)
    g.js(SLOW, 0)
    g.rest()
    wins = g.js(f"[!!HdLook.winAt({x + 8}, {y + 6}), !!HdLook.winAt({x + 8}, {y + 6 - 2}), !!HdLook.winAt({x + 8 + 12}, {y + 6})]")
    assert wins == [True, False, False], wins                           # (the window on your room; no tile of it north of the room or far beside it)
    assert g.js("HdLook.level")[:3] == [z - 14, z - 14, z - 14] and g.js("HdLook.catSeen()") > .8


# the tints of a body (sprites.js agentTint, by its name) far from the meadow's green and the tree's: a pink, a lilac. catSeen counts the px of you within 60 of the
# screen's colour, and the third tint, #b8e0a0 (184, 224, 160), is the grass's own: that body read 0.345 behind a tree every time (the screen there 174, 212, 153), a colour
# and not a hole (#731). The other tints are played everywhere else; this test reads colours, so it takes one that cannot be confused
FAR_TINTS = ("#f4b6b6", "#d3b6ef", "#f3b7d6")


def test_a_tree_in_front_of_you_is_whole_and_none_of_you_shows_through_it(browser, server):
    for _ in range(12):                                                  # (a name is a tint by its hash: one in ten of these three, so the first or the next)
        g = hd(browser, server)
        tint = g.js(f"agentTint({g.name!r})")
        if tint in FAR_TINTS:
            break
        g.page.close()
    assert tint in FAR_TINTS, tint                                       # (before any px is read)
    g.stamp(0, 1, ["T"])
    g.rest()
    seen = g.js("HdLook.catSeen()")
    hits = g.js("HdLook.catHits()")   # (the px of you found on the screen: X, Y, your colour, the screen's. A red's picture was a green's, you hidden: a Mac, 1 run in 10, 0.29 to 0.345)
    state = g.js("'win ' + HdLook.win.kind + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on + ' busy ' + HdLook.busy + ' share ' + HdLook.rawShare + ' hid ' + HdLook.rawHid + ' work ' + JSON.stringify(HdLook.work) + ' listed ' + HdLook.listed()")
    later = [] if seen == 0 else [(g.frames(2), g.js("HdLook.catSeen()"))[1] for _ in range(4)]
    me = g.js("(() => { const s = HdLook.seen && HdLook.seen.me; return s ? [s.canvas.width, s.canvas.height, s.fx, s.fy].join() : 'no sprite'; })()")
    px = g.js("[...document.querySelectorAll('canvas')].map((c) => c.id + ':' + c.width + 'x' + c.height).join(' ')")
    assert seen == 0, f"seen {seen}; px found (X,Y, yours r,g,b, the screen's r,g,b), the first 8 of {hits.count('|') + 1}: {' | '.join(hits.split(' | ')[:8])}; your sprite {me}; canvases {px}; {state}; then {later}"   # (the tree whole, none of you through it: CI measured exactly 0; any px of you seen is a hole in the tree)
