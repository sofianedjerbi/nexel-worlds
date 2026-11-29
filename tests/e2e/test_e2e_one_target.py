"""One target, one box (#360): facing a tree with an axe in hand, what X takes down is shown once, by the corners round
the whole tree (hd_marks.js), not also by a block-high box on its tile inside them (target.js)."""
from test_e2e_hd_sun import hd
from test_e2e_target import stage
from test_e2e_wild import shot

# the frame's marks: the aim's corners (HdLook.aim), the cell the key in focus acts on (Target.sel), the boxes drawn
# (Target.drew, but those another mark stands for: under your sprite, the way out's, your own block, the corners')
MARKS = """(() => { const s = Target.sel, a = HdLook.aim, drawn = (d) => !d.bracketed && !d.under && !d.way && !d.mine;
  return {aim: !!a, sel: s && [s.key, s.x, s.y], boxes: Target.drew.filter(drawn).map((d) => [d.key, d.x, d.y]),
    bracketed: Target.drew.filter((d) => d.bracketed).map((d) => [d.key, d.x, d.y])}; })()"""


def test_facing_a_tree_with_an_axe_draws_its_corners_and_no_box_inside(browser, server):
    """The tree east of you, an axe in hand: X's cell is the tree's tile (what the key takes), its corners are drawn
    round the whole tree, and no box is drawn on that tile inside them."""
    game = hd(browser, server)
    game.give(axe=1)
    stage(game, "tree")
    game.hold_item("axe")
    x, y = game.pos()
    game.until(f"Target.sel && Target.sel.key === 'alt' && Target.sel.x === {x + 1} && Target.sel.y === {y} && !!HdLook.aim")   # (the frame that aims at it)
    game.rest()
    m = game.js(MARKS)
    shot(game, "one_target")
    assert m["aim"] and m["sel"] == ["alt", x + 1, y], m
    assert m["boxes"] == [], m                                    # (the owner's picture: a solid square, crown and trunk, inside the corners)
    assert m["bracketed"] == [["alt", x + 1, y]], m


# the px of a cell's box on the screen that are a box's line: [orange (a key takes it), cream (a key uses it)], and the cell's own
# record (Target.drew). Read from the picture itself: a box drawn by any other hand would be counted too
LINES = """(c) => { const art = HdLook.art(), k = devicePixelRatio, P = [];
  for (const i of [0, 1]) for (const j of [0, 1]) for (const l of [0, 1]) P.push(art.at(c.x + i, c.y + j, c.z - l));
  const x0 = Math.floor(Math.min(...P.map((p) => p[0])) * k), y0 = Math.floor(Math.min(...P.map((p) => p[1])) * k), w = Math.ceil(Math.max(...P.map((p) => p[0])) * k) - x0, h = Math.ceil(Math.max(...P.map((p) => p[1])) * k) - y0;
  const d = HdLook.read(x0, y0, w, h).data, n = [0, 0], near = (o, r, g, b) => Math.abs(d[o] - r) + Math.abs(d[o + 1] - g) + Math.abs(d[o + 2] - b) < 30;
  for (let o = 0; o < d.length; o += 4) { if (near(o, 255, 157, 60)) n[0]++; if (near(o, 255, 248, 232)) n[1]++; }
  return n; }"""
CELLS = "Target.drew.map((d) => ({key: d.key, kind: d.kind, x: d.x, y: d.y, z: d.z, quiet: !!d.quiet, line: d.line || 0, way: !!d.way, mine: !!d.mine, bracketed: !!d.bracketed, under: !!d.under}))"


def test_the_cells_box_is_drawn_in_build_mode_only(browser, server):
    """The owner (#504): "orange thing should be build mode only". Earth in hand, facing flat ground by the keys: Space
    would put a block before you and X take the ground there. Out of build mode neither cell has a box, orange or
    cream: no px of a box's line is on them; the cells the keys act on are told all the same. In build mode the
    cursor's box is drawn, its line's px on the screen."""
    game = hd(browser, server)
    game.give(dirt=6)
    stage(game, "flat")
    game.hold_item("dirt")
    x, y = game.pos()
    game.press("ArrowRight", 60)              # (playing by keys: the aim is the tile you face)
    game.rpc("dev_teleport", x=x, y=y)        # (the key walked you on: back where the ground was laid, facing east)
    game.arrive()
    game.face(1, 0)
    game.until("['use', 'alt'].every((k) => Target.drew.some((d) => d.key === k))")   # (the frame that tells both keys' cells)
    game.rest()
    cells = game.js(CELLS)
    px = [game.js(LINES, c) for c in cells]
    said = str(("out of build mode: the cells told", cells, "px of a box's line on each, [orange, cream]", px, "build", game.js("Build.on")))
    assert {c["key"] for c in cells} >= {"use", "alt"} and all(c["quiet"] and not c["line"] for c in cells), said
    assert all(n == [0, 0] for n in px), said
    game.press("z")
    game.until("Build.on && Target.drew.some((d) => d.line > 0)")
    game.rest()
    cells = game.js(CELLS)
    px = [game.js(LINES, c) for c in cells]
    said = str(("build mode: the cells drawn", cells, "px of a box's line on each, [orange, cream]", px))
    assert cells and not any(c["quiet"] for c in cells) and any(c["line"] > 0 for c in cells), said
    assert any(sum(n) > 0 for n in px), said
    game.page.close()
