"""Behind a tree, a rock or a creature you are simply covered: no outline, no checker (#729)."""
import json

import pytest

from test_e2e_hd import PUT
from conftest import open_game
from test_e2e_hd_behind import calm, tidy
from test_e2e_hd_sun import hd

# what a mode leaves out of the picture (HdLook.omit): "all" nothing, "nocat" you, "bare" you and what stands or is not you (a thing's sprite has a tx: its tile; another's, d)
OMIT = {"all": "null", "nocat": "(s) => !!s.top", "bare": "(s) => !!s.top || !!s.d || s.tx !== undefined", "alone": "(s) => !!s.d || s.tx !== undefined"}
# the screen as the game shows it (px of the game's canvas over the world's), kept by mode; compared in the page, never sent out
SHOT = "(m) => { const d = HdView.read(0, 0, document.getElementById('c').width, document.getElementById('c').height).data, o = new Int32Array(d.length / 4); for (let i = 0; i < o.length; i++) o[i] = d[i * 4] << 16 | d[i * 4 + 1] << 8 | d[i * 4 + 2]; (window.__s = window.__s || {})[m] = o; return o.length; }"
# the px the thing draws over the land (you not there), and of them those where you change the picture by more than the hour's light does (90 in all three channels)
_COUNT = ("(() => { const far = (p, q) => Math.abs((p >> 16) - (q >> 16)) + Math.abs((p >> 8 & 255) - (q >> 8 & 255)) + Math.abs((p & 255) - (q & 255)) > 90, a = __s.all, n = __s.nocat, b = __s.bare, m = __s.alone, W = document.getElementById('c').width; "
          "let covers = 0, shown = 0, over = 0, at = [], box = [1e9, 1e9, -1, -1]; for (let i = 0; i < a.length; i++) if (WHERE) { covers++; if (m[i] !== b[i]) over++; if (far(a[i], n[i])) { shown++; const X = i % W, Y = i / W | 0; if (at.length < 6) at.push(X + ',' + Y); "
          "box[0] = Math.min(box[0], X); box[1] = Math.min(box[1], Y); box[2] = Math.max(box[2], X); box[3] = Math.max(box[3], Y); } } return [covers, shown, at.join(' ') + ' in box ' + box.join(','), over]; })()")
COUNT = _COUNT.replace("WHERE", "n[i] !== b[i]")


def shot(g, mode):
    g.js(f"(() => {{ HdLook.omit = {OMIT[mode]}; return 1; }})()")  # (a function is called by evaluate: wrapped)
    g.frames(3)
    g.until("!HdLook.busy")
    g.js(SHOT, mode)


# you: the px where you change the picture by more than the hour's light does (what you show of yourself, through whatever is south of you)
YOU = _COUNT.replace("WHERE", "true")
# your px lost (round you: 60 px across, 120 over your feet): where you show alone (you, the things left out, against the bare land), the thing draws nothing (nocat = bare there), and with it all drawn you do not show.
# -> [px lost, 0, the first of them in a box, 0]
LOST = ("(() => { const far = (p, q) => Math.abs((p >> 16) - (q >> 16)) + Math.abs((p >> 8 & 255) - (q >> 8 & 255)) + Math.abs((p & 255) - (q & 255)) > 90, a = __s.all, n = __s.nocat, b = __s.bare, m = __s.alone, W = document.getElementById('c').width, P = myPos(), A = HdLook.screenOf(P.x + .5, P.y + .92, topAt(P.x, P.y)), K = devicePixelRatio, FX = Math.round(A[0] * K), FY = Math.round(A[1] * K); "
        "let lost = 0, you = 0, at = [], box = [1e9, 1e9, -1, -1]; for (let i = 0; i < a.length; i++) if (Math.abs((i % W) - FX) < 60 * K && (i / W | 0) > FY - 120 * K && (i / W | 0) < FY + 20 * K && far(m[i], b[i]) && n[i] === b[i]) { you++; if (!far(a[i], n[i])) { lost++; const X = i % W, Y = i / W | 0; if (at.length < 6) at.push(X + ',' + Y); "
        "box[0] = Math.min(box[0], X); box[1] = Math.min(box[1], Y); box[2] = Math.max(box[2], X); box[3] = Math.max(box[3], Y); } } return [lost, you, at.join(' ') + ' in box ' + box.join(','), 0]; })()")


