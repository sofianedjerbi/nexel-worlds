"""The whole cave is open to you (#8; the owner: "the whole cave should show up to the player, not a small radius",
"the whole point of xray is to unlock the whole view of a cave entirely"). Under the land, your space is every floor
you can walk or drop to in the land made round you (as far as the view distance makes it), however far round the
cave winds: not 24 steps of it. A cave of 50 tiles, winding back on itself and branching, on the screen, is opened to
its far ends from one end of it: every floor of it is in the x-ray window (the land over it is drawn whole, seen
through, never cut away: #716).

#729, the owner's rule of one circle of sight ("the same everywhere: ridge, wall, ... cave, tunnel", circle-spec.md point 3: your space is the air joined to you, "searched just past the circle's reach"): the
window is no longer the cave's whole shape. The floors within SIGHT steps of you are in it, the rest of the 50 tiles, round the bends, are not, and the rock beside the branch stays shut, as before. The old claim,
every floor of the cave open from one end, is gone with the window of the space's whole shape (spec: "the window in your space's whole shape ... delete them")."""

from test_e2e_hd_sun import hd

SIGHT = 7                                                                     # (vox_land_space.js SIGHT: tiles of your space made, the circle's reach and a margin)
WIN = "([x, y]) => HdLook.win.tiles.some((t) => t[0] === x && t[1] === y)"
W = 15
# three rows of 15 joined at alternate ends (its far end 46 steps from the west end of the first), and a branch of 3
# south off the last one (42 steps): past 24 steps it was left shut, and past R (about 30 on this screen) by steps too
CAVE = ({(i, -2) for i in range(W)} | {(W - 1, -1)} | {(i, 0) for i in range(W)} | {(0, 1)} | {(i, 2) for i in range(W)}
        | {(7, j) for j in range(3, 6)})


def test_a_cave_winding_back_on_itself_is_opened_as_far_as_the_circle_reaches(browser, server):
    g = hd(browser, server)
    g.js("setOpt('view', 41)")
    x, y = g.pos()
    g.stamp(-6, -8, ["." * (W + 12)] * 17, levels=["4" * (W + 12)] * 17)          # a meadow at 4
    try:
        g.rest()
        rows = ["".join("." if (i, j) in CAVE else "/" for i in range(W)) for j in range(-2, 6)]   # ("/" is no tile, devtools STAMP_SKIP: left as it is. " " is the
        # empty block: it laid the whole box as one room)
        g.stamp(0, -2, rows, levels=["1" * W] * 8, roofs=["3" * W] * 8, heads=["2" * W] * 8)   # under it the cave, its floor at 1, two cells of air
        g.rpc("dev_teleport", x=x, y=y - 2, z=1)                                      # at the west end of its first row
        g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=20000)
        g.rest()
        steps = {(0, -2): 0}                                                          # (each floor's steps from the west end, along the cave)
        todo = [(0, -2)]
        while todo:
            c = todo.pop(0)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n in CAVE and n not in steps:
                    steps[n] = steps[c] + 1
                    todo.append(n)
        seen = {t: bool(g.js(WIN, [x + t[0], y + t[1]])) for t in sorted(CAVE)}
        near, far = [t for t in seen if steps[t] <= SIGHT], [t for t in seen if steps[t] > SIGHT]
        state = f"win {sorted(t for t in seen if seen[t])}; steps {steps}; sight {SIGHT}"
        assert all(seen[t] for t in near), f"a floor within {SIGHT} steps is shut: {[t for t in near if not seen[t]]}; {state}"   # the floors of your space the circle can reach: open
        assert not any(seen[t] for t in far), f"a floor past {SIGHT} steps is open: {[t for t in far if seen[t]]}; {state}"   # the cave past it is not looked through: the circle is round you, not the cave's shape
        for t in ([x + 3, y + 5], [x + 11, y + 5]):                                   # the rock beside its branch: not looked through
            assert not g.js(WIN, t), (t, g.js("HdLook.win.tiles"))
        assert not g.errors
    finally:                                                                      # (the land laid back flat: the tests after this one on
        g.stamp(-6, -8, ["." * (W + 12)] * 17, levels=["0" * (W + 12)] * 17)      # the worker's world read it, place_air's pointer the meadow at 4)
