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


@pytest.mark.skipif(not clock.LOCKSTEP, reason="the page drives its world's ticks only in lockstep")
def test_a_world_sent_on_by_another_socket_after_the_test_s_own_dev_time_is_said(game, server):
    """The test's own dev_time (join's, and one more here) is followed up to the tick its answer gave, and no further: a
    world sent past it by another socket (its driver still the page, nothing refused) is said, not followed in silence
    (a flag set by a dev op, cleared only by the next world ahead, swallowed it)."""
    g = game
    t = g.rpc("dev_time", phase=.3)["tick"]
    g.until(f"__lockstepState().ok && clock.tick >= {t}")                                   # (the page at the tick the test sent the world to)
    assert not g.js("window.__lockLost"), g.js("window.__lockLost")
    clock.tell_world(server, {"op": "dev_skip", "seconds": 5})                              # (fifty ticks on, from a socket not the test's page)
    g.until("!!window.__lockLost")
    said = g.js("window.__lockLost")
    assert "ahead of the page's ask" in said and "no dev_time or dev_skip" in said, said
    g.js("window.__lockLost = null")
    assert not g.errors
