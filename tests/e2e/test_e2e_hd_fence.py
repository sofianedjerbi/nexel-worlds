"""A fence stands a block high (#609, the owner's pick A): its post's wood rises from the land to one level over it, its cap
to the post's far edge, as the HD look projects a level (View.at), within an art px. Its paint is fences_tall.png's 16 rows
over that level (tools/derived_art.py TALL; tests/test_derived_art.py), a px of paint a px of height, not the pack's 12
stretched 4/3."""

from test_e2e_hd_sun import hd

# Down the middle of a lone post (its x), from half a level over its top to under its foot: the picture's px (device px),
# where the post's foot (its front face at the land), its top's near edge and its top's far edge are projected, and the
# px an art px is on the screen (HdLook.art().u). The post: 6 px wide, 4 deep, its front 12/16 of a tile in (hd_fences.js)
COLUMN = """([x, y, z]) => { const k = cv.width / innerWidth, at = (yy, zz) => Math.round(HdLook.screenOf(x, yy, zz)[1] * k);
  const X = Math.round(HdLook.screenOf(x, y + .75, z)[0] * k), y0 = at(y + .5, z + 1.5), y1 = at(y + .75, z - .3), d = HdLook.read(X, y0, 1, y1 - y0).data, wood = [];
  for (let i = 0; i < d.length; i += 4) if (d[i] > d[i + 1] + 10) wood.push(y0 + i / 4);
  return {wood: wood.length ? [wood[0], wood[wood.length - 1]] : null, foot: at(y + .75, z), front: at(y + .75, z + 1), back: at(y + .5, z + 1), u: HdLook.art().u * k, X}; }"""


def test_a_post_stands_one_level_from_the_land_to_its_cap(browser, server):
    g = hd(browser, server)
    try:
        g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0); setOpt('shadows', 0)")
        g.hour(.3, still=True)
        x, y = g.pos()
        g.stamp(0, -3, ["#"])                                         # (a lone post, three rows north of you: nothing beside it)
        g.rest()
        z = g.js(f"floorAt({x}, {y - 3})")
        c = g.js(COLUMN, [x + .5, y - 3, z])
        said = f"the post's wood from px {c['wood']}; projected: its top's far edge {c['back']}, its front's top {c['front']}, its foot {c['foot']}; an art px {c['u']} px, at x {c['X']}"   # (a string: pytest cuts a dict to "...")
        assert c["wood"], said                                        # (the post is drawn there)
        assert abs(c["wood"][0] - c["back"]) <= c["u"] + 1, said      # its cap at one level over the land, to its far edge
        assert abs(c["wood"][1] - c["foot"]) <= c["u"] + 1, said      # its foot on the land
        assert not g.errors
    finally:
        g.page.close()
