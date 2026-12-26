"""Under the land, a raw x-ray of your cave, never a cut (#716, the owner: "i shouldnt see a cross section cut but just
raw xray of cave. no cut section"): the land over your space is drawn whole, its own top where it is, and your space
(its floor, its walls, what stands in it, you) is seen through it in the x-ray window (vox_style_win.js); what stands
on the land over your space is not drawn, what stands on the land round it stays drawn on it, every frame; out from
under it, all of it is drawn again.

#729, the circle of sight: "your space is seen through the land" holds where the circle round you is clear; where it is gone
the land over your space and what stands on it are drawn, as with the x-ray shut. (Before, the whole room was seen through
the land, whatever its length.)"""

import json

from test_e2e_hd_sun import hd
from test_e2e_hd_window import PX, inside, room

WIN = "([x, y]) => HdLook.win.tiles.some((t) => t[0] === x && t[1] === y)"
green = lambda c: c[1] > c[0] + 10 and c[1] > c[2] + 10


def test_in_a_room_the_land_over_you_is_seen_through_whole_not_what_grows_on_it_and_out_of_it_all_is(browser, server):
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = room(g, flowers=True)
    over = [[x - 1, y - 1], [x - 2, y], [x + 2, y], [x + 1, y + 1]]             # (the room's flowers: on the meadow, level 4, over the room)
    mine = lambda: [s for s in g.js("HdLook.stands()") if s[:2] in over]
    assert len(mine()) == 4                                                       # on the meadow: all there
    inside(g, x, y)
    for t in over:                                                                # over the room (floor 1): the meadow at 4, the room seen through it
        assert g.js(f"topAt({t[0]}, {t[1]})") == 4 and g.js(WIN, t), (t, g.js("HdLook.win.tiles"))
    for t in ([x, y - 2], [x - 4, y], [x + 1, y - 2]):                            # the meadow round the room: its own grass at its own top (4), no cut face
        c = g.js(PX, [t[0] + .5, t[1] + .5, 4])
        assert not g.js(WIN, t) and green(c), (t, c)
    assert not mine()                                                             # what grows on the land not drawn: not drawn
    assert g.js("HdLook.level")[1] == 1 and g.js("HdLook.cam.pitch") == 36   # (the eye knows you are under the land, and never tilts for it: #729, the pitch stays 36)
    # #729, the circle of sight: what stands on the land over you is hidden where the circle is, drawn where it is gone. From the
    # room's west end the flowers 1 and 2 tiles off are inside the circle, those 4 and 5 tiles off (over the room too) are not;
    # from its east end the other way round.
    for sx, hidden, drawn in ((-3, [(-2, 0), (-1, -1)], [(2, 0), (1, 1)]), (3, [(2, 0), (1, 1)], [(-2, 0), (-1, -1)])):
        inside(g, x + sx, y)
        now = [s[:2] for s in mine()]
        state = f"from {sx}: drawn {now}, circle {[[t, g.js(f'HdLook.lens({t[0]}, {t[1]}, 4)')] for t in over]}"
        assert not any([x + i, y + j] in now for i, j in hidden) and all([x + i, y + j] in now for i, j in drawn), state
    inside(g, x, y)
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                      # out, onto the meadow
    g.arrive()
    g.wait("HdLook.win.a === 0 && !HdLook.busy", timeout=8000)
    g.rest()
    assert len(mine()) == 4                                                       # all of it drawn again
    assert not g.errors


def test_under_the_land_no_grass_is_drawn_on_its_floors(browser, server):
    """Under the land nothing grows on the floors you see: earth or stone, never grass. #729, the circle of sight: the floor is
    seen where the circle is clear (lens < .02); where it is gone (lens 1) the land over it is drawn whole, its meadow, grass
    and all; in between nothing is claimed. Before, the room's whole floor was seen through the land and none of it was grass:
    that claim is the clear px's now; the meadow over the far tiles is what the owner's rule says is drawn there."""
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = room(g)
    inside(g, x, y)
    clear, gone = [], []
    for i in (-3, -1, 1, 3):
        for j in (-1, 0):
            p = [x + i + .5, y + j + .5, 1]
            lens = g.js(f"HdLook.lens({p[0] - .5}, {p[1] - .5}, 1)")                       # (at the px's own point)
            c = g.js(PX, p)
            (clear if lens < .02 else gone if lens == 1 else []).append(((i, j), round(lens, 2), c))
    state = f"clear {clear}, gone {gone}"
    assert clear and gone, state                                                    # (a circle with both parts: the claims hold on something)
    assert not [t for t in clear if green(t[2])], state                             # earth or stone: nothing grows under the land
    assert all(green(t[2]) for t in gone), state                                    # the meadow over the far floor, drawn whole
    assert not g.errors


