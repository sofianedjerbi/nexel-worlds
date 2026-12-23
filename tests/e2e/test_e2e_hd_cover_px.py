"""Behind a tree, a rock or a creature you are simply covered: no outline, no checker (#729)."""
import pytest
from test_e2e_hd_behind import calm, tidy
from test_e2e_hd_sun import hd

# what a mode leaves out of the picture (HdLook.omit): "all" nothing, "nocat" you, "bare" you and what stands (a thing's sprite has a tx: its tile)
OMIT = {"all": "null", "nocat": "(s) => !!s.top", "bare": "(s) => !!s.top || s.tx !== undefined"}
# the screen as the game shows it (px of the game's canvas over the world's), kept by mode; compared in the page, never sent out
SHOT = "(m) => { const d = HdView.read(0, 0, document.getElementById('c').width, document.getElementById('c').height).data, o = new Int32Array(d.length / 4); for (let i = 0; i < o.length; i++) o[i] = d[i * 4] << 16 | d[i * 4 + 1] << 8 | d[i * 4 + 2]; (window.__s = window.__s || {})[m] = o; return o.length; }"
# the px the thing draws over the land (you not there), and of them those where you change the picture by more than the hour's light does (90 in all three channels)
COUNT = "(() => { const far = (p, q) => Math.abs((p >> 16) - (q >> 16)) + Math.abs((p >> 8 & 255) - (q >> 8 & 255)) + Math.abs((p & 255) - (q & 255)) > 90, a = __s.all, n = __s.nocat, b = __s.bare; let covers = 0, shown = 0; for (let i = 0; i < a.length; i++) if (n[i] !== b[i]) { covers++; if (far(a[i], n[i])) shown++; } return [covers, shown]; })()"


def shot(g, mode):
    g.js(f"(() => {{ HdLook.omit = {OMIT[mode]}; return 1; }})()")  # (a function is called by evaluate: wrapped)
    g.frames(3)
    g.until("!HdLook.busy")
    g.js(SHOT, mode)


@pytest.mark.parametrize("name, glyph", [("tree", "T"), ("rock", "M"), ("cow", None), ("chicken", None)])
def test_you_behind_a_thing_that_stands_are_covered_as_if_not_drawn(browser, server, name, glyph):
    """Where a thing south of you covers you (the px it draws over the land, seen with you left out), the screen shows
    the thing: the same px as with you not drawn, within the 6 % the leaves' and the creatures' own idle moves change
    from one frame to the next. (It showed you through it one px in two: HdLevel.covered, hid 1, and the sprite's
    own hole round you: a fifth of the px.) A state read, not a time: the same picture at 16 ms as at 200 ms frames.
    A bush is not here: its leaves move from frame to frame."""
    g = hd(browser, server)
    calm(g)
    g.js("setOpt('shadows', 0)")      # (a shadow is not a thing's cover: it lies on the land, yours too)
    x, y = g.pos()
    g.stamp(-4, -4, ["." * 9] * 9)
    if glyph:
        g.stamp(0, 1, [glyph])
    else:
        g.spawn(name, 0, 1, still=100000)
    g.rest(); g.frames(3)
    for mode in OMIT:
        shot(g, mode)
    covers, shown = g.js(COUNT)
    g.js("(() => { HdLook.omit = null; return 1; })()")
    tidy(g, x, y)
    assert covers > 1000 and shown * 16 < covers, f"{name}: {covers} px covered by it, {shown} of them show you through"
