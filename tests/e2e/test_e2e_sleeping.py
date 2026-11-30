"""Sleeping (#502): a bed takes you to the morning at night, and the line over the hearts says what goes on (the owner's
pick: sleeping.js). This file has a server of its own (conftest.py `server`): you are the only player in its world, so
your lying down is "more than a half" and the night passes."""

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