def test_an_ore_beside_your_room_is_not_seen_in_it_from_under_the_land(browser, server):
    """The owner: "x-ray should not allow to see ores in wall". An ore stamped on the meadow at the room's corner: its tile is
    solid up to the meadow (a tile's block stands on its lowest ground: an ore cannot lie over a hollow, so the stamp fills that
    tile), so it is land beside your room. From in the room that tile is not in the window and the ore is never drawn as
    something in your room: its only place is on the meadow, at 4; out on the meadow it is there."""
    g = hd(browser, server)
    x, y = room(g)
    g.stamp(1, -1, ["*"], levels=["4"])                                            # an ore on the meadow at the room's corner: its tile solid to 4
    g.rest()
    ore = lambda: [s for s in g.js("HdLook.stands()") if s[:2] == [x + 1, y - 1]]
    assert ore() and all(s[2] == 4 for s in ore()), ore()
    inside(g, x, y)
    state = lambda: f"place {g.js('myPos()')} level {g.js('HdLook.level')} ore {ore()} top {g.js(f'topAt({x + 1}, {y - 1})')} win {g.js('HdLook.win.tiles')}"
    assert g.js(f"topAt({x + 1}, {y - 1})") == 4 and not g.js(WIN, [x + 1, y - 1]), state()   # land beside the room, solid to the meadow
    assert all(s[2] == 4 for s in ore()), state()                                  # not in the room: on the meadow, or not drawn
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                       # out, onto the meadow
    g.arrive()
    g.wait("HdLook.win.a === 0 && !HdLook.busy", timeout=8000)
    g.rest()
    assert [s[2] for s in ore()] == [4], state()                                   # there, on the meadow
    assert not g.errors


# each frame, after it is drawn: what stands on the meadow round the room ([what, x, y]) and two hens (by id: one over the
# room, one beside it) -> [[what, its tile in the window, drawn]...]
ROUND = """([things, hens]) => { const drawn = new Set(HdLook.stands().map(([x, y]) => x + ',' + y)), inW = (x, y) => { const b = HdLook.winAt(x, y); return !!b && b[1] < 4; };   // (#729: the window's box over the tile ends UNDER the meadow (4): the room's, seen through the land. On the meadow your own space is the open air over it, [4, 44] there: what stands on the meadow is in it with you)
  const out = things.map(([c, x, y]) => [c, inW(x, y), drawn.has(x + ',' + y)]);
  for (const [c, id] of hens) { const q = ents.get('chicken' + id); out.push(q ? [c, inW(Math.round(q.x), Math.round(q.y)), HdLook.drawnAt(q) !== null] : [c, null, null]); }
  return out; }"""


def test_what_stands_on_the_land_round_your_room_stays_on_it_and_a_hen_over_it_is_not_seen_from_under_it(browser, server):
    """#409, the owner: in a hole, "trees, rocks and hens on the cut-away land stay drawn floating over the x-ray"; #716:
    no land is cut away now. A tree and a stone on the meadow (level 4) just north of a room, round its window, not over
    it: you go down into it and out again, and on every frame they are drawn, on their land drawn whole under them (the
    cut took that land, two levels down, and them with it). A hen on the meadow over the room is not drawn on any frame
    you are in the room with the window open on it (who is up on the land over you is not seen, hd_stands.js); a hen
    on the meadow beside the room, off the window, is drawn on every frame. Each frame reads what its own picture drew:
    the same at 16 ms a frame as at 300."""
    g = hd(browser, server)
    x, y = room(g)
    g.stamp(-2, -2, ["T...M"], levels=["4" * 5])                                  # (a tree and a stone on the meadow just north of the room)
    over = g.rpc("dev_creatures", kind="chicken", dx=1, dy=-1, still=100000)["spawned"]    # (on the meadow over the room)
    beside = g.rpc("dev_creatures", kind="chicken", dx=-7, dy=0, still=100000)["spawned"]  # (on the meadow west of it, off its window)
    g.rest()
    for id_, hx, hy in ((over, x + 1, y - 1), (beside, x - 7, y)):
        g.until(f"ents.has('chicken{id_}') && Math.round(ents.get('chicken{id_}').x) === {hx} && Math.round(ents.get('chicken{id_}').y) === {hy}", 300)
    things, hens = [["T", x - 2, y - 2], ["M", x + 2, y - 2]], [["over", over], ["beside", beside]]
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                      # (beside it on the meadow: all of it drawn)
    g.arrive()
    g.until("HdLook.win.a === 0 && !HdLook.busy", 600)
    g.rest()
    first = g.js(ROUND, [things, hens])
    assert all(r[2] for r in first), "on the meadow, not all of it drawn: " + json.dumps(first)
    g.js("([a]) => { window._oc = []; const f0 = window._f0 = frame; frame = function (now) { f0(now); if (HdLook.live) window._oc.push([HdLook.level[1], HdLook.win.a, (" + ROUND + ")(a)]); }; return 1; }", [[things, hens]])
    inside(g, x, y)                                                               # (down into the room: the window open on it)
    n_in = g.js("window._oc.length")                                              # (the frames of the way in: the claim on the hen over the room is read on them)
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                      # (out onto the meadow again)
    g.arrive()
    g.until("HdLook.win.a === 0 && !HdLook.busy", 600)
    g.rest()
    rec = g.js("(() => { frame = window._f0; return window._oc; })()")
    g.rpc("dev_creatures", clear=40)                                            # (its hens stood still: no later test's page is told of them)
    under = [f for f in rec if f[0] == 1 and f[1] == 1]
    assert under, f"the window never open on the room: {len(rec)} frames, last {json.dumps(rec[-1:])}"
    held = [f for f in rec[:n_in] if f[1] > 0 and any(r[0] == "over" and r[1] for r in f[2])]
    assert len(held) >= 5, f"on the way in only {len(held)} of {n_in} frames with the room's window over the hen (a window that never opens would pass): {json.dumps(rec[:n_in][-3:])}"
    bad = [f for f in rec if any((r[0] != "over" and (r[1] or not r[2])) or (r[0] == "over" and f[1] > 0 and r[1] and r[2]) for r in f[2])]   # (every frame, in and out: what is round the room is drawn and not in the room's window; the hen over the room is not drawn on any frame the room's window is over it: the mask is whole from its first)
    assert not bad, f"{len(bad)} of {len(rec)} frames with what is round the room in the window or not drawn, or the hen over it drawn from under it ([your level, window, [[what, in it, drawn]...]]): " + json.dumps(bad[:8])
    assert not g.errors


