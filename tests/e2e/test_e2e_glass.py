"""Glass (#135): a block you see through. In hand it goes on what you face, the ground or a block; its faces keep a pale
edge where the glass ends and a glint, the rest clear; glass beside glass is one sheet; it throws no shadow."""

from waits import QUIET

# a tile's pieces (HdThings.at) that are the glass block at height z: for each, its faces' px read from the sheet.
# -> [{clear, edge, white, n} for top and front, the front's left column, and the tile's other pieces (a block's shadow is some of them)]
FACES = """([x, y, z]) => { const S = HdThings.sheet, UP = RELIEF_STEP, all = HdThings.at(x, y), b = all.find((o) => o.top && o.front && o.w === 16 && o.h === UP && o.z === (z - 1) * UP && !o.ghost);
  if (!b) return {none: all.map((o) => [o.x, o.y, o.z, o.w, o.d, o.h, !!o.top, !!o.front].join()).join(' | '), cell: String(Floors.get(x, y, z))};
  const read = (p, w, h) => { const r = {clear: 0, edge: 0, white: 0, n: w * h, left: 0}; for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const v = S.px[(p[1] + j) * S.w + p[0] + i] >>> 0;
    if (!v) r.clear++; else if (v === 0xffffffff) r.white++; else if (v === 0xfff2eacf) { r.edge++; if (i === 0) r.left++; } } return r; };
  return {top: read(b.top, 16, 16), front: read(b.front, 16, UP), east: !!b.east, west: !!b.west, others: all.length - 1, up: UP}; }"""
SAY = "([x, y, shift]) => { const i = intent({x, y}, shift); return i ? i.text + (i.ok === false ? ' (no)' : '') : ''; }"


def test_glass_in_hand_goes_on_what_you_face_and_is_seen_through(game):
    x, y = game.pos()
    game.give(glass=3, plank=1)
    game.hold_item("glass")
    z = game.js(f"topAt({x}, {y - 1})") + 1
    assert game.js(SAY, [x, y - 1, False]) == "Place glass", game.js(SAY, [x, y - 1, False])
    game.js(f"perform({{x: {x}, y: {y - 1}}}, intent({{x: {x}, y: {y - 1}}}, false))")
    game.until(f"(() => {{ const c = Floors.get({x}, {y - 1}, {z}); return !!c && c[0] === 'glass' && ({QUIET})(); }})()")
    assert game.inv("glass") == 2
    f = game.js(FACES, [x, y - 1, z])
    assert "none" not in f, str(f)
    up = f["up"]
    # alone: a pale edge all round each face (its four sides, the corners once), a glint of white inside, the rest clear
    assert f["top"]["edge"] >= 60 and f["front"]["edge"] >= 2 * 16 + 2 * (up - 2), str(f)
    assert f["front"]["left"] == up and f["front"]["white"] >= 2 and f["top"]["white"] >= 2, str(f)
    assert f["front"]["clear"] > f["front"]["n"] // 2 and f["top"]["clear"] > f["top"]["n"] // 2, str(f)
    assert f["others"] == 0, str(f)                                            # the light goes through: no shadow among the tile's pieces
    # a second one east of it: one sheet, no edge between them
    game.js(f"perform({{x: {x + 1}, y: {y - 1}}}, intent({{x: {x + 1}, y: {y - 1}}}, false))")
    game.until(f"(() => {{ const c = Floors.get({x + 1}, {y - 1}, {z}); return !!c && c[0] === 'glass' && ({QUIET})(); }})()")
    f = game.js(FACES, [x, y - 1, z])
    assert "none" not in f, str(f)
    assert not f["east"] and f["west"] and f["front"]["left"] == up, str(f)   # (its east face is the glass beside it: not drawn)
    g2 = game.js(FACES, [x + 1, y - 1, z])
    assert "none" not in g2 and g2["front"]["left"] == 2 and not g2["west"], str(g2)   # (its west edge gone: the top and bottom lines alone at that column)
    # planks on the east one: a block that is not glass throws its shadow (the check above sees one when there is one)
    game.hold_item("plank")
    assert game.js(SAY, [x + 1, y - 1, False]) == "Put planks on top", game.js(SAY, [x + 1, y - 1, False])
    game.js(f"perform({{x: {x + 1}, y: {y - 1}}}, intent({{x: {x + 1}, y: {y - 1}}}, false))")
    game.until(f"(() => {{ const c = Floors.get({x + 1}, {y - 1}, {z + 1}); return !!c && c[0] === 'plank' && ({QUIET})(); }})()")
    flat = game.js(f"HdThings.at({x + 1}, {y - 1}).map((o) => [o.x, o.y, o.z, o.w, o.d, o.h].join())")
    assert len(flat) > 2 and any(o.endswith(",0") for o in flat), str(flat)    # (the two blocks, and the shadow's flat pieces on the ground round them)
    game.hold_item("glass")
    # one on it; then Shift: the block is taken back
    assert game.js(SAY, [x, y - 1, False]) == "Place glass", game.js(SAY, [x, y - 1, False])
    assert game.js(SAY, [x, y - 1, True]) == "Take the glass", game.js(SAY, [x, y - 1, True])
    game.js(f"(() => {{ const p = {{x: {x}, y: {y - 1}}}, i = intent(p, true); i.run('N'); }})()")
    game.until(f"!Floors.get({x}, {y - 1}, {z}) && ({QUIET})()")
    assert game.inv("glass") == 2
