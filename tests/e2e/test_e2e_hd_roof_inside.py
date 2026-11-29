"""The HD look: a roof seen from inside its house (#500)."""
from test_e2e_hd import MADE, PUT, hd

# the px of the meadow's green in the picture between two places of the world (a, b: [x, y, level]), row by row: [row, how many, the first one]
GREENS = """([a, b]) => { const p = HdLook.screenOf(...a), q = HdLook.screenOf(...b), k = cv.width / innerWidth, x0 = Math.round(p[0] * k), y0 = Math.round(p[1] * k), w = Math.round((q[0] - p[0]) * k), h = Math.round((q[1] - p[1]) * k);
  const d = HdLook.read(x0, y0, w, h).data, rows = []; for (let j = 0; j < h; j++) { let n = 0, first = -1; for (let i = 0; i < w; i++) { const o = (j * w + i) * 4; if (d[o + 1] > d[o] + 12 && d[o + 1] > d[o + 2] + 20) { n++; if (first < 0) first = i; } } if (n) rows.push([j, n, first]); }
  return {w, h, px: k * 0 + (q[0] - p[0]) * k / ((b[0] - a[0]) * 16), rows}; }"""


def test_a_roof_inside_a_closed_house_shows_nothing_behind_it(browser, server):
    """The owner's picture (#500): inside a closed house the roof over the north wall stands, and under its eave, through
    the eave's scallops, the meadow behind the house showed as a row of green px. What is seen there is the wall's top:
    no px of the meadow's green is in the eave's strip, read from the picture."""
    g = hd(browser, server)
    try:
        x, y = g.pos()
        x0, y0 = x - 1, y - 5
        g.stamp(-1, -5, ["WWWW", "WnnW", "W+WW"])
        g.rpc("dev_give", items={"roof": 12})
        room = [[x0 + 1, y0 + 1, 0], [x0 + 2, y0 + 1, 0]]
        assert g.js(PUT, [[[x0 + i, y0 + j, 3, "roof"] for j in (2, 1, 0) for i in range(4)], room]) == []
        g.rpc("dev_teleport", x=x0 + 1, y=y0 + 1, z=0); g.arrive()
        made = g.js(MADE, 900)
        g.rest()
        up = 7 / g.js("RELIEF_STEP")              # (the eave: 7 px of shingles' front over the wall's top, at the south edge of the roof's row that stands)
        got = g.js(GREENS, [[x0 + .15, y0 + 1, 2 + up], [x0 + 3.85, y0 + 1, 2]])
        boxes = g.js("([x, y]) => [0, 1, 2, 3].map((i) => (HdThings.at(x + i, y) || []).map((b) => [b.z, b.h, !!b.top, !!b.front, !!b.west, !!b.east, b.y, b.d, JSON.stringify(b.tilt || 0)].join('/')).join(' '))", [x0, y0])
        assert not got["rows"], str((made, got, boxes))
    finally:
        g.page.close()
