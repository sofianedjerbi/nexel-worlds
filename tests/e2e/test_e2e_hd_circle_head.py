"""The circle of sight opens when blocks cover your HEAD, never your legs or your waist (the owner, on the terrace: "weird isn't it"). A step one block high hides the legs of a body: they are drawn in front
of you, no circle, and the same place is one picture whatever you did before: reached from the open (behind a two-block hill, the circle open) or from nowhere, the circle ends shut. A hill two blocks high hides the
head: the circle opens. Pacing along the step never opens it. One measure, the share of the head's own px (hd_level_px.js head) the land hides, to open and to shut (hd.js HEAD). Read on the game's state (the circle's
ease, the body's tile), never on a time: a frame's length changes how many frames a wait takes, not what it waits for."""
import pytest

from test_e2e_hd_cover_px import set_up
from tints import hd_tinted

pytestmark = pytest.mark.e2e
# north to south, the strip you walk (level 3: grass, earth under it), then the west half a step of one block (4) and the east half a hill of two (5)
STEP, HILL, WALK = -4, 4, -4
SAY = "'share ' + HdLook.rawShare + ' hid ' + HdLook.rawHid + ' kind ' + HdLook.win.kind + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on + ' busy ' + HdLook.busy + ' at ' + ents.get('agent' + myId).x + ',' + ents.get('agent' + myId).y"
REC = """(() => { window.__rec = []; window.__stop = false; const f = () => { __rec.push([HdLook.win.ce, HdLook.win.on, HdLook.rawHid ? 1 : 0, HdLook.rawShare]); if (!window.__stop) requestAnimationFrame(f); }; requestAnimationFrame(f); return 1; })()"""
# the shares of the drawn sprite seen (its top: the rows 12 art px and more over your feet line, the crown of the head; legs: the rows from four px over your feet down)
TOP_ROWS = "[0, a.fy - 12]"
LEGS_ROWS = "[a.fy - 4, a.sprite.height]"


def land(browser, server):
    """The strip at level 3 with its step (west) and its hill (east) south of it; returns the game and the tiles you stand behind the step and behind the hill."""
    g, x, y = set_up(browser, server, hd_tinted)   # (the legs are a share of px near the screen's colour: a far tint, asserted, not a tan like the step's earth)
    g.hour(.375, still=True)
    g.stamp(-8, -10, ["." * 17] * 12, levels=["3" * 17] * 7 + ["4" * 8 + "3" + "5" * 8] * 5)
    return g, (x + STEP, y - 4), (x + HILL, y - 4)


def go(g, at):
    g.rpc("dev_teleport", x=at[0], y=at[1], z=0)
    g.arrive()
    g.rest()


def say(g):
    return g.js(f"(() => {SAY})()")


def wait(g, expr):
    """Until the page's state is `expr`; a red says the page's circle, share and place."""
    try:
        g.until(expr)
    except AssertionError as err:
        raise AssertionError(f"{err}; the page: {say(g)}") from None


def seen(g, rows):
    return g.js(f"(() => {{ const a = HdLook.art(); return HdLook.catSeen(null, false, {rows}); }})()")


SHUT = "HdLook.win.ce === 0 && HdLook.win.on === 0 && !HdLook.rawHid && !HdLook.busy"   # (and the land made: the legs are read on the picture of the place, not on the one being replaced by it)
OPEN = "HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.rawHid"


