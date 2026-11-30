"""Every face kind is painted as its cell is (#4, the face rule at the top of vox_style_land.js, point 2: one material).
On an earth hill (3 high: earth over stone) and a stone hill (7 high: stone at every height), by day: a top is its
ground, a front and a step's riser are the cell's own rock (earth brown, stone grey, never the grass over it), and a
floor dug under the land is its own rock."""

import pytest
from test_e2e_hd_sun import hd
from test_e2e_hd_whole import PICTURE

# the colour of the picture at a place of the world (device px)
AT = """([x, y, z]) => { const p = HdLook.screenOf(x, y, z), k = cv.width / innerWidth;
  return Array.from(HdLook.read(Math.round(p[0] * k), Math.round(p[1] * k), 1, 1).data).slice(0, 3); }"""
# The colours at places of the world, all read in one task of the page (no frame between them), as AT reads one; and words
# for a red (#551: an earth hill's top and front read the sky's blue once, [103, 161, 237]): the px they are read at, the
# ground the page holds under each, the picture down its whole height at the first one's x (where the land is in it),
# and what the picture is made at -> [colours, words]
ALL = """(pts) => { const k = cv.width / innerWidth, col = (X, Y) => Array.from(HdLook.read(X, Y, 1, 1).data).slice(0, 3);
  const px = pts.map(([x, y, z]) => { const p = HdLook.screenOf(x, y, z); return [Math.round(p[0] * k), Math.round(p[1] * k)]; }), down = [];
  for (let Y = 0; Y < cv.height; Y += 24) down.push(Y + ": " + col(px[0][0], Y).join("."));
  return [px.map(([X, Y]) => col(X, Y)), `read at px ${JSON.stringify(px)} of ${cv.width} x ${cv.height}; the page's ground under them ${pts.map(([x, y]) => floorAt(Math.floor(x), Math.floor(y))).join()}; `
    + `the picture down x ${px[0][0]}, ${down.join(", ")}; ` + (""" + PICTURE + """)()]; }"""
green = lambda c: c[1] > c[0] + 12 and c[1] > c[2] + 20
brown = lambda c: c[0] > c[1] + 8 and c[0] > c[2] + 15
grey = lambda c: max(c) - min(c) < 26


def hill(g, lv):
    """A hill lv high north of you, its south edge stepping down a level a row to the meadow; you on the meadow."""
    rows = ["." * 17] * 17
    levels = [(str(lv) * 17 if j < 10 else "".join(str(max(0, lv - (j - 9))) for _ in range(17))) for j in range(17)]
    g.stamp(-8, -14, rows, levels=levels)
    g.rest()


@pytest.mark.parametrize("lv", [3, 7], ids=["earth", "stone"])
def test_faces_are_painted_as_their_cells(browser, server, lv):
    g = hd(browser, server)
    try:
        g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0); setOpt('shadows', 0)")
        g.hour(.3, still=True)
        x, y = g.pos()
        hill(g, lv)
        g.frames(6)
        (top, front, riser), said = g.js(ALL, [[x + .5, y - 5.5, lv],     # (the top of the hill's edge row)
                                               [x + .5, y - 4, lv - .5],      # (the edge's south face, half a level under its top)
                                               [x + .5, y - 3, lv - 1.5]])    # (the next step down's south face)
        room = [[x + i, y - 9 + j] for j in range(-1, 2) for i in range(-1, 2)]
        g.rpc("dev_col", tiles=room, col=[lv - 4, lv - 2, lv])
        g.rest()
        g.rpc("dev_teleport", x=x, y=y - 9, z=lv - 4)
        g.arrive()
        g.until("HdLook.win.a === 1 && !HdLook.busy")
        g.rest()
        floor = g.js(AT, [x + 1.5, y - 7.5, lv - 4])                # (a tile of the room's floor beside you, not under your body)
        seen = f"level {lv}, top {top}, front {front}, riser {riser}, floor {floor}; the three first {said}"      # (a string: pytest cuts a dict to "...")
        if lv < 5:
            assert green(top), seen                                  # an earth hill's top: its grass
            assert brown(front) and brown(riser), seen               # its edge and its step: earth, not the grass over them
        else:
            assert grey(top) and not green(top), seen                # a stone hill's top: stone
            assert grey(front) and grey(riser), seen                 # its edge and its step: stone
        assert not green(floor), seen                                # a floor dug under the land: its rock, never grass (lit by your lantern: its tone is the light's)
        assert not g.errors
    finally:
        g.page.close()
