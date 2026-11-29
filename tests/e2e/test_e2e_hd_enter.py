"""Into a house by its door and out again (#515, the owner: "when entering I see too many different blocks
disappearing, reappearing ... blocks spam in and out"): what is drawn of each tile of the house changes once on the
way in, when the room opens at the sill, and once on the way out. The room is the same from the doorway as from
inside it (hd_room.js), and the built blocks are made again when the room changes, not at each step (hd_things.js key)."""

from test_e2e_hd import PUT
from test_e2e_hd_sun import hd

# Every answer HdThings.at gives (to the land as it makes a chunk, hd.js models, and to this record, once a frame for
# each tile of the box): a tile's pieces, as words; kept when they differ from the tile's last. `roof`: the pieces from
# the roof's level up alone (a door's own tile: its leaf swings as you come, another change than the room's).
REC = """([x0, y0, x1, y1]) => { const at = window.__at || (window.__at = HdThings.at), log = window.__log = {}; window.__on = (window.__on || 0) + 1; const me = window.__on;
  HdThings.at = (x, y) => { const out = at(x, y); if (x >= x0 && x <= x1 && y >= y0 && y <= y1) { const b = (out || []).filter((q) => q.z < 1000).map((q) => [q.z, q.h || 0]), w = (l) => l.map((q) => q.join(":")).sort().join(" "),
    k = x + "," + y, s = [w(b), w(b.filter((q) => q[0] >= 32))], l = log[k] || (log[k] = [[], []]); for (const i of [0, 1]) if (l[i][l[i].length - 1] !== s[i]) l[i].push(s[i]); } return out; };
  const f = () => { if (window.__on !== me) return; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) HdThings.at(x, y); requestAnimationFrame(f); }; f(); return 1; }"""
STOP = "(() => { window.__on++; HdThings.at = window.__at; return window.__log; })()"


def walk(g, key, done):
    g.page.keyboard.down(key)
    g.wait(done, timeout=20000)
    g.page.keyboard.up(key)
    g.wait("!walking && !pred && !HdLook.busy", timeout=8000)   # (stood, and the land made for where you stand)
    g.frames(3)


def test_into_a_house_and_out_each_tile_of_it_changes_once_each_way(browser, server):
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = g.pos()
    g.stamp(-3, -8, ["WWWWWWW", "WnnnnnW", "WnnnnnW", "WnnnnnW", "WWW+WWW"])     # (the door: (x, y - 4))
    g.rpc("dev_give", items={"roof": 40})
    room = [[x + i, y - j, 0] for j in (5, 6, 7) for i in range(-2, 3)]
    assert g.js(PUT, [[[x + i, y - j, 3, "roof"] for j in (4, 5, 6, 7, 8) for i in range(-3, 4)], room]) == []
    g.rpc("dev_teleport", x=x, y=y, z=0); g.arrive(); g.rest(); g.still()
    g.wait("HdLook.win.a === 0 && !HdLook.busy", 8000)
    box = [x - 3, y - 8, x + 3, y - 4]
    g.js(REC, box)
    walk(g, "ArrowUp", f"myPos().y <= {y - 7}")
    inn = g.js(STOP)
    g.js(REC, box)
    walk(g, "ArrowDown", f"myPos().y >= {y}")
    out = g.js(STOP)
    said = "in: " + str(sorted(inn.items())) + " out: " + str(sorted(out.items()))
    door = f"{x},{y - 4}"
    for k in inn:
        i = 1 if k == door else 0                              # (the door's tile: its roof alone)
        assert len(inn[k][i]) <= 2 and len(out[k][i]) <= 2, f"{k} {said}"          # once in, once out
        assert out[k][i][-1] == inn[k][i][0] and out[k][i][0] == inn[k][i][-1], f"{k} {said}"   # out: as before you came; in between: the one other picture
    for t in room:                                             # the room opened: no roof over its tiles from inside
        k = f"{t[0]},{t[1]}"
        assert inn[k][1][0] and inn[k][1][-1] == "", f"{k} {said}"
    for k in inn:                                              # and over its rim: nothing from the roof's level up on the walls' own tiles, the north wall's and the corners' too (#515: "cut by geometry")
        assert inn[k][1][-1] == "", f"over {k} from inside: {inn[k][1][-1]!r} {said}"
    # the sill: stood in the doorway the room is open already, to the tile as it is from inside (no second change a step in)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0); g.arrive(); g.rest(); g.still()
    g.wait(f"HdLevel.place && HdLevel.place.ty === {y - 4} && !HdLook.busy", 8000)
    g.js(REC, box); g.frames(3)
    sill = g.js(STOP)
    for k in inn:
        if k != door:
            assert sill[k][0] == [inn[k][0][-1]], f"{k} sill: {sorted(sill.items())} {said}"
    assert not g.errors
