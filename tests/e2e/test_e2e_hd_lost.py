"""A land made while the GPU has taken the land's context back is the land shown when a context is given again
(#551: the land before it was, the hill laid meanwhile on the page and not in the picture, until a tile changed)."""

from test_e2e_hd_faces import brown, green
from test_e2e_hd_sun import hd

# The GPU takes the land's context back and gives no new one (window.__none) -> the lands made so far
LOSE = """() => { const x = HdView.pic.getContext('webgl2').getExtension('WEBGL_lose_context'), g0 = HTMLCanvasElement.prototype.getContext;
  window.__none = true; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return k === 'webgl2' && window.__none ? null : g0.call(this, k, ...a); };
  x.loseContext(); return HdLook.builds; }"""
WORDS = "(() => `lost ${HdLook.lost}, live ${HdLook.live}, drew ${HdLook.drew}, busy ${HdLook.busy}, lands made ${HdLook.builds}, no context given ${window.__none}`)()"


def test_a_hill_laid_while_the_context_is_lost_is_in_the_picture_when_one_is_given(browser, server):
    g = hd(browser, server)
    try:
        g.js("setOpt('clouds', 0); setOpt('rays', 0); setOpt('shimmer', 0); setOpt('shadows', 0)")
        g.hour(.3, still=True)
        g.rest()
        x, y = g.pos()
        made = g.js(LOSE)
        g.until("HdLook.lost")                                       # (the painter asked for a context and got none: the last picture stays)
        levels = ["3" * 17 if j < 10 else str(max(0, 3 - (j - 9))) * 17 for j in range(17)]   # (test_e2e_hd_faces.py hill: 3 high north of you, stepping down to the meadow)
        g.stamp(-8, -14, ["." * 17] * 17, levels=levels)
        g.until(f"HdLook.builds > {made} && !HdLook.busy")          # (the hill's land made, no context to send it to)
        assert g.js("HdLook.lost"), g.js(WORDS)                      # (still none: the land was made without one)
        g.js("(() => { window.__none = false; return 1; })()")       # the GPU gives a context again (asked for once a second)
        g.until("!HdLook.lost && HdLook.drew")
        g.rest()
        (top, front, riser), said = g.snap([[x + .5, y - 5.5, 3], [x + .5, y - 4, 2.5], [x + .5, y - 3, 1.5]])   # (with the state the picture was drawn from: waits.py snap)
        seen = f"top {top}, front {front}, riser {riser}; {said}; {g.js(WORDS)}"      # (a string: pytest cuts a dict to "...")
        assert green(top), seen                                      # the hill's top: its grass
        assert brown(front) and brown(riser), seen                   # its edge and its step: earth (the flat meadow has grass or the sky there)
    finally:
        g.page.close()
