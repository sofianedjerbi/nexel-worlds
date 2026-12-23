"""Behind a tree, a rock or a creature you are simply covered: no outline, no checker (#729)."""
import json

import pytest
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


# another player at rest on a tile, as the game knows it: the glide is done (drawn place = the server's tile), nothing walking, no hop or fall left, landed (feet on the ground), the standing pose.
# (Its idle clock is HdLook.freeze's: look() holds it before the player is put there.)
AT_REST = """(([name, x, y]) => { const q = [...ents.values()].find((p) => p.e && p.e.name === name); if (!q) return false; const b = BodyPlace.of(q);
  return q.x === q.tx && q.y === q.ty && q.tx === x && q.ty === y && !q.walking && b.mode === 'walk' && !b.air && !b.pose && !b.fall && b.up === 0 && b.z === b.ground; })"""
DRAWN = "(() => ((HdLook.seen && HdLook.seen.list) || []).filter((s) => !s.top).map((s) => [s.x, s.y, s.z, s.canvas._h, !!s.d, s.tx].join()).join(' | '))()"


def look(g, place, count=COUNT):
    """The three pictures (all, you left out, you and what stands left out) with the stands' own moves held (HdLook.freeze: the clock a thing's sway
    and a creature's idle read), and (px it covers, of them px where you show through)."""
    g.js("(() => { HdLook.freeze = performance.now(); return 1; })()")
    place()
    g.rest()
    drawn = ""
    for mode in OMIT:
        shot(g, mode)
        if mode == "all":
            drawn = g.js(DRAWN)      # (what stood there with nothing left out: a red names the sprites, their place and picture)
    got = g.js(count)
    got.append(drawn)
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


def test_you_behind_land_and_a_tree_on_it_show_nothing_through_the_tree(browser, server):
    """The land hides you (your outline shows through it, #376) and a tree stands in front, on the land: the tree's own px
    are the tree's, nothing of you in them."""
    g, x, y = set_up(browser, server)
    covers, shown, at, over, drawn = look(g, lambda: g.stamp(0, 1, ["T"], levels=["1"]))
    tidy(g, x, y)
    assert covers > 1000 and over > 20 and shown == 0, f"tree on land: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn})"


def test_you_behind_a_house_wall_are_shown_through_it_as_on_main(browser, server):
    """What stands as boxes (walls, fences, roofs) is not part of #729's first change: behind a wall you show through it
    as before (the disc of checker round you, hd_things.js). The house's own look is the owner's pick (#729, 2nd part)."""
    g, x, y = set_up(browser, server)
    _, shown, at, _o, _d = look(g, lambda: g.stamp(0, 1, ["W"]), YOU)
    tidy(g, x, y)
    assert shown > 20, f"wall: {shown} px of you show through it ({at})"


@pytest.mark.parametrize("name", ["cow", "torch"])
def test_you_in_a_cave_with_the_window_open_are_covered_by_what_stands_south_of_you(browser, server, name):
    """In a room under a hill the land's window is open on you (HdLook.win.a 1). A cow, or a torch, stands south of
    you in it: the px it draws are its own, nothing of you through them (the pass that draws you with the window open,
    hd 2, drew you whole over them). A state read, not a time: the window open and settled is the state waited on."""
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
    if name == "torch":      # (a thin thing: over may be small, even 0 where it stands beside your px; the cow is the one that must cover a real number of them)
        g.give(torch=1)
        place = lambda: g.act("place", dir="S", item="torch")
    else:
        place = lambda: g.spawn("cow", 0, 1, still=100000)
    covers, shown, at, over, drawn = look(g, place)
    state = g.js("JSON.stringify({a: HdLook.win.a, n: HdLook.win.n, pitch: HdLook.cam.pitch, level: HdLook.level, me: myPos()})")
    tidy(g, x, y)
    assert covers > 0 and over >= (20 if name == "cow" else 0) and shown == 0, f"cave {name}: {covers} px covered by it, {shown} of them show you through, {over} of your px under it (first px {at}; drawn: {drawn}; window: {state}; you were at {me})"