# your px as you show alone (you, against the bare land), round you as LOST counts: how many there are, and how many of them show in the picture with all drawn
# (a differs from the picture without you) -> [your px, of them shown, the first not shown, 0]
WHOLE = LOST.replace("far(m[i], b[i]) && n[i] === b[i]", "far(m[i], b[i])").replace("if (!far(a[i], n[i]))", "if (far(a[i], n[i]))")


# another player at rest on a tile, as the game knows it: the glide is done (drawn place = the server's tile), nothing walking, no hop or fall left, landed (feet on the ground), the standing pose.
# (Its idle clock is HdLook.freeze's: look() holds it before the player is put there.)
AT_REST = """(([name, x, y]) => { const q = [...ents.values()].find((p) => p.e && p.e.name === name); if (!q) return false; const b = BodyPlace.of(q);
  return q.x === q.tx && q.y === q.ty && q.tx === x && q.ty === y && !q.walking && b.mode === 'walk' && !b.air && !b.pose && !b.fall && b.up === 0 && b.z === b.ground; })"""
DRAWN = "HdLook.listed()"


def look(g, place, count=COUNT, dust=False):
    """The three pictures (all, you left out, you and what stands left out) with the stands' own moves held (HdLook.freeze: the clock a thing's sway
    and a creature's idle read), and (px it covers, of them px where you show through)."""
    g.js("(() => { HdLook.freeze = performance.now(); return 1; })()")
    place()
    g.rest()
    if not dust:
        g.until("HdFx.last.parts === 0 && HdFx.last.puffs === 0")      # (the chips and puffs of dust a step or a placing throws: they drift with the clock, so a pixel of one lands in one picture and not the next; waited out, not held)
    drawn = []
    for mode in OMIT:
        shot(g, mode)
        drawn.append(f"{mode}: {g.js(DRAWN)}")      # (what stood there in each picture: a red names the sprites, their place and picture; the four must say the same of what is not you)
    got = g.js(count)
    got.append(" // ".join(drawn))
    g.js("(() => { HdLook.omit = null; HdLook.freeze = undefined; return 1; })()")
    return got


def set_up(browser, server):
    g = hd(browser, server)
    calm(g)
    g.js("setOpt('shadows', 0)")      # (a shadow is not a thing's cover: it lies on the land, yours too)
    x, y = g.pos()
    g.stamp(-4, -4, ["." * 9] * 9)
    return g, x, y


@pytest.mark.parametrize("name, glyph", [("tree", "T"), ("bush", "b"), ("rock", "M"), ("cow", None), ("chicken", None)])
def test_you_behind_a_thing_that_stands_are_covered_as_if_not_drawn(browser, server, name, glyph):
    """Where a thing south of you covers you (the px it draws over the land, seen with you left out), the screen shows
    the thing: the same px as with you not drawn, and the thing covers a real number of YOUR px (the 'alone' picture: you, the thing left out, against the bare land). (It showed you through it one px in two: HdLevel.covered, hid 1, and
    the sprite's own hole round you: a fifth of the px.) The thing's own moves are held (HdLook.freeze), so the two
    pictures differ only by you. A state read, not a time: the same picture at 16 ms as at 200 ms frames."""
    g, x, y = set_up(browser, server)
    covers, shown, at, over, drawn = look(g, (lambda: g.stamp(0, 1, [glyph])) if glyph else (lambda: g.spawn(name, 0, 1, still=100000)))
    tidy(g, x, y)
    assert covers > 1000 and over > 20 and shown == 0, f"{name}: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn})"


def test_you_behind_another_player_are_covered_as_if_not_drawn(browser, server):
    g, x, y = set_up(browser, server)
    other = open_game(browser, server)
    try:
        def place():
            other.rpc("dev_teleport", x=x, y=y + 1)
            g.until(f"({AT_REST})({json.dumps([other.name, x, y + 1])})")      # (the exact state, not a count of frames: whatever the frames' length)
        covers, shown, at, over, drawn = look(g, place)
    finally:
        other.page.close()
    tidy(g, x, y)
    assert covers > 1000 and over > 20 and shown == 0, f"another player: {covers} px covered by them, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn})"


