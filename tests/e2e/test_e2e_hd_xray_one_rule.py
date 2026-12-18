"""The x-ray window over the player, ONE rule (#701, vox_style_glsl.js, vox_style_fs.js): whatever stands between the eye and
your space is cut with the land it stands on, a bush and a block someone built as the ground is; the checker discs round your
body are for when no window is open. (On the live game a player in a cut under bushes, a house beside: the bushes and the
house's edges one px in two, the land cut, a checker disc round the body, all in one frame.)"""

import json

from test_e2e_floors import PUT
from test_e2e_hd_sun import hd

# px of a checker round the body: a px that differs from the px 2 to its right and 2 under it and is the px 2 to its right
# and 2 under it (the shaders' "one px in two" is in cells of 2 device px, gl_FragCoord / 2; the land's own art is in whole art
# px, 4 device px at zoom 4, so a 2 px checker is never its paint). In the box round the body (CSS px from its feet).
CHECKER = """([x, y, z, w, up, down]) => { const a = HdLook.screenOf(x + .5, y + .5, z), k = devicePixelRatio, X = Math.round((a[0] - w) * k),
  Y = Math.round((a[1] - up) * k), W = Math.round(2 * w * k), H = Math.round((up + down) * k), d = HdLook.read(X, Y, W, H).data, n = [0, 0];
  const px = (i, j) => { const o = 4 * (j * W + i); return d[o] * 65536 + d[o + 1] * 256 + d[o + 2]; };
  for (let j = 0; j + 2 < H; j++) for (let i = 0; i + 2 < W; i++) { const p = px(i, j); n[1]++;
    if (p !== px(i + 2, j) && p !== px(i, j + 2) && p === px(i + 2, j + 2) && px(i + 2, j) === px(i, j + 2)) n[0]++; }
  return n; }"""


def test_what_stands_over_your_space_is_cut_with_the_land_and_no_checker_is_left_round_you(browser, server):
    g = hd(browser, server)
    g.hour(.3, still=True)
    g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0)")
    x, y = g.pos()
    # the live game's (caves, 1,-11): a cut one wide going down east a level a tile to 7 under the grass, open to the sky; trees on the
    # grass two and three south of it; a house's wall of planks five south
    g.stamp(-6, 2, ["T..T..T.T", ".T..T..T."], levels=["0" * 9] * 2)
    g.rpc("dev_give", items={"plank": 20})
    put = [(x + i, y + 5, z, "plank") for z in (1, 2) for i in range(-4, 3)]
    assert g.js(PUT, [put, [(x + i, y + 6, 0) for i in range(-4, 3)]]) == []
    for i in range(8):
        g.rpc("dev_col", tiles=[[x - 7 + i, y]], col=[-i])
    g.rest()
    g.rpc("dev_teleport", x=x, y=y, z=-7)
    g.wait("HdLook.win.a === 1 && HdLook.win.n > 0 && !HdLook.busy && HdLook.cam.pitch > HdLook.steep - .1", timeout=8000)
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")       # (the way's marks and the keys' boxes are painted over these px)
    g.rest()
    seen = g.js("(() => ({win: [HdLook.win.n, HdLook.win.a], pitch: HdLook.cam.pitch, fades: HdLook.fades()}))()")
    n, of = g.js(CHECKER, [x, y, -7, 48, 72, 24])
    print("PROBE #701", json.dumps({"checker px": n, "px": of, **seen}))
    assert seen["win"][1] == 1, seen
    assert n * 200 < of, f"{n} px of {of} round the body in a 2 px checker (one rule: what is over your space is cut): {json.dumps(seen)}"
