"""NOT committed: where the grass under the open circle comes from."""
import json
import os

import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OPEN = "HdLook.win.ce > .999 && HdLook.win.on > .999 && HdLook.rawHid"


@pytest.mark.parametrize("lv", [(5, 6)], ids=["step"])
def test_stone(browser, server, lv):
    a, b = lv
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.js("HdLook.headMin = .5")
    g.js("(() => { window.__pt = []; const o = Voxels.host.paintTop; Voxels.host.paintTop = function (x, y, z, ...a) { if (x === 0 && y >= -44 && y <= -42) window.__pt.push([x, y, z]); return o.call(this, x, y, z, ...a); }; return 1; })()")
    g.stamp(-10, -10, ["." * 21] * 12, levels=[str(a) * 21] * 7 + [str(b) * 21] * 5)
    g.rpc("dev_teleport", x=x, y=y - 4, z=0)
    g.arrive(); g.rest()
    g.until(OPEN)
    g.until("!HdLook.busy")
    pts = [[x + .5, y - 4 + t + .5, z] for t in range(-3, 9) for z in (0, a, b)]
    out = g.js("""async (pts) => { const frame = () => new Promise(requestAnimationFrame), k = cv.width / innerWidth; await frame(); await frame();
      const col = (X, Y) => Array.from(HdLook.read(X, Y, 1, 1).data).slice(0, 3);
      const q = pts.map(([x, y, z]) => { const s = HdLook.screenOf(x, y, z); return [x, y, z, Math.round(s[0] * k), Math.round(s[1] * k)]; });
      const dbg = []; for (const Y of [230, 270, 290, 300, 306, 310, 316, 320, 330, 340]) dbg.push([Y, col(480, Y), col(440, Y)]);
      const W = cv.width, H = cv.height, hits = []; for (let Y = 0; Y < H; Y += 2) for (let X2 = 0; X2 < W; X2 += 4) { const c = col(X2, Y); if (c[1] > c[2] + 40 && c[1] > c[0] - 10) hits.push([X2, Y, c]); }
      const xs = hits.map(h => h[0]), ys = hits.map(h => h[1]); const box = hits.length ? [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)] : null;
      const column = [], row = []; if (box) { const mx = Math.round((box[0] + box[1]) / 2), my = Math.round((box[2] + box[3]) / 2); for (let Y = box[2] - 20; Y < box[3] + 20; Y += 2) column.push([Y, col(mx, Y)]); for (let X2 = box[0] - 40; X2 < box[1] + 40; X2 += 20) row.push([X2, col(X2, my)]); }
      const info = {}; for (const yy of [-44, -43, -42]) for (const zz of [4, 5, 6]) info[yy + "," + zz] = [topAt(0, yy), matAt(0, yy), gndAt(0, yy), VoxPaint.level(0, yy, zz), VoxPaint.rocky(0, yy, zz)];
      return {q, column, row, W, H, box, n: hits.length, me: myPos(), info, pt: window.__pt, dbg}; }""", pts)
    pathlib = __import__("pathlib")
    pathlib.Path(os.environ["CIRCLE_OUT"], f"stone10-{b}.json").write_text(json.dumps(out))
