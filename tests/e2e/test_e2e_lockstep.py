"""The browser tests' one clock (clock.py LOCKSTEP, ticking.py): a page that drives its world's ticks never follows a world
that left it in silence. Let go (a test's end on another worker, its socket closed, another socket taking the ticks), the
world ticks on the wall's clock; the page says so, with both sides' state, and conftest.py fails its test by name (#736:
the burst test's world two ticks a page frame, a walk six tiles in one)."""

import clock
import pytest


# (frames held, the page's clock and its waits stand still: the wall's timer, a few ms a look, until `expr` holds, 4000 looks at the most)
HELD = """async (expr) => { const ok = new Function("return (" + expr + ")"); for (let i = 0; i < 4000; i++) { if (ok()) return true;
  await new Promise((r) => __wallTimeout(r, 5)); } return false; }"""


def held(g, expr):
    """Until `expr` holds on a page whose frames are held (clock.py STEP, __lockHold)."""
    assert g.page.evaluate(HELD, expr), f"never, frames held: {expr}; lost: {g.js('window.__lockLost')}; page: {g.js('__lockstepState()')}"


@pytest.mark.skipif(not clock.LOCKSTEP, reason="the page drives its world's ticks only in lockstep")
def test_a_world_let_go_under_its_page_is_said_never_followed_in_silence(game, server):
    """The worst order, forced (#747): no ask on its way when the world is let go, and a tick ahead of the page heard
    before its next ask. The world's wall clock ticks every 25 ms (pace 4), sooner than any frame of the machine's: a page
    that re-anchors on a tick ahead without asking hears another before it asks again, at 16 ms frames as at 200."""
    g = game
    g.until("!!window.__lockstepState && __lockstepState().ok && !window.__lockLost")
    g.js("window.__lockHold = true")                                                         # (the page's frames held: nothing asked from here ...)
    held(g, "__lockstepState().ok")                                                          # (... and the ask on its way answered)
    clock.set_world(server, 4)
    clock.let_go(server)                                                                     # (the world back on the wall's clock, its page still driving)
    held(g, "clock.tick > __lockstepState().asked")                                          # (a tick ahead heard, before any ask)
    g.js("window.__lockHold = false")
    try:
        g.until("(window.__lockLost || \"\").includes(\"not_driver\")")                     # (a world ahead is seen first: its refusal comes after it)
    except AssertionError as e:
        raise AssertionError(f"{e}; lost: {g.js('window.__lockLost')}; page: {g.js('__lockstepState()')}") from e
    said = g.js("window.__lockLost")
    assert "refused" in said and "not_driver" in said and "let go by force" in said, said    # who has the ticks, and how they were lost
    clock.set_world(server, clock.now)
    clock.drive(g)                                                                           # (this test's own let-go: the page drives again ...)
    g.until("__lockstepState().ok")                                                          # (... answered: every refusal before it has come, one socket in order)
    g.js("window.__lockLost = null")
    assert not g.errors


@pytest.mark.skipif(not clock.LOCKSTEP, reason="the page drives its world's ticks only in lockstep")
def test_a_world_sent_on_by_another_socket_after_the_test_s_own_dev_time_is_said(game, server):
    """The test's own dev_time (join's, before its page drives) is followed up to the tick its answer gave, and no
    further: a world sent past it by another socket (its driver still the page, nothing refused) is said, not followed in
    silence (a flag join's dev_time set, cleared only by a world ahead the page never saw, swallowed it)."""
    g = game
    g.until("!!window.__lockstepState && __lockstepState().ok")                             # (the page driving, at its world's tick)
    assert not g.js("window.__lockLost"), g.js("window.__lockLost")
    clock.tell_world(server, {"op": "dev_skip", "seconds": 5})                              # (fifty ticks on, from a socket not the test's page)
    g.until("!!window.__lockLost")
    said = g.js("window.__lockLost")
    assert "ahead of the page's ask" in said and "no dev_time or dev_skip" in said, said
    g.js("window.__lockLost = null")
    assert not g.errors
