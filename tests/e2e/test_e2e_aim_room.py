"""The aim from inside a room (#535, the owner, a screenshot: 'Q Take the roof block', the orange corners from the
floor up past your head): what the room's cut leaves undrawn (hd_room.js: the roof on the walls, all that is over the
ceiling) is not what the aim takes, and the corners go round the one block aimed at, not round the whole wall."""
import pytest
from test_e2e_hd import PUT
from test_e2e_hd_sun import hd

pytestmark = pytest.mark.e2e

# the aim as the page has it, as words: the tile, what it would do and at which height, its corners' box, and the px the wall's blocks take
STATE = """([x, y]) => { const a = aimedTile(), q = (z) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let n = 0; n < 8; n++) { const p = HdLook.screenOf(x + (n & 1), y + (n >> 1 & 1), z - 1 + (n >> 2)); x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
    return {x: x0, y: y0, w: x1 - x0, h: y1 - y0}; };
  return {at: a && a.p && [a.p.x, a.p.y], text: a && a.it && a.it.text, z: a && a.it && a.it.z, brk: !!(a && a.brk), box: HdLook.aim, cells: [1, 2, 3].map(q), px: View.u,
    drawn: [1, 2, 3].map((z) => (HdThings.at(x, y) || []).some((b) => !b.shade && b.z >= (z - 1) * RELIEF_STEP - 1 && b.z < z * RELIEF_STEP - 1)), pos: myPos(), room: HdLook.win.a}; }"""


def test_inside_a_room_the_aim_takes_the_wall_block_that_is_seen_and_its_corners_are_one_block(browser, server):
    g = hd(browser, server)
    x, y = g.pos()
    g.rpc("dev_give", items={"plank": 40, "roof": 30})
    room = [[x + i, y - j, 0] for j in (5, 6, 7) for i in (-1, 0, 1)]
    ring = [(i, j) for j in (4, 5, 6, 7, 8) for i in (-2, -1, 0, 1, 2) if abs(i) == 2 or j in (4, 8)]
    walls = [[x + i, y - j, z, "plank"] for z in (1, 2) for i, j in ring]
    roof = [[x + i, y - j, 3, "roof"] for i, j in ring] + [[t[0], t[1], 3, "roof"] for t in room]
    assert g.js(PUT, [walls + roof, room]) == []
    g.rpc("dev_teleport", x=x, y=y - 7, z=0); g.arrive(); g.rest(); g.still()      # the room's north row: the north wall before you
    wall = [x, y - 8]
    said = lambda: str(g.js(STATE, wall))
    g.page.keyboard.down("ArrowUp")
    try:
        g.until(f"(() => {{ const a = aimedTile(); return !!a && a.brk && a.p.x === {x} && a.p.y === {y - 8} && !!HdLook.aim && !HdLook.busy; }})()")
    except Exception as e:
        raise AssertionError(f"{e}; {said()}") from None
    finally:
        g.page.keyboard.up("ArrowUp")
    s = g.js(STATE, wall)
    assert s["drawn"] == [True, True, False], f"the scene: the wall's two blocks are drawn from inside, the roof on it is not: {s}"
    assert s["z"] == 2 and s["text"] == "Take up the planks", f"the aim takes a block that is not drawn (the roof on the wall, cut from inside): {s}"
    box, cell, px = s["box"], s["cells"][1], s["px"]
    assert all(abs(box[k] - cell[k]) <= 2 * px for k in "xywh"), f"the corners are not round the one block aimed at ({cell}): {s}"
    assert not g.errors
