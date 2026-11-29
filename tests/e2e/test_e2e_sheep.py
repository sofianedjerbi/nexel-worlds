"""The sheep on the page (#414): E shears it, the wool is in your pack, and it goes about bare (its other sheet)
until its fleece is back."""

from waits import QUIET

SHEEP = "[...ents.values()].find((p) => p.e && p.e.kind === 'sheep')"


def test_a_sheep_is_shorn_with_e_and_drawn_bare(game):
    sheep = game.spawn("sheep", 1, 0, still=600)
    game.hold_item(None)
    game.face(1, 0)
    game.until(f"IMG.sheep && IMG.sheep_shorn && !{SHEEP}.e.shorn && $('prompts').innerText.includes('Shear sheep')")
    game.page.keyboard.press("e")
    game.until(f"meObs.self.inventory.wool === 2 && {SHEEP}.e.shorn === true && ({QUIET})()")     # (the server answered, and the page has the bare sheep)
    state = str(game.js(f"({{e: {SHEEP}.e, said: $('prompts').innerText, wool: meObs.self.inventory.wool}})"))
    assert game.inv("wool") == 2 and sheep, state
    game.face(1, 0)
    game.until("!$('prompts').innerText.includes('Shear sheep')")                                # (nothing to shear: the key is offered no more)
    assert "Shear sheep" not in game.actions(), game.actions()
