"""The pointer reads what the picture shows: inside the circle of sight it hits the ground you see through the opened hill, outside it the hill block's top. One answer for the picture, the pointer and the marks (hd.js lit, openAt): the same
screen points are read with a hill south of you and with flat ground there; inside the circle the two pick the same tile (the hill is not there for the eye), outside they differ (the hill is). Read on the game's state (the circle open
and at rest, the land made), never after a time: it holds at 16 ms and at 200 ms frames."""
import pytest

from test_e2e_hd_circle_floor import OPEN, SAY
from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
# client px offsets from the circle's centre: the clear middle (24 art px = 96 css px at the 320 px wide picture), and well past its edge (48 art px = 192 css px)
INSIDE = [(0, 40), (60, -20), (-60, 30), (30, 10)]
OUTSIDE = [(-320, 120), (-420, 60), (330, 100), (430, 140)]
PICKS = """(offs) => { const k = innerWidth / 320, c = HdLook.win.c, cx = c.x * k, cy = c.y * k;
  return offs.map(([dx, dy]) => { const q = HdLook.pick(cx + dx, cy + dy); return q && [q.x, q.y, Math.round(q.fy * 10) / 10]; }); }"""


def _picks(browser, server, hill):
    """The points read on a page of their own (a circle opened in one land is not shut by the next stamp's: the picture is read where it began)."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-10, -10, ["." * 21] * 12, levels=["5" * 21] * 7 + [str(hill) * 21] * 5)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive()
    g.rest()
    g.until(OPEN if hill > 5 else "HdLook.win.on <= 0 && HdLook.win.ce <= 0")   # (flat ground hides nobody: the circle is shut)
    g.until("!HdLook.busy")
    g.rest()
    out = g.js(PICKS, INSIDE), g.js(PICKS, OUTSIDE), g.js(SAY), g.errors
    g.page.close()
    return out


def test_the_pointer_inside_the_circle_hits_the_ground_you_see_outside_it_the_hill(browser, server):
    flat_in, flat_out, _, e0 = _picks(browser, server, 5)
    hill_in, hill_out, say, e1 = _picks(browser, server, 8)
    assert hill_in == flat_in, f"inside the circle the pointer hits what the opened hill hides ({hill_in}), not the ground you see ({flat_in}): {say}"
    assert all(a != b for a, b in zip(hill_out, flat_out)), f"outside the circle the pointer hits the hill's top ({hill_out}), not the ground behind it ({flat_out}): {say}"
    assert not e0 and not e1


PICK_AT = """([x, y, z]) => { const s = HdLook.screenOf(x + .5, y + .5, z), q = s && HdLook.pick(s[0], s[1]); return q && [q.x, q.y]; }"""


def test_the_pointer_in_a_long_room_hits_the_floor_inside_the_circle_and_the_land_over_the_far_end(browser, server):
    """A room of 21 by 4 in a stone mass: the circle opens the rock round you, the far end of the room is under the land the picture shows (its tiles are of your space, outside the circle: the pointer hits the
    land's top there, not the floor the picture does not show)."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-14, -10, ["," * 29] * 12, levels=["4" * 29] * 12)
    g.stamp(-14, -5, ["," * 29] * 4, levels=["1" * 29] * 4, roofs=["3" * 29] * 4, heads=["2" * 29] * 4)
    g.rpc("dev_teleport", x=x, y=y - 3, z=1)
    g.arrive()
    g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    g.rest()
    say = g.js(SAY)
    near = g.js(PICK_AT, [x + 1, y - 3, 1])
    far = {(dx, dy): g.js(PICK_AT, [x + dx, y + dy, 4]) for dx in range(7, 13) for dy in (-5, -4, -3, -2)}
    assert near == [x + 1, y - 3], f"inside the circle the pointer misses the floor you see: {near} ({say})"
    wrong = {k: v for k, v in far.items() if v != [x + k[0], y + k[1]]}
    assert not wrong, f"outside the circle the pointer misses the land's top over the far end of the room, {{(dx, dy): picked}}: {wrong} ({say})"
    assert not g.errors
