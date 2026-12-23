"""The browser tests' one clock (clock.py LOCKSTEP, ticking.py): a page that drives its world's ticks never follows a world
that left it in silence. Let go (a test's end on another worker, its socket closed, another socket taking the ticks), the
world ticks on the wall's clock; the page says so, with both sides' state, and conftest.py fails its test by name (#736:
the burst test's world two ticks a page frame, a walk six tiles in one)."""

import clock
import pytest


@pytest.mark.skipif(not clock.LOCKSTEP, reason="the page drives its world's ticks only in lockstep")
def test_a_world_let_go_under_its_page_is_said_never_followed_in_silence(game, server):
    g = game
    assert g.js("!!window.__lockstepState && !window.__lockLost"), g.js("window.__lockstepState ? __lockstepState() : null")
    clock.let_go(server)                                                                     # (the world back on the wall's clock, its page still asking)
    g.until("(window.__lockLost || \"\").includes(\"not_driver\")")                         # (a world ahead may be seen first: its refusal comes after it)
    said = g.js("window.__lockLost")
    assert "refused" in said and "not_driver" in said and "let go by force" in said, said    # who has the ticks, and how they were lost
    clock.drive(g)                                                                           # (this test's own let-go: the page drives again ...)
    g.until("__lockstepState().ok")                                                          # (... answered: every refusal before it has come, one socket in order)
    g.js("window.__lockLost = null")
    assert not g.errors