def test_you_behind_a_hill_are_seen_through_it_whole_by_the_x_ray(browser, server):
    """A hill south of you is blocks like a wall (the owner, #729): the same x-ray, you whole in the window, never an outline or one px in two."""
    g, x, y = set_up(browser, server)
    g.stamp(-1, 1, ["..."], levels=["222"])
    g.rest()
    g.until("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy")
    n_you, shown, at, _o, drawn = look(g, lambda: None, WHOLE)
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n, pitch: HdLook.cam.pitch})")
    tidy(g, x, y)
    assert n_you > 400 and shown >= n_you * .95, f"hill: {shown} of {n_you} px of you show (first not shown {at}; window {state}; drawn: {drawn})"


# what stood in the last picture (HdLook.listed) on the tiles [x, y] of the hill's top: [] when nothing of it was drawn
ON_TOP = """(([a, b]) => HdLook.listed().split(' | ').filter((e) => e).filter((e) => { const [x, y] = e.split(',').map(Number); return a.some((t) => Math.floor(x) === t[0] && Math.floor(y) === t[1]); }))"""


def test_a_tree_and_a_cow_on_a_hill_you_are_behind_are_not_drawn_on_any_frame_of_the_window(browser, server):
    """What stands on the blocks the x-ray sees through is hidden wholly (the owner, #729): a tree and a cow on the hill's top, the window open or opening,
    are in no frame's list. Read on every drawn frame from the hill's raising to the window whole, not at the end only (no half cow in a half-open window)."""
    g, x, y = set_up(browser, server)
    g.js("(() => { HdLook.freeze = performance.now(); return 1; })()")
    g.stamp(-1, 1, ["T.."], levels=["222"])
    g.spawn("cow", 1, 1, still=100000)
    tiles = [[x - 1, y + 1], [x, y + 1], [x + 1, y + 1]]
    seen, drawn_open = [], 0
    for _ in range(40):
        g.frames(1)
        if g.js("HdLook.win.a") > 0:
            drawn_open += 1
            seen += g.js(ON_TOP, [tiles, None])
    assert drawn_open > 5 and not seen, f"{drawn_open} frames with the window open; drawn on the hill's top: {seen[:4]}"
    g.js("(() => { HdLook.freeze = undefined; return 1; })()")
    tidy(g, x, y)


def test_a_cow_on_the_ridge_12_columns_aside_stays_drawn_on_every_frame(browser, server):
    """The window sees through the blocks in front of you, not the whole ridge: a cow (and a tree) on the same hill 12 columns to the side stand on blocks
    drawn solid: the cow is in every frame's list, the window open or not (the owner, #729: one step must not change the picture so much)."""
    g, x, y = set_up(browser, server)
    g.stamp(-14, 1, ["." * 29], levels=["2" * 29])
    g.stamp(12, 1, ["T"], levels=["2"])
    g.spawn("cow", 12, 1, still=100000)
    tiles = [[x + 12, y + 1]]
    drawn_open, missing = 0, []
    for _ in range(40):
        g.frames(1)
        listed = g.js(ON_TOP, [tiles, None])
        drawn_open += 1 if g.js("HdLook.win.a") > 0 else 0
        if not listed:
            missing.append(listed)
    assert drawn_open > 5 and not missing, f"{drawn_open} frames with the window open; frames missing the cow aside: {len(missing)}, first {missing[:1]}"


def test_a_cow_on_the_first_solid_column_beside_the_window_stays_drawn_on_every_frame(browser, server):
    """No margin: what stands on blocks the window sees through is hidden, and only there. The cow on the very next column (blocks drawn solid) is in every frame's list."""
    g, x, y = set_up(browser, server)
    g.stamp(-14, 1, ["." * 29], levels=["2" * 29])
    g.until("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy")
    xs = g.js("HdLook.win.tiles.map((t) => t[0])")
    edge = max(xs) + 1
    g.spawn("cow", edge - x, 1, still=100000)
    tiles = [[edge, y + 1]]
    drawn_open, missing = 0, []
    for _ in range(40):
        g.frames(1)
        listed = g.js(ON_TOP, [tiles, None])
        drawn_open += 1 if g.js("HdLook.win.a") > 0 else 0
        if not listed:
            missing.append(listed)
    assert drawn_open > 5 and not missing, f"window columns {min(xs)}..{max(xs)}; {drawn_open} frames with the window open; frames missing the cow at {edge}: {len(missing)}"


