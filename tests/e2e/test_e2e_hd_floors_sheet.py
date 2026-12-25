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
