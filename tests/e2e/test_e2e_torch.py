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


def test_a_torch_hangs_on_a_block_you_put_as_on_a_wall(game):
    """#457: walls are blocks. A block of stone put north of you, a torch in hand pointed at it: it hangs on the
    block's face toward you, as it does on a wall."""
    game.clear_area(4)
    x, y = game.pos()
    seen = lambda: f"keys {game.actions()!r}, toast {game.toast()!r}, north top {game.js(f'topAt({x}, {y - 1})')}, mat {game.js(f'matAt({x}, {y - 1})')!r}, here {game.js(f'combAt({x}, {y})')!r} floor {game.js(f'floorAt({x}, {y})')}, torches {game.inv('torch')}"
    lv = game.js(f"floorAt({x}, {y})")
    game.give(torch=1, stone_block=1)
    game.face(0, -1)
    assert "Hang torch" not in (game.hold_item("torch"), game.actions())[1], seen()      # the land alone holds no torch
    game.hold_item("stone_block")
    game.press("e", 0)
    game.wait(f"topAt({x}, {y - 1}) === {lv + 1} && matAt({x}, {y - 1})[0] === 's' && !myAction", 8000)
    game.hold_item("torch")
    assert "Hang torch" in game.actions(), seen()
    game.press("e", 0)
    try:
        game.wait(f"combAt({x}, {y}) === '{{' && !myAction", 8000)     # (on your own tile, hung on the block north of it)
    except Exception as e:
        raise AssertionError(f"the torch is not hung: {seen()}, action {game.js('JSON.stringify(myAction || null)')}, chat {game.js('[...document.querySelectorAll(`#log div`)].slice(-3).map((d) => d.textContent)')}") from e
    assert game.inv("torch") == 0, seen()
