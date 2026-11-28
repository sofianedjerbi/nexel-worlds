"""The torch you place (#431): pointed at a wall with a torch in hand, it hangs on that wall's face toward you, its
picture lifted up the wall, and at night it is lit and a lamp like the campfire."""


def test_a_torch_hangs_on_the_wall_you_face_and_is_lit_at_night(game):
    game.give(torch=1)
    game.stamp(0, -1, ["W"])
    game.hold_item("torch")
    game.face(0, -1)
    assert "Hang torch" in game.actions(), game.actions()
    x, y = game.pos()
    game.press("e", 0)
    game.wait(f"combAt({x}, {y}) === '{{' && !myAction", 8000)     # (on your own tile, hung on the wall north of it)
    assert game.inv("torch") == 0
    drawn = f"(() => {{ const s = objectSprite('{{', {x}, {y}, 0); return s && [s[0].id, s[4], s[5], s[6]]; }})()"
    assert game.js(drawn) == ["torch_n", 22, 0, -18], game.js(drawn)   # (its plank 6 px up the wall's face: sprites.js TORCH_AT)
    game.rpc("dev_time", phase=.92)
    game.wait("Light.now().lamps", 8000)
    assert game.js(drawn)[0] in ("torch_n_lit0", "torch_n_lit1"), game.js(drawn)
    assert game.js("Light.lamp('{')") == 2 == game.js("Light.lamp('^')")