def test_a_cow_hidden_on_the_wall_you_are_behind_is_not_framed_when_you_aim_at_it(browser, server):
    """No frame round what is not seen: the cow on the wall's blocks, hidden by the window, is what you face; nothing is framed (a frame round the wall's piece told where it stood)."""
    g, x, y = set_up(browser, server)
    g.stamp(-2, 1, ["WWWWW"], levels=["11111"])
    g.spawn("cow", 0, 1, still=100000)
    g.until("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy")
    g.page.keyboard.press("ArrowDown")
    g.until("(() => { const a = aimedTile(); return !!a && !!a.it && !!a.it.ent && !HdLook.busy; })()")
    g.frames(5)
    state = g.js("JSON.stringify({framed: HdLook.framed, win: HdLook.win.a, aim: aimedTile().it.ent && aimedTile().it.ent.kind})")
    tidy(g, x, y)
    assert '"framed":false' in state, f"a frame is drawn round a hidden thing: {state}"


def test_a_tree_alone_in_front_of_you_opens_no_window_and_covers_you(browser, server):
    """Not blocks: a tree on level ground south of you covers you where it stands and opens no x-ray (the owner, #729)."""
    g, x, y = set_up(browser, server)
    covers, shown, at, over, drawn = look(g, lambda: g.stamp(0, 1, ["T"]))
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n})")
    tidy(g, x, y)
    assert covers > 1000 and over > 20 and shown == 0 and g.js("HdLook.win.a") == 0, f"tree: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (window {state}; first px {at}; drawn: {drawn})"


def test_a_rock_beside_a_wall_south_of_you_is_not_a_block_that_hides_you(browser, server):
    """The blocks that open the x-ray are built ones (walls, roofs, doors, put blocks), never a rock: a rock on your tile's south, a wall one tile to its side
    (not in front of you), opens no window and covers you where it stands."""
    g, x, y = set_up(browser, server)
    g.stamp(1, 1, ["W"])
    covers, shown, at, over, drawn = look(g, lambda: g.stamp(0, 1, ["M"]))
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n})")
    tidy(g, x, y)
    assert covers > 1000 and shown == 0 and g.js("HdLook.win.a") == 0, f"rock: {covers} px covered by it, {shown} show you through, window {state}; drawn: {drawn}"


def test_you_behind_a_house_wall_are_seen_through_it_whole_by_the_x_ray(browser, server):
    """Behind blocks (a wall) the one look is the x-ray (the owner, #729): the window opens on your space and you are drawn whole in it, never one px in two
    (main: a checker disc, `shown` 20 px). A state read: the window open and the land settled."""
    g, x, y = set_up(browser, server)
    g.stamp(-1, 1, ["WWW"])
    g.rest()
    g.until("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy")
    n_you, shown, at, _o, drawn = look(g, lambda: None, WHOLE)
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n, pitch: HdLook.cam.pitch})")
    tidy(g, x, y)
    assert n_you > 400 and shown >= n_you * .95, f"wall: {shown} of {n_you} px of you show (first not shown {at}; window {state}; drawn: {drawn})"


def test_you_under_a_roof_are_seen_through_it_whole_by_the_x_ray(browser, server):
    """Under a roof of a closed house you are the same x-ray: you whole in the opening, none of the roof's px laid over you one in two."""
    g = hd(browser, server)
    calm(g)
    g.js("setOpt('shadows', 0)")
    x, y = g.pos()
    x0, y0 = x - 1, y - 5
    g.stamp(-1, -5, ["WWWW", "WnnW", "W+WW"])
    g.rpc("dev_give", items={"roof": 12})
    assert g.js(PUT, [[[x0 + i, y0 + j, 3, "roof"] for j in (2, 1, 0) for i in range(4)], [[x0 + 1, y0 + 1, 0], [x0 + 2, y0 + 1, 0]]]) == []
    g.rpc("dev_teleport", x=x0 + 1, y=y0 + 1, z=0)
    g.arrive()
    g.until("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy")
    n_you, shown, at, _o, drawn = look(g, lambda: None, WHOLE)
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n, pitch: HdLook.cam.pitch})")
    g.page.close()
    assert n_you > 400 and shown >= n_you * .95, f"roof: {shown} of {n_you} px of you show (first not shown {at}; window {state}; drawn: {drawn})"


