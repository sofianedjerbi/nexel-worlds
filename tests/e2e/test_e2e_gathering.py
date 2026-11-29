"""Gathering: picking plants, chopping trees, mining, stumps, regrowth, and aiming at things with keys and mouse."""


SCREEN = "([x, y]) => { const r = cv.getBoundingClientRect(), a = HdLook.screenOf(x + .5, y + .5, topAt(x, y)); return [r.left + a[0], r.top + a[1]]; }"      # (the middle of a tile's top, as the HD look draws it)


def click_tile(game, dx, dy, shift=False):
    x, y = game.pos()
    sx, sy = game.js(SCREEN, [x + dx, y + dy])
    game.page.mouse.move(sx, sy)
    if shift:
        game.page.keyboard.down("Shift")
    game.page.mouse.click(sx, sy)
    if shift:
        game.page.keyboard.up("Shift")


def test_flowers_around_and_under_you(game):
    game.stamp(1, 1, ["f"])
    game.stamp(0, 0, ["f"])                                  # one under your feet too
    game.press("e", 500)                                 # underfoot first
    assert game.tile(0, 0) == "." and game.inv("flower") == 1
    game.press("e", 500)                                 # then the diagonal one
    assert game.tile(1, 1) == "." and game.inv("flower") == 2
    assert game.actions() == game.js("capOf('alt')") + " | Dig down"   # nothing left to pick here (the break key by hand digs down, as anywhere: the key over A since 24dae98, Q on this QWERTY, not X)


def test_space_never_stops_you(game):
    # (each step at a place, not after a time: a meadow of its own, E once the flower is in reach, X once the tree is in
    #  reach ahead, the walk read two tiles on. Slept and polled, a busy machine's walk ran 18 tiles on past the tree before
    #  X was pressed, into the world's own land, and stopped there: "(False, [])". A frame moves you a tile at the most, so
    #  at any frame's length all of it is within ten tiles of where you set out, in the meadow laid)
    game.clear_area(12)
    game.stamp(2, -1, ["f"])
    game.stamp(6, -1, ["T"])
    x0, y0 = game.pos()
    at = "ents.get('agent' + myId).x"
    game.page.keyboard.down("d")
    game.wait(f"walking !== null && {at} >= {x0 + 1}", 4000)
    game.press("e", 0)                                       # E on the flower: picked in passing
    moving = game.js("walking !== null")
    game.wait(f"combAt({x0 + 2}, {y0 - 1}) === '.'", 4000)  # (the page has it picked: the world's tick, not a poll)
    assert moving
    game.wait(f"{at} >= {x0 + 4}", 4000)                     # (the tree in reach, ahead)
    x1 = game.js(at)
    game.start_recording()
    game.page.keyboard.down("x")                             # X by the tree: chopping waits, you walk on
    game.wait(f"{at} >= {x1 + 2}", 4000)
    rec = game.recording()
    moving = game.js("walking !== null")
    game.page.keyboard.up("x")
    game.page.keyboard.up("d")
    # (never standing: frames drawn where the one before was, more than 80 ms of them, are a stop, unless the walk stood
    # LEAD[1] ahead of the world, waiting for it as it should. It was 2 tiles in the 500 ms: a runner of 100 ms frames whose
    # world came late walked 1, "29 >= 28 + 2", and the server's word was as late)
    wait, stops, i0 = game.js("LEAD[1]"), [], 0
    for i in range(1, len(rec)):
        if abs(rec[i][1] - rec[i0][1]) > 1e-6 or rec[i][3] >= wait:
            if i - i0 > 1 and rec[i][0] - rec[i0][0] > 80:
                stops.append((round(rec[i0][0]), round(rec[i][0] - rec[i0][0]), round(rec[i][3], 2)))
            i0 = i
    assert moving and not stops, (moving, stops)
    # ...and the world walked on too, to where you stopped (a chop that took the place of its walk left it behind)
    game.wait("!walking && !pred && (() => { const p = ents.get('agent' + myId); return p.e.x === Math.round(p.x); })()", 8000)
    assert game.server()["x"] == game.pos()[0] > rec[0][1] + 1 and game.inv("flower") == 1


def test_a_click_picks_on_the_move(game):
    """A click on a flower you walk past picks it, and the walk goes on. (It clicked 200 ms after the key, wherever that
    had got you: on a runner whose walk set out a frame late you were still out of reach, and the click said "Too far")"""
    game.clear_area(10)
    game.stamp(3, -1, ["f"])
    fx, fy = game.pos()[0] + 3, game.pos()[1] - 1
    game.page.keyboard.down("d")
    game.wait(f"(() => {{ const s = myPos(); return walking !== null && s && s.x >= {fx - 2}; }})()", 3000)   # (two tiles off, one across: in reach)
    # a click on the flower while walking, where the picture shows it that very frame. (Read from here and clicked from here,
    # the camera had gone on with you between the two: on a runner drawing every 117 ms, half a tile, and the click fell on
    # the grass beside it: a walk there, the key's walk stopped and nothing picked, "(0, False, '')")
    game.js(f"""new Promise((done) => requestAnimationFrame(() => {{ const [x, y] = ({SCREEN})([{fx}, {fy}]);
      for (const t of ["mousedown", "mouseup"]) cv.dispatchEvent(new MouseEvent(t, {{clientX: x, clientY: y, button: 0, bubbles: true}}));
      done(1); }}))""")
    toast = game.toast()
    game.until_world(lambda s: s["inventory"].get("flower", 0) >= 1)        # (its answer: the server's word, however late it comes)
    moving = game.js("walking !== null")
    game.page.keyboard.up("d")
    assert game.inv("flower") >= 1 and moving, (game.inv("flower"), moving, toast)   # ...picks it without stopping you


