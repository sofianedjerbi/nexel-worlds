"""#720: lying in a bed, a bed south of the tile you lay down from had its blanket in a checker of the ground. In the HD
look what stands south of you is seen through in a disc round you, one px in two, so that you show behind it
(vox_style_glsl.js, sil 2). Lying down you are not standing there any more: the disc stayed round that empty tile and
showed the ground through the bed."""

from test_e2e_hd_sun import hd

# Your lying in a bed, as the world says it (myAction: what the page draws you doing), held on the page each frame: by day a
# sleep is one tick of the world (test_e2e_beds.py reads it at the moment it begins); then let go.
LIE = """(dir) => { window.__lain = {tool: 'sleep', dir}; const keep = () => { if (window.__lain) { myAction = window.__lain; requestAnimationFrame(keep); } }; keep(); return 1; }"""
UP = "(() => { window.__lain = null; myAction = null; return 1; })()"
# the colours on the screen over a rectangle of the ground (x + u, y + v: its corners, in tiles)
COLOURS = """([x, y, z, u0, v0, u1, v1]) => { const a = HdLook.screenOf(x + u0, y + v0, z), b = HdLook.screenOf(x + u1, y + v1, z), k = cv.width / innerWidth;
  const X = Math.round(a[0] * k), Y = Math.round(a[1] * k), W = Math.max(1, Math.round((b[0] - a[0]) * k)), H = Math.max(1, Math.round((b[1] - a[1]) * k));
  const d = HdLook.read(X, Y, W, H).data, out = []; for (let i = 0; i < d.length; i += 4) out.push([d[i], d[i + 1], d[i + 2]].join()); return out; }"""


def test_lying_in_a_bed_the_bed_south_of_you_keeps_its_blanket_whole(browser, server):
    g = hd(browser, server)
    x, y = g.pos()
    z = g.server().get("z", 0)
    g.stamp(0, -1, ["B"])                                   # a bed north of you, its foot on the tile beside you: you lie in it
    g.stamp(0, 1, ["5"])                                    # and one south of you, its pillow at the bottom
    g.until(f"combAt({x}, {y - 1}) === 'B' && combAt({x}, {y + 1}) === '5'")
    g.js(LIE, "N")
    g.until("myAction && myAction.tool === 'sleep' && !HdLook.busy")
    g.rest()
    meadow = set(g.js(COLOURS, [x + 2, y + 1, z, 4 / 16, -6 / 16, 12 / 16, 0]))      # (the meadow beside the south bed, the same rows)
    blanket = g.js(COLOURS, [x, y + 1, z, 4 / 16, -6 / 16, 12 / 16, 0])              # (the south bed's blanket, a px in from its frame)
    ground = [c for c in blanket if c in meadow]
    state = g.js("JSON.stringify({action: myAction, me: [ents.get('agent' + myId).x, ents.get('agent' + myId).y], busy: HdLook.busy})")
    g.js(UP)
    assert blanket and not ground, f"the south bed's blanket has {len(ground)} of its {len(blanket)} px the meadow's ({sorted(set(ground))[:6]}), the meadow {sorted(meadow)[:6]}; {state}"
    assert not g.errors