@pytest.mark.parametrize("name", ["cow"])
def test_you_in_a_cave_with_the_window_open_are_covered_by_what_stands_south_of_you(browser, server, name):
    """In a room under a hill the land's window is open on you (HdLook.win.a 1). A cow stands south of
    you in it: the px it draws are its own, nothing of you through them (main drew you through them:
    the checker over you, and the sprite's own hole round you). A state read, not a time: the window open and settled is the state waited on."""
    g = hd(browser, server)
    calm(g)
    g.js("setOpt('shadows', 0)")
    x, y = g.pos()
    g.stamp(3, -1, ["...", "...", ".W."], levels=["000"] * 3, roofs=["444"] * 3)      # a room 3 x 3 under a hill four high, east of you, a wall at its south: something in front of you, so your pass runs (hid not 0)
    g.rpc("dev_teleport", x=x + 4, y=y - 1, z=0)                              # its north middle: a tile south of you is in the room too
    g.until("HdLook.win.a === 1 && HdLook.win.n > 4 && !HdLook.busy")
    me = g.pos()
    g.until("HdLook.hid !== 0 && HdLook.win.a === 1 && !HdLook.busy")
    assert g.js("HdLook.hid") != 0 and g.js("HdLook.win.a") == 1
    place = lambda: g.spawn(name, 0, 1, still=100000)
    covers, shown, at, over, drawn = look(g, place)
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n, pitch: HdLook.cam.pitch, level: HdLook.level, me: myPos()})")
    tidy(g, x, y)
    assert covers > 0 and over > 20 and shown == 0, f"cave {name}: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn}; window: {state}; you were at {me})"


DUST = "(() => { for (const dx of [-1, 0, 1]) parts.push({x: myPos().x + .5 + dx * .4, y: myPos().y + 2, vx: 0, vy: 0, g: 0, life: 1e9, age: 0, c: '#d9c9a0', s: 3, by: myPos().y + 2.4}); return parts.length; })()"


def test_a_pile_and_a_puff_of_dust_two_tiles_south_take_nothing_of_you(browser, server):
    """What is `d` and not a body (a pile on the ground, a puff of dust: hd_stands, hd_fx) never moves your depth: none of
    your px lost against the picture with them left out, outside their own px (a guard of the depth rule, vox_style_sprites.js)."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)      # (noon, held: the sky and the sun's light move between pictures taken a moment apart)
    g.give(stone=1)
    g.rpc("dev_teleport", x=x, y=y + 2, z=0)
    g.act("drop", item="stone", n=1)
    g.rpc("dev_teleport", x=x, y=y, z=0)
    g.until(f"groundItems.some(([a, b]) => a === {x} && b === {y + 2}) && !lootAt({x}, {y + 2})")
    lost, you, at, _o, drawn = look(g, lambda: g.js(DUST), LOST, dust=True)
    g.js("(() => { parts.length = 0; return 1; })()")
    tidy(g, x, y)
    assert you > 400 and lost == 0, f"pile and dust: {lost} of your {you} px lost (first px {at}; drawn: {drawn})"


def test_a_cow_a_level_down_south_at_an_edge_takes_nothing_of_you(browser, server):
    """A creature a level below you, at the foot of the edge you stand on, is not in front of you: your px stay as they
    are with it left out, outside its own px."""
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(0, 0, ["."], levels=["1"])
    g.rpc("dev_teleport", x=x, y=y, z=1)
    g.until(f"myPos().x === {x} && myPos().y === {y} && !HdLook.busy")
    lost, you, at, _o, drawn = look(g, lambda: g.spawn("cow", 0, 1, still=100000), LOST)
    tidy(g, x, y)
    assert you > 400 and lost == 0, f"cow a level down: {lost} of your {you} px lost (first px {at}; drawn: {drawn})"


def test_the_tallest_creature_two_tiles_south_shows_none_of_you_through_it(browser, server):
    """A body two tiles south, tall and wide enough for its picture to cover your head, covers you as a thing does (the screen decides: its box meets yours)."""
    g, x, y = set_up(browser, server)
    covers, shown, at, over, drawn = look(g, lambda: g.spawn("mossback", 0, 2, still=100000))
    tidy(g, x, y)
    assert covers > 1000 and over > 20 and shown == 0, f"mossback: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn})"