def test_chop_by_hand_and_with_an_axe(game):
    game.stamp(1, 0, ["T"])
    game.face(1, 0)
    assert "Chop tree (slow)" in game.actions()                # (a verb and a thing: "interaction sentences are wayyyy too long")
    # (by the world's ticks, not the machine's seconds: a loaded runner's second is not the game's)
    # (and the work's own ticks, as the server counted them in its answer: a ping before the press and one after the page's
    #  wait held the press's, the frame's and the answers' lag as well, and the axe's 13 ticks read as 13 on a slow runner, #511)
    game.js("(() => { window.asked = []; const act0 = act; act = async (...a) => { const r = await act0(...a); asked.push([a, r]); return r; }; })()")
    def work(n):                                         # the n-th thing asked of the server, once answered: its ticks, and all that was asked (a red reads it)
        game.until(f"asked.length >= {n}")
        asked = game.js("asked")
        return asked[n - 1][1]["result"]["ticks"], str(asked)
    game.press("x", 0)
    game.wait(f"combAt({game.pos()[0] + 1}, {game.pos()[1]}) === 't'", 8000)
    by_hand, said = work(1)
    assert game.inv("wood") == 3
    game.press("x", 0)                                   # the stump: one more wood
    game.wait(f"combAt({game.pos()[0] + 1}, {game.pos()[1]}) === '.'", 8000)
    assert game.inv("wood") == 4
    game.give(axe=1)
    game.hold_item("axe")
    game.stamp(1, 0, ["T"])
    assert "Chop tree" in game.actions() and "(slow)" not in game.actions()
    game.press("x", 0)
    game.wait(f"combAt({game.pos()[0] + 1}, {game.pos()[1]}) === 't'", 8000)
    with_axe, said = work(3)                             # (the stump was the second)
    assert with_axe < by_hand / 2, f"by hand {by_hand} ticks, with an axe {with_axe}: {said}"


def test_bushes_and_fruit_trees_stay_and_bear_again(game):
    game.stamp(1, 0, ["b"])
    game.stamp(-1, 0, ["F"])
    game.face(1, 0)
    game.press("e", 600)
    assert game.tile(1, 0) == "v" and game.inv("berries") == 2
    game.face(-1, 0)
    game.press("e", 1500)
    assert game.tile(-1, 0) == "U" and game.inv("fruit") == 3
    game.rpc("dev_skip", seconds=250)
    x, y = game.pos()
    game.settle(f"combAt({x + 1}, {y}) === 'b' && combAt({x - 1}, {y}) === 'F'", timeout=8000)   # (until the page has them back)
    assert game.tile(1, 0) == "b" and game.tile(-1, 0) == "F"


def test_clicking_a_tree_crown_means_the_tree(game):
    game.stamp(2, 1, ["T"])                                  # (within reach: a circle of two tiles and a half round you)
    x, y = game.pos()
    sx, sy = game.js(SCREEN, [x + 2, y])                     # the tile above the trunk, under the crown
    game.page.mouse.move(sx, sy)
    game.settle("$('hover').innerText.includes('Chop tree')")              # (the hint drawn: not 200 ms)
    assert "Chop tree" in game.js("$('hover').innerText")
    game.page.mouse.click(sx, sy)
    game.wait(f"combAt({x + 2}, {y + 1}) === 't'", 9000)


def test_too_far_is_too_far(game):
    game.stamp(4, 0, ["M"])
    click_tile(game, 4, 0)
    game.settle("$('toast').style.display === 'block' && $('toastt').innerText.includes('Too far')")
    game.still()
    assert "Too far" in game.toast() and game.tile(4, 0) == "M"
    assert game.pos() == (game.server()["x"], game.server()["y"])   # and nothing walked you there


def test_what_is_up_a_cliff_is_out_of_reach(game):
    """Reach is a circle round you and height is distance too (a layer is half a tile): a flower on a pillar in front
    of you, six layers up, is three tiles above you. It is not offered, and Space does nothing and says nothing (it
    said "Out of reach" in red: what your hand cannot get to is not spoken of, the picture shows the cliff); two
    layers up, you pick it. A flower two tiles off and one across is within the circle; two and two is its corner."""
    game.clear_area(8)
    game.stamp(0, -1, ["f"], levels=["6"])
    game.face(0, -1)
    game.rest()                                               # (the land and its hints drawn, at rest: not 500 ms)
    assert not any("flower" in r[1].lower() for r in game.js("availableActions()"))
    game.press("e", 400)
    assert game.tile(0, -1) == "f" and "Out of reach" not in game.js("$('toastt').textContent") and "reach" not in game.actions()
    game.stamp(0, -1, ["f"], levels=["2"]); game.rest()
    assert any("flower" in r[1].lower() for r in game.js("availableActions()"))
    game.press("e", 500)
    assert game.tile(0, -1) != "f" and game.inv("flower") == 1
    x, y = game.pos()
    assert game.js(f"[reaches({x + 2}, {y + 1}, reach('use')), reaches({x + 2}, {y + 2}, reach('use')), reaches({x + 1}, {y}, reach('use'), myZ({x}, {y}) + 5)]") == [True, False, False]
    assert not game.errors
