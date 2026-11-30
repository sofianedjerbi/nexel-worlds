"""Sleeping (#502): a bed takes you to the morning at night, and the line over the hearts says what goes on (the owner's
pick: sleeping.js). This file has a server of its own (conftest.py `server`): you are the only player in its world, so
your lying down is "more than a half" and the night passes."""

import pytest

# every line said over the bar from here on, in order (overBar: ui.js), kept on the page
SAID = "(() => { window.__said = []; const real = overBar; overBar = (html, cls, ms) => { __said.push(html); real(html, cls, ms); }; return 1; })()"
STATE = "JSON.stringify({said: window.__said, night: clock.night, phase: clock.phase, action: myAction, spawn: meObs.self.spawn, bar: $('heldname').textContent})"


def lie_down(game):
    assert "Sleep" in game.actions(), f"no Sleep at the bed: {game.actions()!r}; {game.js(STATE)}"
    game.press("e", 0)


def test_a_bed_says_no_by_day_and_takes_you_to_the_morning_at_night(game):
    game.clear_area(4)
    game.give(bed=1)
    x, y = game.pos()
    game.hold_item("bed")
    game.face(1, 0)
    game.press("e", 800)
    game.until(f"!!BED_FACE[combAt({x + 1}, {y})]")                  # (the server's word, drawn: however late)
    game.press("0", 100)
    game.face(1, 0)
    game.js(SAID)

    lie_down(game)                                                    # by day: the bed is yours, and you are told why you are up
    game.until("__said.includes('You can only sleep at night') && !myAction")
    s = game.until_world(lambda s: (s["spawn"] or [])[:2] == [x + 1, y])
    assert (s["spawn"] or [])[:2] == [x + 1, y] and game.js("__said.includes('You can only sleep at night') && !clock.night"), f"by day: spawn {s['spawn']}; {game.js(STATE)}"

    game.rpc("dev_time", phase=.8)
    game.until("clock.night && !myAction")
    assert game.js("clock.night"), f"no night came: {game.js(STATE)}"
    game.js("__said.length = 0")
    lie_down(game)                                                    # at night, alone: asleep, the night passes, morning
    game.until("__said.includes('Morning. You slept the night') && !clock.night && !myAction")
    said = game.js("__said")
    want = ["You fall asleep...", "The night passes", "Morning. You slept the night"]
    assert [t for t in said if t in want] == want and not game.js("clock.night"), f"the night: {game.js(STATE)}"
    assert game.js("$('heldname').textContent") == "Morning. You slept the night", game.js(STATE)

    # someone else's lying down, as the world tells it: its count, and their name in bold
    game.js("sleepSaid({type: 'sleep', what: 'down', name: 'doben00', asleep: 1, players: 3, needed: 2})")
    assert game.js("$('heldname').innerHTML") == "<b>doben00</b> is asleep (1 of 3, 2 needed)", game.js(STATE)
    assert not game.errors


# Your lying down, answered "slept" by a stand-in for the server, and the world's "the night passes": the event before
# the answer (`first`), or after it. What is said, and the line left over the hearts.
MORNING = """async (first) => { window.__said.length = 0; const real = act; let answer; act = () => new Promise((ok) => { answer = ok; });
  const done = sleepIn('E'); if (first) sleepSaid({type: 'sleep', what: 'passed'});
  answer({ok: true, result: {slept: true}}); await done; act = real;
  if (!first) sleepSaid({type: 'sleep', what: 'passed'});
  return [window.__said, $('heldname').textContent]; }"""


@pytest.mark.parametrize("first", [True, False])
def test_the_morning_s_line_is_the_last_whichever_of_the_night_s_event_and_your_answer_comes_first(game, first):
    """The night's passing is the world's event, your morning the answer to your lying down: two ways, either first
    (#560: the answer first, you woke under "The night passes")."""
    game.js(SAID)
    said, bar = game.js(MORNING, first)
    assert said == ["The night passes", "Morning. You slept the night"] and bar == "Morning. You slept the night", f"the event first: {first}; said {said}; over the hearts: {bar}"
    assert not game.errors
