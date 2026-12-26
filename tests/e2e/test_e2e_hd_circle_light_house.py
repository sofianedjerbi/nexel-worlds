"""A house is lit as today, whatever the circle of sight does: its depth is read from the space you stand in (the land over you is more than three levels), never its kind alone, and at night
the circle shut is one picture (your lantern lights the grass before the door), the circle open lights the space it opens on, and the one goes into the other by the circle's own share (#729). The values are
read from main's picture (origin/main: the same house, the same hour, you on the same tile), where a house at night is night and your lamp."""
import pytest

from test_e2e_hd import PUT
from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
HOUSE = ["WWW+WWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"]
NIGHT = .9
SAY = "'under ' + HdLook.under + ' kind ' + HdLook.win.kind + ' ce ' + HdLook.win.ce + ' on ' + HdLook.win.on"
# a px of the lit picture is a whole step of a lamp's ring or the checker's edge (daylight.js lamp): a level or two either way, never the 30 of another light
SAME = 3


def house(g, x, y):
    """A house three by seven (a door in each short wall) with a roof one level over its floor, its door tiles north and south of you at (x, y-9) and (x, y-5)."""
    x0, y0 = x - 3, y - 9
    g.stamp(-3, -9, HOUSE)
    g.rpc("dev_give", items={"roof": 40})
    cells = [[x0 + i, y0 + j, 3, "roof"] for j in range(4, -1, -1) for i in range(7)]
    assert g.js(PUT, [cells, [[x0 + i, y0 + j, 0] for j in (1, 2, 3) for i in range(1, 6)]]) == []


def stand(g, x, y, dy, body):
    """The house built, you on its floor (dy -7) or on its front sill (dy -5), the hour night."""
    g.hour(NIGHT, still=True)
    house(g, x, y)
    g.rpc("dev_teleport", x=x, y=y + dy, z=0)
    g.arrive()
    g.rest()
    if not body:
        g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()")


def wait(g, expr):
    """Until the page's state is `expr`; the page's own words for a red (what the kind, the circle and the light were)."""
    try:
        g.until(expr)
    except AssertionError as err:
        raise AssertionError(f"{err}; the page: {g.js('(() => ' + SAY + ')()')}") from None


def same(got, want, what, words):
    off = [(i, g, w) for i, (g, w) in enumerate(zip(got, want)) if max(abs(a - b) for a, b in zip(g, w)) > SAME]
    assert not off, f"{what} is not as on main (point, here, main): {off}; here {got}, main {want} ({words})"


def test_in_a_house_at_night_the_floor_by_you_and_the_grass_behind_its_door_are_as_dim_as_on_main(browser, server):
    """Inside a house (a roof one level over you), the circle open round you: the floor a tile from you is night and your lamp, and the grass beyond the back door is night: the same colours as main's picture (the room is not a cave: its depth is one level, not more than three, so no cave light, no noon in it). Read once the circle and the light are at rest (the kind, the circle, the
    light eased to where they go), never after a time: the same at 16 ms and at 200 ms frames."""
    g, x, y = set_up(browser, server)
    stand(g, x, y, -7, False)
    wait(g, "HdLook.win.kind === 2 && HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.under === 0")
    floor, w = g.snap([[x - .5, y - 6.5, 0], [x + 1.5, y - 6.5, 0], [x - .5, y - 7.5, 0], [x + 1.5, y - 7.5, 0]], say=SAY)
    same(floor, [[168, 149, 161]] * 4, "the floor of the house", w)
    grass, w = g.snap([[x + .5, y - 9.5, 0], [x + .5, y - 10.5, 0], [x - .5, y - 10.5, 0]], say=SAY)
    same(grass, [[94, 63, 82], [107, 77, 77], [106, 76, 76]], "the grass behind the back door", w)


def test_in_the_doorway_with_the_circle_shut_your_lamp_lights_the_grass_before_the_door_as_on_main(browser, server):
    """On the sill of the front door the circle is shut (ce 0): one picture, today's, and your lamp lights the grass before the door as it does on main (it went out and the body turned dark blue). Read once the circle is shut and
    the light at rest, never after a time."""
    g, x, y = set_up(browser, server)
    stand(g, x, y, -5, True)
    wait(g, "HdLook.win.ce === 0 && HdLook.win.on === 0 && HdLook.under === 0")
    grass, w = g.snap([[x + .5, y - 3.5, 0], [x - .5, y - 3.5, 0], [x + .5, y - 2.5, 0], [x + .5, y - 1.5, 0]], say=SAY)
    same(grass, [[139, 153, 109], [135, 150, 107], [133, 148, 106], [123, 141, 103]], "the grass before the door", w)


# every frame: the circle's share, and the colours at three places of the world (the grass before the door, the floor of the room, the grass behind it)
REC = """(pts) => { window.__e = []; const f = () => { if (window.__stop) return; const k = cv.width / innerWidth;
  __e.push([HdLook.win.ce, ...pts.map(([x, y, z]) => { const q = HdLook.screenOf(x, y, z); return Array.from(HdLook.read(Math.round(q[0] * k), Math.round(q[1] * k), 1, 1).data).slice(0, 3); })]); requestAnimationFrame(f); };
  window.__stop = false; requestAnimationFrame(f); return 1; }"""


def test_as_the_circle_opens_in_the_house_no_colour_steps_more_than_the_circle_does(browser, server):
    """You stand in the house, the circle forced shut (one picture, today's: your lamp lights the roof over you) and then forced open (no walk, nothing else moves): at the roof over you and the floor of the room, a frame's change of colour is no more than the change of the circle's share in
    that frame (or the one before: the light is made from the last frame's circle) times the whole swing of that place, twice (the lamp's weight and the mix both go by that share). Read frame by frame whatever the frames' length: a share's step is as long as the frame; the colour's the same, so it holds at 16 ms and at 200 ms."""
    g, x, y = set_up(browser, server)
    stand(g, x, y, -7, True)
    g.js("(() => { HdLook.force = 0; return 1; })()")
    wait(g, "HdLook.win.ce === 0 && HdLook.win.on === 0 && HdLook.under === 0")
    pts = [[x + .5, y - 7.5, 4], [x + 1.5, y - 6.5, 4], [x - .5, y - 6.5, 0]]
    g.js(f"({REC})({pts})")
    g.js("(() => { HdLook.force = 1; return 1; })()")
    wait(g, "HdLook.win.ce > .999")
    g.frames(3)
    e = g.js("(() => { window.__stop = true; return __e; })()")
    ce = [r[0] for r in e]
    assert ce[0] == 0 and ce[-1] > .999 and len(e) > 3, f"the circle's share over the frames: {ce}"
    swings = []
    for p in range(len(pts)):
        cols = [r[p + 1] for r in e]
        swing = [max(abs(c[i] - cols[0][i]) for c in cols) for i in range(3)]
        swings.append(max(swing))
        jumps = []
        for f in range(1, len(e)):
            step = max(abs(ce[f] - ce[f - 1]), abs(ce[max(f - 1, 1)] - ce[max(f - 2, 0)]))
            for i in range(3):
                if abs(cols[f][i] - cols[f - 1][i]) > 2 * step * swing[i] + SAME:
                    jumps.append((f, i, cols[f - 1][i], cols[f][i], round(step, 3)))
        assert not jumps, f"place {pts[p]}: a colour steps more than the circle's share (frame, channel, from, to, the share's step): {jumps}; swing {swing}; the share {ce}; colours {cols}"
    assert max(swings) > 20, f"nothing changed in the picture as the circle opened: the swings {swings}, the share {ce}"
