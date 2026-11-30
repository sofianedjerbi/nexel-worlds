"""Jumping and the view: under a roof, up a hill under the open sky, behind a higher step, down off a high one
(web/js/leap.js: the eye, cam, level). The jump itself: test_e2e_leap.py."""

import pytest

from test_e2e_leap import agree, frames, smooth

pytestmark = pytest.mark.e2e


@pytest.mark.stepped
def test_up_a_stair_under_a_roof_with_the_jump_key_never_on_the_land_over_it(game):
    """Up a stair cut under the land, three cells high, the jump key pressed at every step (as the HD stair test
    does): no jump through the air there (no room for its top), so you are never taken for on the land over the
    stair, never put back where the world has you (nothing moves more than its speed in a frame), and the world
    ends where you are. (It jumped into the roof: your level read as the land's top for a dozen frames, the eye tilted
    up and back, and once you were put back 8 tiles.)"""
    game.clear_area(10)
    x, y = game.pos()
    for i in range(1, 7):
        game.rpc("dev_col", tiles=[[x + i, y]], col=[-i, -i + 3, 0])
    game.rest()
    game.rpc("dev_teleport", x=x + 6, y=y, z=-6); game.arrive(); game.face(-1, 0)

    def go():
        game.page.keyboard.down("a")
        for _ in range(80):
            if game.js(f"myPos().x <= {x}"):
                break
            game.page.keyboard.press("Space")
            game.page.wait_for_timeout(100)
        game.page.keyboard.up("a")
    rec = frames(game, go, z0=-6)
    # (the last step's answer may still be on its way when the key comes up: one run in six the world was asked
    # while it had you a tile back, z -1. Wait for the page to have no step in flight, then ask.)
    game.wait("!pred && !walking && !Leap.on()")
    assert game.pos()[0] <= x and game.server()["z"] == 0, (game.pos(), game.server(), game.js("({myAt, pred, srv})"))
    under = [r for r in rec if r[11] > r[10] + 2]                      # (land over you)
    assert under and all(r[10] < 0 for r in under), [r[:2] + r[10:] for r in under if r[10] >= 0][:4]
    smooth(rec, 5)
    agree(game)
    assert not game.errors, game.errors


