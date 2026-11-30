"""The land at rest is the HD look's land round you, live (#615): rest() began while the look was not live and waited for
none of it, and a test read the look's far land as it last was, round another place: the first screen's island, 8000 rows
off, far_things' meadow stamped from there down to you (8046 rows, refused): the world had not sent you yet (HdLook.wait),
and rest() took a page without you for one at rest. Here the page holds no word of you for 3 s of its own time (every
tick's word on you dropped) while you are sent 400 tiles off. rest() ends with you there, the look live, its land round
you, whatever the frames' length."""

from test_e2e_hd_sun import hd

WHERE = """(() => { const p = myPos(), b = HdLook.box; return `you ${p.x},${p.y}; the look live ${HdLook.live}, lost ${HdLook.lost}, its box ${b}, its far land ${HdLook.far}; `
  + `you hidden ${window.__hide}, the page's time ${Math.round(performance.now())}`; })()"""
# The world's word on you dropped from every tick, you gone from the page, for 3 s of the page's time (its own timer): a page
# the world has not sent you to yet
HIDE = """(() => { window.__hide = true; const t0 = onTick; onTick = (d) => { if (window.__hide) d.entities = d.entities.filter((e) => !(e.kind === 'agent' && e.id === myId)); return t0(d); };
  ents.delete('agent' + myId); setTimeout(() => { window.__hide = false; }, 3000); return 1; })()"""


def test_the_land_at_rest_is_the_look_s_own_round_you_once_it_is_live_again(browser, server):
    g = hd(browser, server)
    try:
        x, y = g.pos()
        g.js(HIDE)                                                    # (the look not live: nobody of yours on the page)
        g.rpc("dev_teleport", x=x + 400, y=y)
        g.rest()                                                      # (the test's own wait)
        p, b, live = g.js("myPos()"), g.js("HdLook.box"), g.js("HdLook.live")
        said = g.js(WHERE)                                            # (a string: pytest cuts a dict to "...")
        assert live and p["x"] == x + 400, said                       # you there, the look live again
        assert b[0] <= p["x"] <= b[2] and b[1] <= p["y"] <= b[3], said    # its land round you, not round where you were
        assert not g.errors
    finally:
        g.page.close()