def test_a_tree_and_a_hen_on_the_land_over_your_room_are_not_in_its_window(browser, server):
    """The one x-ray (the owner, #716 and #729): what stands on the blocks the window sees through is hidden WHOLLY, never
    one px in two of it nor of the ground under it. A tree and a hen on the meadow over the room: drawn from the meadow;
    on every frame the window is open, going in and coming out, from its first frame to its last, neither is drawn
    (each frame reads what its own picture drew: the same at 16 ms a frame as at 300); with it shut again, both are."""
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = room(g)
    g.stamp(2, -1, ["T"], levels=["1"], roofs=["3"], heads=["2"])                  # (a tree on the meadow over the room's east end)
    hen = g.rpc("dev_creatures", kind="chicken", dx=-1, dy=-1, still=100000)["spawned"]   # (a hen on the meadow over the room)
    g.until(f"ents.has('chicken{hen}') && Math.round(ents.get('chicken{hen}').x) === {x - 1} && Math.round(ents.get('chicken{hen}').y) === {y - 1}", 300)
    a = [[["T", x + 2, y - 1]], [["hen", hen]]]
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                      # (on the meadow: both drawn)
    g.arrive()
    g.until("HdLook.win.a === 0 && !HdLook.busy", 600)
    g.rest()
    first = g.js(ROUND, a)
    assert all(r[2] for r in first), "on the meadow, not all of it drawn: " + json.dumps(first)
    g.js("([a]) => { window._oc = []; const f0 = window._f0 = frame; frame = function (now) { f0(now); if (HdLook.live) window._oc.push([HdLook.level[1], HdLook.win.a, (" + ROUND + ")(a)]); }; return 1; }", [a])
    inside(g, x, y)                                                               # (down into the room: the window opens on the meadow)
    n_in = g.js("window._oc.length")                                              # (the frames of the way in)
    now = g.js(ROUND, a)
    g.rpc("dev_teleport", x=x, y=y + 4, z=4)                                      # (out again: the window shuts, both drawn)
    g.arrive()
    g.until("HdLook.win.a === 0 && !HdLook.busy", 600)
    g.rest()
    rec = g.js("(() => { frame = window._f0; return window._oc; })()")
    after = g.js(ROUND, a)
    g.rpc("dev_creatures", clear=40)
    assert all(r[1] for r in now), "in the room, the window not open on the meadow they stand on: " + json.dumps(now)
    bad = [f for f in rec if f[1] > 0 and any(r[1] and r[2] for r in f[2])]       # (every frame the room's window is over them, from its first to its last: the mask is whole from its first, and so is what it hides. Going out, the window turns to the meadow's own air at once and they are in your space with you: #729)
    held = [f for f in rec[:n_in] if f[1] > 0 and any(r[1] for r in f[2])]
    assert len(held) >= 5, f"on the way in only {len(held)} of {n_in} frames with the room's window over the hen: {json.dumps(rec[:n_in][-3:])}"
    assert any(f[1] > 0 for f in rec) and not bad, f"{len(bad)} of {len(rec)} frames with the window open and the tree or the hen over it drawn ([your level, window, [[what, in it, drawn]...]]): " + json.dumps(bad[:4])
    assert all(r[2] for r in after), "out again, not all of it drawn: " + json.dumps(after)
    assert not g.errors