# every frame: [the eye's pitch, how open the x-ray window is, your x, your y]
VIEW = """() => { window.__vw = []; window.__vwOn = true; const f = () => { const p = ents.get('agent' + myId);
  if (p) __vw.push([HdLook.cam.pitch, HdLook.win.a, p.x, p.y]); if (__vwOn) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


@pytest.mark.stepped
@pytest.mark.parametrize("way", ["S", "N", "E", "W"])
def test_sprint_jumping_up_a_hill_under_the_open_sky_keeps_the_open_view(game, way):
    """"when sprinting and jumping south blocks up (hills) the blocks cause the camera to trigger the underground
    angle": in the air the view took your level as the ground under you, the step ahead higher than it (in front of
    the eye, going south): under the land. Up five steps of a hill, three tiles each, sprinting (each a jump through
    the air), any way: the eye keeps the open sky's pitch and the x-ray never opens."""
    # (the meadow all round the way, out past its end: past ten tiles the world's own hills beside the strip shut you in
    #  (hd_level.js steep: land a level over you in ten ways of sixteen), and the eye tilted as it should, one run in six)
    game.clear_area(30)
    dx, dy = {"S": (0, 1), "N": (0, -1), "E": (1, 0), "W": (-1, 0)}[way]
    n, w = 28, 5                                                              # (tiles along the way, across it)
    lv = ["0" if t < 2 else str(min(5, (t + 1) // 3)) for t in range(n)]     # (five steps up, three tiles each, then the top)
    if dx:
        rows = ["".join(lv if dx > 0 else lv[::-1])] * w
        game.stamp(1 if dx > 0 else -n, -2, ["." * n] * w, levels=rows)
    else:
        rows = [c * w for c in (lv if dy > 0 else lv[::-1])]
        game.stamp(-2, 1 if dy > 0 else -n, ["." * w] * n, levels=rows)
    game.rest()
    pitch = game.js("HdLook.cam.pitch")
    game.js(VIEW)
    key = {"S": "s", "N": "w", "E": "d", "W": "a"}[way]
    # (sprinted until on the hill's top: it was 2400 ms, and a runner whose world came late had you a step short, z 4)
    for k in ("Shift", key):
        game.page.keyboard.down(k)
    game.wait("myAt && myAt.z >= 5", 8000)
    for k in (key, "Shift"):
        game.page.keyboard.up(k)
    # (and until the world's tick has you there too: it makes a flight a stride behind the screen, at the height it left
    # from until it is told where it came down (sim/leaping.py). Read as the screen landed, it had you on the top a level
    # low, z 4 (main's run 45880440852); waited for with nothing unasked of it, never, as a page always has something
    # asked (main's run 45902578064). The tick comes at its own pace, whatever the frames' length)
    game.wait(f"(() => {{ const e = ents.get('agent' + myId).e; return !!e && e.z === 5 && e.x === myAt.x && e.y === myAt.y; }})()", 8000)
    game.rest()
    rec = game.js("(() => { __vwOn = false; return __vw; })()")
    assert game.server()["z"] == 5, game.server()
    assert max(abs(r[0] - pitch) for r in rec) < .5, (pitch, [r for r in rec if abs(r[0] - pitch) >= .5][:4])
    assert max(r[1] for r in rec) == 0, [r for r in rec if r[1] > 0][:4]
    assert not game.errors, game.errors



def test_on_the_lower_step_behind_a_higher_one_your_legs_are_behind_it(game):
    """"on stone steps ... it looks like I am above the border but I am under": standing on a step just north of one a
    level higher, the higher step is between the eye and your legs: they are hidden by it (its edge at your waist),
    not drawn over it one px in two (HdLook.hid 0: the picture's pass of you behind land is not made). Behind land
    higher than that, a wall a level and more over the eye's line to your feet: you still show through it."""
    game.clear_area(8)
    game.stamp(-4, -4, ["." * 9] * 9, levels=["1" * 9] * 4 + ["2" * 9] * 5)
    x, y = game.pos()
    game.rpc("dev_teleport", x=x, y=y - 1, z=1); game.arrive(); game.face(0, 1); game.rest()
    game.settle("HdLook.hid === 0")                                                # (until the look has it, not three frames)
    assert game.js("HdLook.hid") == 0
    game.stamp(-4, 1, ["." * 9] * 4, levels=["4" * 9] * 4)                      # (a wall three levels up just south of you)
    game.settle("HdLook.hid === 1")
    assert game.js("HdLook.hid") == 1
    assert not game.errors, game.errors


# every frame: [your y, the way you face (y), in the air]
FACE = """() => { window.__fc = []; window.__fcOn = true; const f = () => { const p = ents.get('agent' + myId); __fc.push([p.y, p.fy, Leap.on()]); if (__fcOn) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; }"""


# (slow: every frame made 95 ms long by a busy wait, as on a loaded runner. Either way, what the page told the world,
# with where you were (y, its tile, x, its tile, in the air, your height, the keys held) and what it said)
SLOW = """(slow) => { const raf = requestAnimationFrame; window.__slow = slow; window.__told = [];
  const spin = () => { const t = performance.now(); while (performance.now() - t < 95); if (__slow) raf(spin); }; if (slow) raf(spin);
  const f = window.rpc, me = () => { const p = ents.get("agent" + myId); return p && [+p.y.toFixed(2), p.ty, +p.x.toFixed(3), p.tx, Leap.on(), myAt && myAt.z, [...keys].join("")]; };
  window.rpc = (op, extra) => { const e = op === "act" && extra && ["walk", "stop", "jump", "leap"].includes(extra.tool) && [extra.tool, JSON.stringify(extra.args), me()];
    if (e) __told.push(e); return f(op, extra).then((r) => { if (e) e.push(r && (r.ok === false ? r.error : r.result && r.result.z)); return r; }); }; return 1; }"""


@pytest.mark.parametrize("slow", [False, pytest.param(True, marks=pytest.mark.realtime)])   # (slow: a slow frame made on purpose, a busy wait on the machine's own time)
def test_sprint_jumping_down_off_a_high_step_you_go_on_south_never_put_back(game, slow):
    """"sprinting [down the north mountain] my character ends up getting into the floor and glitching, facing the north
    direction": off a step 9 high a sprint jump came down 9 lower and the walk went on; the world, making the flight
    first, ended that walk where the landing hurt (sim/movement.py walk), a tile behind; the page was put back on it,
    turned north by the step back. Sprinting south off the edge with Space: never facing north, never a step back, and
    the world has you where the screen does."""
    game.clear_area(12)
    # (and flat for 20 tiles south of the step: the sprint runs 14 on, past the cleared 12, and there the world's own land
    #  rose a level: the auto-jump went up it and came down against the next rise, sent to its tile's middle, main 45892182471)
    game.stamp(-2, 0, ["." * 5] * 22, levels=["99999"] * 2 + ["00000"] * 20)
    x, y = game.pos()
    game.rpc("dev_teleport", x=x, y=y, z=9); game.arrive(); game.face(0, 1); game.rest()
    game.js(FACE)
    game.js(SLOW, slow)
    game.page.keyboard.down("Shift"); game.page.keyboard.down("s")
    game.wait(f"ents.get('agent' + myId).y >= {y + .8}", 4000)
    game.page.keyboard.press("Space")
    try:                                                  # (the jump begun, by what it told the world: `Leap.on()` asked after it was over, a
        game.wait("__told.some((t) => t[0] === 'leap')", 2000)   # jump of three slow frames, waited for a jump that never came. A red says what it read)
    except Exception as e:
        raise AssertionError(str({"from": (x, y), "told": game.js("__told"), "frames": game.js("__fc.slice(-14)"), "walking": game.js("JSON.stringify(walking)"), "world": game.server()})) from e
    game.wait("!Leap.on()", 4000)
    # (on three tiles from where it came down, then the keys up, and until the walk is over and the world's tick has you
    #  where you stopped: where it ends is the game's, at any frame's length. Time held, 700 ms then 500, ran on further the
    #  slower the frames; a frame moves you by its own time (render.js FRAME_S), the
    #  keys are up a frame or two after the third tile, and the arc lands where it does at any frame (leap.js: steps of
    #  1/60 s): the run ends some 10 + 3 + 2 tiles south of the edge, on the run-out laid for it)
    land = game.js("ents.get('agent' + myId).y")
    # (both waits: on where you are, a frame at a time, capped in frames (waits.until); they were capped at 4000 ms of the wall's clock, and a
    #  red says what it read: your place, the tile you go to, the walk, the leap, #470)
    READ = "(() => { const p = ents.get('agent' + myId); return JSON.stringify({at: [p.x, p.y], to: [p.tx, p.ty], e: p.e && [p.e.x, p.e.y], me: myAt, walking, leap: Leap.on(), frames: __fc.length}); })()"

    def until(expr, what):
        try:
            game.until(expr)
        except AssertionError as e:
            raise AssertionError(f"{what}: landed at y {land}, read {game.js(READ)}") from e
    until(f"ents.get('agent' + myId).y >= {land + 3}", "three tiles on south of the landing")
    game.page.keyboard.up("s"); game.page.keyboard.up("Shift")
    until("(() => { const p = ents.get('agent' + myId); return walking === null && !Leap.on() && p.x === p.tx && p.y === p.ty && !!p.e && p.e.x === p.tx && p.e.y === p.ty; })()", "at rest on your tile")
    r = game.js("(() => { __fcOn = false; return __fc; })()")
    game.js("__slow = false")
    print("frames", r, "told", game.js("__told"), "world", game.server())         # (shown when it fails)
    assert not [i for i, v in enumerate(r) if v[1] == -1], [v for v in r if v[1] == -1][:4]
    assert not [(a[0], b[0]) for a, b in zip(r, r[1:]) if b[0] < a[0] - .05], [(a[0], b[0]) for a, b in zip(r, r[1:]) if b[0] < a[0] - .05][:4]
    # (and the world has answered all it was told, the last `stop` too: it says the tile the screen stopped on, and the world,
    #  a tile further by then, goes back to it (sim/movement.py _tool_stop). Read before that answer the world is still the
    #  tile further: page (6, 20), world (6, 21), its action "stop", the stop in `told` without its answer: #443. What the
    #  world last said (meObs) was the tile it passed on its way, the same as the screen's: no wait at all)
    try:
        game.wait("__told.every((t) => t.length === 4)", 4000)
    except Exception as e:
        raise AssertionError(str({"unanswered": game.js("__told.filter((t) => t.length < 4)"), "page": game.pos(), "world": game.server()})) from e
    game.wait("myPos().x === meObs.self.x && myPos().y === meObs.self.y", 4000)
    agree(game)
    assert game.pos()[1] >= y + 5 and not game.errors, (game.pos(), y, game.errors)
