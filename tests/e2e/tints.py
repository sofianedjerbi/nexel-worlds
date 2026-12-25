"""A body's tint is its name's hash (sprites.js agentTint, ten tints). A test that asks catSeen for a share of your px (the px within 60 of the screen's colour) reads a colour: a body whose
tint is near the land behind it reads as hidden when it is not (#731: the grass's own #b8e0a0 behind a tree, and north of a one-block step, where the step's grass top covers your legs: the legs read .27 to .32 shown, 3 runs of 3 with that tint and none with the far ones). Such a test joins with a tint chosen and asserted."""
from test_e2e_hd_sun import hd

FAR_TINTS = ("#f4b6b6", "#d3b6ef", "#f3b7d6")   # a pink, a lilac, a rose: far from the meadow's green, the tree's and a step's grass top


def hd_tinted(browser, server, tints=FAR_TINTS):
    """The game of a body whose tint is one of `tints`: joins again (closing the page) till the name hashes to one, up to 12 times; the tint is asserted before the caller reads a px."""
    tint = None
    for _ in range(12):                                                  # (a name is a tint by its hash: 3 in 10 of the far ones, so the first or the next)
        g = hd(browser, server)
        tint = g.js(f"agentTint({g.name!r})")
        if tint in tints:
            break
        g.page.close()
    assert tint in tints, tint
    return g
