"""What you do goes to the world in the order you do it (#574). An act waits for the server to come to where you
stopped (agent.js `pred`) in a loop of timers; one asked once the wait is over went out at once, before one asked
earlier and still waiting for its next timer: the test's boat, placed then boarded, had the walk go first and the boat
put down under you, swimming on it and not in it."""

import pytest

pytestmark = pytest.mark.e2e

# acts asked while the server is still coming to where you stopped: the ops sent, in the order they left the page
ORDER = """async () => { const sent = [], send = agentWs.send; agentWs.send = function (m) { const d = JSON.parse(m); if (d.op === 'act') sent.push(d.args.text); return send.call(this, m); };
  try { pred = {...(pred || {}), until: performance.now() + 100000};
    const first = act('say', {text: 'first'}, true);     // (asked while the server is still coming to where you stopped: it waits)
    pred = null;                                          // (the server is there: the wait is over, the first's next look at it not yet come)
    const second = act('say', {text: 'second'}, true);   // (asked now: no wait of its own)
    await Promise.all([first, second]);
    return sent; } finally { agentWs.send = send; pred = null; } }"""


def test_acts_go_out_in_the_order_they_are_asked(game):
    """One thing said while the server is still coming to where you stopped (it waits), a second asked just as the
    server is there, before the first's wait has seen it: the first leaves the page first."""
    sent = game.js(ORDER)
    assert sent == ["first", "second"], f"asked first then second, sent {sent}"
