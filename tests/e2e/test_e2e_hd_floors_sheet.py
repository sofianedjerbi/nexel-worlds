"""The floors under the blocks the circle opens ask for their paints with the land's own: on a sheet with too few free places for them the
land is made again, narrower, and no frame is drawn from a paint that is not there (#729, #731)."""

from test_e2e_hd_trench import SHOWN, hd, stair


def test_a_sheet_too_small_for_the_floors_makes_the_land_again_and_draws_no_lost_paint(browser, server):
    """A sheet of 768 px (2304 paints) holds the land of the stair but not the floors under the circle's blocks on top of it. The floors were
    made after the check that the paints ran out: one of them emptied the sheet being made, nobody read it, and the land was shown with faces
    naming emptied places (47908 raw px in a frame, spills 134, on the stair's walk of the run that proved it; 57184 and 96 on another). Made before the check, the land is made again
    narrower and the walk reads 10 raw px at the most. The walk is done when you are there (the game's own tile), every frame read; it holds
    at 16 ms and at 200 ms a frame: what is counted is what a frame draws, not how many frames there are."""
    g = hd(browser, server, sheet=768)
    assert g.js("VoxStyleGLSL.AW") == 768
    g.rpc("dev_time", phase=.3)
    x, y = stair(g)
    g.js("(() => { window.__raw = 0; window.__n = 0; window.__on = true; const f = () => { __raw = Math.max(__raw, HdLook.raw()); __n++; if (__on) requestAnimationFrame(f); }; requestAnimationFrame(f); })()")
    g.page.keyboard.down("ArrowRight")
    g.wait(f"myPos().x >= {x + 12}", timeout=20000)
    g.page.keyboard.up("ArrowRight")
    g.wait(SHOWN, timeout=8000)
    n, raw = g.js("(() => { __on = false; return [__n, __raw]; })()")
    assert n > 30 and raw < 16, (n, raw, str(g.js("HdLook.work")))
    assert not g.errors


# a paint of a place: one opaque px where the mean reads it (the 8th of the 8th row of its place)
PAINT = "(px, at, w) => { px[at + 7 * w + 7] = 0xFFE04020; }"


def test_a_floor_hidden_under_a_block_does_not_move_the_mean_colour_of_the_lost_paint(browser, server):
    """The lost paint is drawn in K.mean, a running mean each new paint moves 3 % towards its middle px: the colour of the land you see.
    The floors under the circle's blocks are paints of rock and earth made last in each land, and moved it to tan ([224,200,160] on the
    trench's colour check, main [196,217,117]). A floor's key ends mfl: its paint is counted (floors), it does not move the mean; any
    other paint does. Asked outside a land's making, so the same at any frame rhythm: no frame is waited on."""
    g = hd(browser, server)
    x, y = stair(g)
    g.page.keyboard.down("ArrowRight")
    g.wait(f"myPos().x >= {x + 12}", timeout=20000)                                     # (down the stair: under the land, the circle has floors under its blocks)
    g.page.keyboard.up("ArrowRight")
    g.wait(SHOWN, timeout=8000)
    assert g.js("HdLook.paints.floors") > 0, g.js("HdLook.paints.floors")                  # (the floors under the circle's blocks are made on the stair)
    ask = lambda key: g.js(f"(() => {{ const a = HdLook.paints.mean, f = HdLook.paints.floors; HdLook.paints.slot({key!r}, {PAINT}); const b = HdLook.paints; return [a, b.mean, f, b.floors]; }})()")
    before, after, f0, f1 = ask("9001,9001,0mfl")
    assert after == before and f1 == f0 + 1, ("a floor's paint moved the mean", before, after, f0, f1)
    before, after, f0, f1 = ask("9002,9002,0m")
    assert after != before and f1 == f0, ("a paint of the land you see did not move the mean", before, after, f0, f1)
    assert not g.errors
