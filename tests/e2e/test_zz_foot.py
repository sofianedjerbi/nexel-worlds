"""The dark band at the foot of a block, on the ground in front of it, is the shade the block casts at its foot (the ambient
occlusion of the ground's corners that touch a solid cell, vox_style_land.js quad: AOK), whatever the block's height, and it
is nothing else: the same ground tile with the block removed has none. Read by TILE: the px of the one ground tile beside the
block's foot, with the block one, two and three cells high and with no block, the land at rest and the player far from it (no
circle); with a block it is darker than without by the same ratio for 1, 2 and 3 cells, and a tile three tiles from the block
has the same px with and without it. Read on the game's state (the land at rest), never after a time: it holds at 16 ms and at
200 ms frames."""
import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
TILE = """async ([x, y, z]) => { const frame = () => new Promise(requestAnimationFrame); await frame(); await frame();
  const k = cv.width / innerWidth, s = HdLook.screenOf(x, y, z), d = HdLook.read(Math.round(s[0] * k), Math.round(s[1] * k), 1, 1).data; return [d[0], d[1], d[2]]; }"""


def test_the_band_at_the_foot_of_a_block_is_the_shade_it_casts_there_whatever_its_height(browser, server):
    g, x, y = set_up(browser, server)
    g.hour(float(__import__('os').environ.get('HR', .375)), still=True)
    g.js("HdLook.headMin = .5")
    import os
    g.js(f"setOpt('shadows', {os.environ.get('SH', '1')})")
    seen = {}
    for hill in (5, 6, 7, 8):   # 5: no block at all
        g.stamp(-10, -10, ["." * 21] * 12, levels=["5" * 21] * 12) if hill == 5 else None
        if hill > 5:
            g.stamp(-10, -10, ["." * 21] * 7, levels=[str(hill) * 21] * 7)
        g.rpc("dev_teleport", x=x, y=y + 1, z=5)
        g.arrive()
        g.rest()
        g.until("!HdLook.busy")
        g.rest()
        seen[hill] = {f"{d:.2f}": g.js(TILE, [x + .5, y - 3 + d, 5]) for d in (-.6, -.3, -.1, .04, .2, .5, .9, 1.4, 2.0, 3.0)}
    say = f"by tile, the ground tile at the block's foot and the one three tiles on, per block height (5: none): {seen}"
    print('SHADE', seen)
    none, one, two, three = seen[5], seen[6], seen[7], seen[8]
    assert all(one["far"][i] == none["far"][i] == two["far"][i] == three["far"][i] for i in range(3)), say
    assert all(one["foot"][i] < none["foot"][i] for i in range(3)), say
    assert one["foot"] == two["foot"] == three["foot"], say
    assert not g.errors
