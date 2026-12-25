"""NOT committed: head share and circle state standing behind a one-block step, every race, HEAD .5 and .95."""
import json
import os
import pathlib

import pytest

from test_e2e_hd_cover_px import set_up

pytestmark = pytest.mark.e2e
OUT = pathlib.Path(os.environ["CIRCLE_OUT"])
LAYS = {
    "terrace": (-10, -8, ["." * 21] * 12, ["3" * 21] * 6 + ["4" * 21] * 6, [(-8, -3), (-4, -3), (0, -3), (4, -3), (8, -3)]),
    "terrace-stone": (-10, -8, ["." * 21] * 12, ["5" * 21] * 6 + ["6" * 21] * 6, [(-8, -3), (0, -3), (8, -3)]),
    "steps": (-8, -8, ["." * 17] * 11, ["0" * 17] * 6 + ["1" * 6 + "2" * 5 + "3" * 6] * 5, [(-5, -3), (0, -3), (5, -3)]),
}


@pytest.mark.parametrize("race", ["cat", "bunny", "bear", "frog", "duck"])
def test_head(browser, server, race):
    g, x, y = set_up(browser, server)
    g.stamp(-14, -14, ["." * 29] * 29)
    g.rpc("dev_creatures", clear=40)
    g.hour(.375, still=True)
    g.rpc("dev_race", race=race)
    g.wait(f"(() => {{ const q = [...ents.values()].find((q) => q.e && q.e.kind === 'agent' && q.e.id === myId); return !!q && (q.e.race || 'cat') === '{race}'; }})()")
    out = {}
    for name, (sx, sy, rows, lev, spots) in LAYS.items():
        g.stamp(sx, sy, rows, levels=lev)
        for head in (.5, .95):
            g.js(f"HdLook.headMin = {head}")
            for (dx, dy) in spots:
                g.rpc("dev_teleport", x=x + dx, y=y + 6, z=0)     # (open ground first: shut)
                g.arrive(); g.rest()
                g.rpc("dev_teleport", x=x + dx, y=y + dy, z=0)
                g.arrive(); g.rest()
                g.until("!HdLook.busy")
                g.frames(60)
                out[f"{name} {head} {dx}"] = g.js("[HdLook.rawShare, HdLook.win.on, HdLook.win.ce, HdLook.hid]")
    (OUT / f"head-{race}.json").write_text(json.dumps(out))
    g.page.close()
