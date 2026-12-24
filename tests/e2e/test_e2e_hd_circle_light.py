"""Under cover is ONE thing in the picture: the kind of the space you stand in (a block over any part of you, or most of the air you see), never the depth of land over your own tile (#729)."""
import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
# a cave under a hill, one tile of it open to the sky (the lit tile, at the player's own tile): its covered neighbours north, west and east of it are a south-facing mouth onto the shaft
SHAFT = dict(levels=["44444444444"] + ["40000000004"] * 5 + ["44444444444"],
             roofs=["00000000000"] + ["04444444440"] * 2 + ["04444044440"] + ["04444444440"] * 2 + ["00000000000"])
# you left out of the picture (the cave's floor behind you is read, not you); the circle round you clear and at rest; the light eased to where it is going
AT_REST = "HdLook.win.kind === 2 && HdLook.win.ce > .999 && HdLook.win.on > .999 && (HdLook.under === 0 || HdLook.under === 1)"


def floors(g, x, y):
    """The colours of the cave's floor on the tiles north of the lit tile and west of it, drawn with you stood at (x, y)."""
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.arrive()
    g.rest()
    g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()")
    g.until(AT_REST)
    cols, words = g.snap([[LIT[0] + .5, LIT[1] - .5, 0], [LIT[0] - .5, LIT[1] - .5, 0]], say="'under ' + HdLook.under + ' kind ' + HdLook.win.kind")
    return cols, words


LIT = [0, 0]


def test_the_cave_floor_is_lit_the_same_on_the_lit_tile_and_beside_it(browser, server):
    """On the lit tile of a cave and one tile beside it, the floor north of the lit tile is the same colour: standing in the shaft's light changes where you stand, not the light of the cave (the mouth's shadow
    and the cave's walls came back there, the depth of land over your tile read 0). It holds at any frame rhythm: both pictures are read once the circle and the light are at rest, never after a time."""
    g, x, y = set_up(browser, server)
    g.stamp(-5, -3, ["." * 11] * 7, **SHAFT)
    LIT[:] = [x, y]
    on, w_on = floors(g, x, y)
    beside, w_beside = floors(g, x - 1, y)
    assert on == beside, f"on the lit tile {on} ({w_on}); one tile beside {beside} ({w_beside})"
