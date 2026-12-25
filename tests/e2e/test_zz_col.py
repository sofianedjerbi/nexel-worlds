import pytest
from test_e2e_hd_cover_px import set_up
from test_e2e_hd_circle_floor import _cave, OPEN, GREEN
pytestmark = pytest.mark.e2e
READ = "async ([x, y, z]) => { await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame); const r = await (" + GREEN + ")([x, y, z]); return r.n; }"

def test_col(browser, server):
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    dy, z = _cave(g)
    g.rpc("dev_teleport", x=x, y=y + dy, z=z)
    g.arrive(); g.rest(); g.until(OPEN); g.until("!HdLook.busy"); g.rest()
    pt = [x + .5, y + dy + .5, z]
    out = {"as_is": g.js(READ, pt)}
    g.js("Target.off = true"); g.rest(); out["target_off"] = g.js(READ, pt)
    g.js("Target.off = false"); g.js("(() => { window.__wp = WayShow.paint; WayShow.paint = () => {}; return 1; })()"); g.rest(); out["wayshow_off"] = g.js(READ, pt)
    g.js("Target.off = true"); g.rest(); out["both_off"] = g.js(READ, pt)
    print("RES", out, flush=True)
    assert 0