@pytest.mark.parametrize("from_open", [False, True], ids=["from_nowhere", "from_behind_the_hill"])
def test_behind_a_one_block_step_the_circle_ends_shut_and_the_legs_are_the_steps(browser, server, from_open):
    g, step, hill = land(browser, server)
    if from_open:
        go(g, hill)
        wait(g, OPEN)
    go(g, step)
    wait(g, SHUT)
    top, legs = seen(g, TOP_ROWS), seen(g, LEGS_ROWS)
    if not (top > .9 and legs < .1):   # (a red prints the next frames' reads too: whether the legs show for a frame or stay)
        more = []
        for _ in range(8):
            g.rest(frames=1)
            more.append((round(seen(g, TOP_ROWS), 2), round(seen(g, LEGS_ROWS), 2), g.js("HdLook.rawShare"), g.js("HdLook.win.ce")))
        raise AssertionError(f"the crown's px shown {top} (over .9), the legs' px shown {legs} (under .1: the step's); {say(g)}; your tint {g.js(f'agentTint({g.name!r})')}; the px of you found (X, Y, yours, the screen's), the first 8: {g.js('HdLook.catHits()').split(' | ')[:8]}; the next frames (crown, legs, share, ce): {more}")
    assert not g.errors


def test_behind_a_two_block_hill_the_circle_opens(browser, server):
    g, step, hill = land(browser, server)
    go(g, hill)
    wait(g, OPEN)
    assert g.js("HdLook.rawShare") > .99, say(g)
    assert not g.errors


def test_pacing_along_the_step_never_opens_the_circle(browser, server):
    g, step, hill = land(browser, server)
    go(g, step)
    wait(g, SHUT)
    g.js(REC)
    tiles = []
    for dx in (0, -3, 0, -3, 0, 3):
        go(g, (step[0] + dx, step[1]))
        wait(g, SHUT)
        tiles.append(round(g.js("ents.get('agent' + myId).x")))
    rec = g.js("(() => { window.__stop = true; return __rec; })()")
    assert len(set(tiles)) >= 3 and len(rec) > 6, f"the walk's tiles {tiles}, frames {len(rec)}"
    worst = max(rec, key=lambda r: (r[0], r[1], r[2], r[3]))
    assert worst[0] == 0 and worst[1] == 0 and not worst[2], f"the circle moved on the step (ce, on, hid, head share): {worst}; the page: {say(g)}"
    assert worst[3] < .95, f"the head's share reached the opening (.95, hd.js HEAD): {worst}"
    assert not g.errors


FACES = [(0, 1), (0, -1), (1, 0), (-1, 0)]


@pytest.mark.parametrize("race", ["cat", "bunny", "bear", "frog", "duck"])
def test_the_head_share_is_under_the_opening_behind_a_one_block_step_and_full_behind_two_for_every_race_and_pose(browser, server, race):
    """The owner (12-25): where your head can be seen, no circle. For every race, standing in each of the four facings and walking along the step (the body's own step frames), behind a one-block step the head's share
    stays under .95 (hd.js HEAD) and the circle stays shut; behind a two-block hill it is 1 (over .95) and the circle opens. The numbers are in the message."""
    g, step, hill = land(browser, server)
    g.rpc("dev_race", race=race)
    shares = {}
    go(g, step)
    wait(g, SHUT)
    for f in FACES:
        g.face(*f)
        g.frames(2)
        shares[f"step {f}"] = g.js("HdLook.rawShare")
    g.js(REC)
    for dx in (0, -3, 0, -3, 0, 3):
        go(g, (step[0] + dx, step[1]))
        wait(g, SHUT)
    rec = g.js("(() => { window.__stop = true; return __rec; })()")
    shares["step walking, the most of its frames"] = max(r[3] for r in rec)
    shut = {k: v for k, v in shares.items() if v < .95}
    assert len(shut) == len(shares) and len(rec) > 6, f"{race}: the head's share behind a one-block step must stay under .95: {shares} ({len(rec)} frames); {say(g)}"
    go(g, hill)
    wait(g, OPEN)
    opened = {}
    for f in FACES:
        g.face(*f)
        g.frames(2)
        opened[f"hill {f}"] = g.js("HdLook.rawShare")
    assert all(v >= .95 for v in opened.values()), f"{race}: the head's share behind a two-block hill must be .95 or more: {opened}; {say(g)}"
    assert not g.errors
