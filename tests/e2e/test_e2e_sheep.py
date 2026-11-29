"""The sheep on the page (#414): E shears it, the wool is in your pack, and it goes about bare (its other sheet)
until its fleece is back."""

from waits import QUIET

# The sheep this test put beside you, by its id (window.sheepId: what spawn answered), not the first sheep the page holds: a wild herd in what the screen
# is told of comes before it in ents, and is never shorn (#518: the wait read 1000001 at (23, 24) while 1000003, beside you, had given its wool)
SHEEP = "ents.get('sheep' + window.sheepId)"
# What a red reads (as a string: pytest cuts a dict): what E offers and what it asked of the server with the answers, the
# sheep, you, your wool, and each part of QUIET by its name (the animations still running: whose, and which)
ASKED = "(() => { window.asked = []; const act0 = act; act = async (...a) => { const r = await act0(...a); asked.push([a, r]); return r; }; })()"
STATE = f"""(() => {{ const s = {SHEEP}, p = ents.get('agent' + myId), q = (f) => {{ try {{ return f(); }} catch (x) {{ return 'x: ' + x; }} }};
  return JSON.stringify({{offered: $('prompts').innerText, asked: window.asked, sheep: s && {{e: s.e, x: s.x, y: s.y}}, sheepId: window.sheepId, sheeps: [...ents].filter(([, p]) => p.e && p.e.kind === 'sheep').map(([k, p]) => [k, p.x, p.y, p.e.shorn]), me: myPos(), body: p && [p.x, p.y, p.tx, p.ty],
    wool: meObs.self.inventory.wool, hand: meObs.self.hand, pending: q(() => Object.keys(pending)), busy: q(() => busy), pendingAct: q(() => pendingAct), myAction: q(() => myAction),
    progress: q(() => progress), pred: q(() => pred), walking: q(() => walking), refreshing: q(() => refreshing),
    animations: document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.getComputedTiming().iterations !== Infinity)
      .map((a) => [a.animationName || a.transitionProperty || a.constructor.name, a.effect.target && (a.effect.target.id || a.effect.target.className)])}}); }})()"""


def test_a_sheep_is_shorn_with_e_and_drawn_bare(game):
    sheep = game.spawn("sheep", 1, 0, still=600)
    assert sheep is not None, "no sheep spawned"
    game.js(f"window.sheepId = {sheep}")
    game.hold_item(None)
    game.face(1, 0)
    game.until(f"IMG.sheep && IMG.sheep_shorn && !{SHEEP}.e.shorn && $('prompts').innerText.includes('Shear sheep')")
    game.js(ASKED)
    game.page.keyboard.press("e")
    try:
        game.until(f"meObs.self.inventory.wool === 2 && {SHEEP}.e.shorn === true && ({QUIET})()")     # (the server answered, and the page has the bare sheep)
    except AssertionError as e:
        raise AssertionError(f"{e}\n{game.js(STATE)}") from None
    state = str(game.js(f"({{e: {SHEEP}.e, said: $('prompts').innerText, wool: meObs.self.inventory.wool}})"))
    assert game.inv("wool") == 2 and sheep, state
    game.face(1, 0)
    game.until("!$('prompts').innerText.includes('Shear sheep')")                                # (nothing to shear: the key is offered no more)
    assert "Shear sheep" not in game.actions(), game.actions()
