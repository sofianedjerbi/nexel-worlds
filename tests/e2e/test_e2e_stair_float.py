"""#724, the owner on the #716 videos: "why when character go down we see him flying above". Down doben00's stair tunnel
in caves the way drops three levels at its mouth, then goes on down a level a step. The drop's fall (jump.js fallOf) was
over once you were down, but it was let go only on a frame that saw you on a tile's very middle: a walk made by the
world (move_to: an agent, a click far off) goes on through the middles without one, so the fall stayed, its level
with it, and every step further down drew you at the foot of the drop, over the land, ten levels up at the bottom.
A fall now holds only while the body is on the tile it comes down on, or between it and the next.
And a frame that the world put you five tiles on (its walk ahead of yours) drew you at the land's top there, the meadow
over the tunnel: the camera made the frame's BodyPlace before your height was moved with you (render.js trackMe)."""

import json

from test_e2e_hd_sun import hd

TOP = 6
DROP = 3                                                        # (levels down from the meadow into the stair's mouth: a fall, jump.js FALL.from)
STEPS = 6                                                       # (then a level down a step, under the meadow)


def test_walked_down_a_stair_tunnel_the_body_is_drawn_on_its_own_floor(browser, server):
    g = hd(browser, server)
    x, y = g.pos()
    g.stamp(-9, -6, ["." * 19] * 13, levels=[str(TOP) * 19] * 13)
    g.rest()
    floors = [(x + 1, TOP - DROP)] + [(x + 1 + k, TOP - DROP - k) for k in range(1, STEPS + 1)]   # (west to east: the mouth, open to the sky, then the tunnel)
    g.rpc("dev_col", tiles=[[x + 1, y]], col=[TOP - DROP])
    for sx, f in floors[1:]:
        g.rpc("dev_col", tiles=[[sx, y]], col=[f, f + 3, TOP])   # (its floor, three levels of air, the meadow's land over it)
    g.rest()
    g.js("""(() => { window.__fl = []; (function f() { const p = ents.get('agent' + myId); if (p && window.__fl) {
      const b = BodyPlace.of(p), [ax, ay, bx, by, la, lb] = Floors.between(p);
      __fl.push([+p.x.toFixed(3), +p.y.toFixed(3), la, lb, +b.z.toFixed(3), b.mode, JSON.stringify(b.jump), JSON.stringify(b.fall), +(liftOf(p)/zoom/RELIEF_STEP).toFixed(2), Leap.landedOn(p), myAt && myAt.z]); requestAnimationFrame(f); } })(); return 1; })()""")
    end = floors[-1]
    r = g.act("move_to", x=end[0], y=y, z=end[1])
    assert r and r.get("ok") and r["result"].get("status") == "done", "the way down was not walked: " + json.dumps(r)
    g.wait(f"(() => {{ const p = ents.get('agent' + myId); return Math.abs(p.x - {end[0]}) < 1e-3 && Math.abs(p.y - {y}) < 1e-3 && myAt.z === {end[1]}; }})()", timeout=8000)
    seen = g.js("(() => { const s = __fl; window.__fl = null; return s; })()")
    # every frame on the ground: the feet no higher than the higher of the two floors the body is between (a step's hop:
    # under half a level). Not the drop's own fall, in the air: on no step yet
    high = [s for s in seen if s[5] != "fall" and s[4] > max(s[2], s[3]) + .5]
    assert len(seen) > 20 and not high, f"drawn over the land ([x, y, floor a, floor b, feet, mode], {len(high)} of {len(seen)} frames): " + json.dumps(high[:40]) + "; floors: " + json.dumps(floors)
    assert not g.errors
