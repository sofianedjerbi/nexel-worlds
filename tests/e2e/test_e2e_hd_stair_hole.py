"""#718, the owner: "we can see the above right in the middle of the hole. this is coming from something inconsistent".
A stair dug down from a meadow, open to the sky, one tile wide: the land south of it hides its floors from the eye, so
the x-ray window opens on it (vox_land_space.js boxes, host.sunk). Each step's box went up two levels over its floor
only, while the bank in front of it stands as high as the meadow: on the deep steps the meadow's grass (and what grows on
it) was drawn in the hole, over the hole's far wall, between the shallow steps' boxes that reached the meadow. A step's box
now goes up to the land south of it, the land that hides it: no px of the hole is the meadow's."""

import json

from test_e2e_hd_sun import hd
from test_e2e_hd_window import BAND, PX, ROW

TOP = 6


def test_in_a_stair_dug_down_from_the_meadow_no_grass_is_drawn_in_the_hole(browser, server):
    g = hd(browser, server)
    g.hour(.3, still=True)
    x, y = g.pos()
    g.stamp(-9, -6, ["." * 19] * 13, levels=[str(TOP) * 19] * 13)
    g.rest()
    steps = [(x - 5 + k, TOP - 1 - k) for k in range(TOP)]                         # (west to east, a level down a step: 5 ... 0, open to the sky)
    for sx, f in steps:
        g.rpc("dev_col", tiles=[[sx, y]], col=[f])
    g.rest()
    g.rpc("dev_teleport", x=x, y=y, z=0)                                          # (on the deepest step)
    g.wait(f"HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    g.js("(() => { WayShow.paint = () => {}; Target.off = true; return 1; })()")   # (the way out's marks and the keys' boxes are painted over these px)
    g.rest()
    # the hole's far wall over each step, a level at a time up to the meadow: its own earth, or the window (stone), never the meadow
    meadow = g.js(BAND, [x + 4.5, y - 1.5, TOP, ROW])                             # (the meadow as drawn beside the hole, on the screen: six levels up, north of that is off it)
    seen = [[sx, f, z, g.js(PX, [sx + .5, y + .02, z + .5])] for sx, f in steps[:-1] for z in range(f, TOP)]   # (not your own step: your body stands there)
    like = [s for s in seen if sum(abs(a - b) for a, b in zip(s[3], meadow)) < 36]
    assert not like, f"the meadow ({meadow}) drawn in the hole ([x, step's floor, level, px]): " + json.dumps(like) + "; all: " + json.dumps(seen) + "; window: " + json.dumps(g.js("HdLook.win"))
    assert not g.errors
