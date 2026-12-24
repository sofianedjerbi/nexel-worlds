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
    """The colours of the cave's floor on the tile north of where you stand and the one north-west of it, drawn with you stood at (x, y)."""
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.arrive()
    g.rest()
    g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()")
    g.until(AT_REST)
    cols, words = g.snap([[x + .5, y - .5, 0], [x - .5, y - .5, 0]], say="'under ' + HdLook.under + ' kind ' + HdLook.win.kind")
    return cols, words


@pytest.mark.parametrize("hour", [.375, .9], ids=["day", "night"])
def test_the_cave_floor_is_lit_the_same_on_the_lit_tile_and_beside_it(browser, server, hour):
    """On the lit tile of a cave and two tiles beside it, the floor north of you and north-west of you are the same colours, day and night (your lantern too): standing in the shaft's light changes where you stand, not the light of the cave (the mouth's shadow
    and the cave's walls came back there, the depth of land over your tile read 0). It holds at any frame rhythm: both pictures are read once the circle and the light are at rest, never after a time."""
    g, x, y = set_up(browser, server)
    g.hour(hour, still=True)
    g.stamp(-5, -3, ["." * 11] * 7, **SHAFT)
    on, w_on = floors(g, x, y)
    beside, w_beside = floors(g, x - 2, y)
    assert on == beside, f"on the lit tile {on} ({w_on}); two tiles beside {beside} ({w_beside})"


# the hill's top (flat grass: the same colour wherever it is read) and a column of its south face (a texture: the same colours, not the same texel from another camera), far from the circle of a body in its cave
def tops(x, y):
    return [[x + 3.5, y - 1.5, 4], [x + 2.5, y - 2.5, 4], [x + 4.5, y - 1.5, 4]]


def face(x, y):
    return [[x + dx, y + 4, .1 + .1 * i] for dx in (-4.9, -3.7, 3.7, 4.9) for i in range(14)]


OUT_OF_CAVE = "HdLook.win.kind !== 2 && HdLook.win.ce === 0 && HdLook.under === 0"
SAY = "'under ' + HdLook.under + ' kind ' + HdLook.win.kind + ' ce ' + HdLook.win.ce"


@pytest.mark.parametrize("beside", [-2, 0], ids=["covered", "lit-tile"])
@pytest.mark.parametrize("hour", [.375, .9], ids=["day", "night"])
def test_the_hill_outside_the_circle_is_lit_as_with_you_out_of_the_cave(browser, server, hour, beside):
    """The cave's light and your lantern are laid on what the circle of sight opens on, never on the outer faces of the blocks that close the cave: a px of the
    hill's top, far outside the circle, is the same colour with you in the cave as with you out of it, and its south face is no lighter (night: the hill is dark whatever lights the room under it). Both pictures are read once the kind, the circle and the light
    are at rest, never after a time: it holds at 16 ms and at 200 ms frames. (Stood on the cave's lit tile too: your lantern is the space's light there as anywhere in it.)"""
    g, x, y = set_up(browser, server)
    g.hour(hour, still=True)
    g.stamp(-5, -3, ["." * 11] * 7, **SHAFT)
    g.rpc("dev_teleport", x=x + beside, y=y, z=0)
    g.arrive()
    g.rest()
    g.js("(() => { HdLook.omit = (s) => !!s.top; return 1; })()")
    g.until(AT_REST)
    top_in, w_in = g.snap(tops(x, y), say=SAY)
    face_in, _ = g.snap(face(x, y), say=SAY)
    g.rpc("dev_teleport", x=x, y=y + 7, z=0)
    g.arrive()
    g.rest()
    g.until(OUT_OF_CAVE)
    top_out, w_out = g.snap(tops(x, y), say=SAY)
    face_out, _ = g.snap(face(x, y), say=SAY)
    g.rpc("dev_teleport", x=x + 1, y=y + 9, z=0)
    g.arrive()
    g.rest()
    g.until(OUT_OF_CAVE)
    face_out2, _ = g.snap(face(x, y), say=SAY)
    mean = lambda cs: [sum(c[i] for c in cs) / len(cs) for i in range(3)]
    assert top_in == top_out, f"the hill's top: in the cave {top_in} ({w_in}); out of it {top_out} ({w_out})"
    # (the face is a texture: from another camera a px falls on a neighbour texel, a level or two of its mean; the light of a room on it was 40 levels at night)
    more = [i for i, (a, b, c) in enumerate(zip(mean(face_in), mean(face_out), mean(face_out2))) if a > max(b, c) + 3]
    assert not more, f"the hill's south face is lighter with you in the cave: mean {mean(face_in)}; out of it {mean(face_out)} and from another tile {mean(face_out2)} ({w_in})"
