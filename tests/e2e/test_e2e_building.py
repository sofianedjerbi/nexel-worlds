"""Building: crafting with the keyboard, placing things in front of you, structures, farming, containers."""


def craft_with_keys(game, recipe):
    """Open crafting (C), find the recipe (each kind in turn, down its names page after page), Enter."""
    game.press("c", 400)
    for _ in range(8):
        seen = set()
        while game.js("craftFocus") != recipe and game.js("craftFocus") not in seen:
            seen.add(game.js("craftFocus"))
            game.press("ArrowDown", 60)
        if game.js("craftFocus") == recipe:
            break
        game.press("e", 100)
    assert game.js("craftFocus") == recipe
    game.press("Enter", 1200)
    game.press("Escape", 200)


def test_craft_and_place_a_workbench_by_keyboard(game):
    game.give(wood=4)
    craft_with_keys(game, "workbench")
    assert game.inv("workbench") == 1 and game.inv("wood") == 0
    game.hold_item("workbench")
    game.face(0, -1)
    assert "Place workbench" in game.actions()
    assert game.js("aimedTile().it.ghost") == "workbench"    # the ghost shows where it goes
    game.press("e", 800)
    assert game.tile(0, -1) == "&"


def test_cant_place_on_things_and_says_why(game):
    game.give(fence=2)
    game.stamp(1, 0, ["t"])                                  # a stump in the way
    game.hold_item("fence")
    game.face(1, 0)
    assert "Can't place fence here" in game.actions()
    game.press("e", 300)
    assert "Can't place" in game.toast() and game.tile(1, 0) == "t"
    game.spawn("chicken", 0, -1, still=10 ** 6)
    game.face(0, -1)
    game.until("[...ents.values()].some((p) => p.e && p.e.kind === 'chicken')"); game.frames(2)   # (the chicken on the page; the hints are said again every frame, render.js)
    assert "Something is in the way" in game.actions()


def test_structures_grow_away_from_you_and_come_down_whole(game):
    game.give(well=1, pickaxe=1)
    game.hold_item("well")
    game.face(0, 1)                                          # facing south: the well goes south, not onto you
    game.press("e", 1200)
    tiles = [game.tile(dx, dy) for dy in (1, 2) for dx in (0, 1)]
    assert sorted(tiles) == ["Y", "Z", "Z", "Z"]
    game.hold_item("pickaxe")
    game.face(0, 1)
    game.press("x", 0)                                       # X: take it down
    game.wait(f"combAt({game.pos()[0]}, {game.pos()[1] + 2}) === '.'", 8000)
    assert all(game.tile(dx, dy) == "." for dy in (1, 2) for dx in (0, 1)) and game.inv("well") == 1


def test_farming_hoe_seed_water_harvest(game):
    game.give(hoe=1, seed=1, watering_can=1)
    game.face(1, 0)
    game.hold_item("hoe")
    assert "Till soil" in game.actions()
    game.press("e", 1200)
    assert game.tile(1, 0) == "o"
    game.hold_item("seed")
    game.press("e", 800)
    assert game.tile(1, 0) == ";"
    game.stamp(0, 2, ["^"])                                  # (a fire by it: a crop waits out an unlit night, #507; by a fire it grows whatever the hour)
    game.hold_item("watering_can")
    x, y = game.pos()
    for grown in ('"', "w"):                                 # a stage is a day's light, half of it watered (455 s: with the timers' 2 s): a crop, then ripe
        game.press("e", 1500)
        assert game.js(f"gndAt({x + 1}, {y})") == "u"       # watered soil
        was = game.tile(1, 0)
        game.rpc("dev_skip", seconds=455)
        game.until(f"combAt({x + 1}, {y}) !== {was!r}")      # (grown, as the tick after the skip brings it)
        assert game.tile(1, 0) == grown, f"{grown}: the tile is {game.tile(1, 0)}, its soil {game.js(f'gndAt({x + 1}, {y})')}"
    game.press("0", 200)                                     # empty hands: harvest
    game.press("e", 1000)
    assert game.tile(1, 0) == "o" and game.inv("seed") >= 2


def test_a_seed_grows_its_own_crop_on_the_screen_too(game):
    """#507: what is planted is what grows, whatever the tile (a tile used to choose). The page is told the crop
    after the tile: it draws the sprout as that crop and says its name."""
    x, y = game.pos()
    tile = game.js(f"cropSpecies({x + 1}, {y})")                          # (what this tile grew before seeds had a kind)
    kind = "pumpkin" if tile != "pumpkin" else "carrot"
    game.give(hoe=1, **{kind + "_seed": 1})
    game.face(1, 0)
    game.hold_item("hoe")
    game.press("e", 1200)
    game.until(f"gndAt({x + 1}, {y}) === 'o'")
    game.hold_item(kind + "_seed")
    assert f"Plant {kind} seed" in game.actions(), game.actions()
    game.press("e", 800)
    game.until(f"combAt({x + 1}, {y}) === ';' && cropAt.get('{x + 1},{y}') === '{kind}'")   # (the tile, then the tick that names its crop)
    game.press("0", 200)                                                    # (empty hands)
    said = game.js(f"JSON.stringify([cropSpecies({x + 1}, {y}), intent(facingTile(), false).text, intent(facingTile(), true).text, [...cropAt]])")
    assert f'"{kind}"' in said and f"Uproot {kind} sprout" in said, f"tile's own crop {tile}, planted {kind}: {said}"
    had = game.inv(kind + "_seed")                                          # (the hoe may have turned one up in the grass)
    game.press("e" if "Uproot" in game.js("intent(facingTile(), false).text") else "x", 1000)
    game.until(f"combAt({x + 1}, {y}) === 'o' && !cropAt.has('{x + 1},{y}')")
    assert game.inv(kind + "_seed") == had + 1, f"had {had}: {game.server()['inventory']}"       # (its own seed back)


def test_tilling_needs_a_hoe(game):
    """Without a hoe nothing is tilled; and X does not answer "Needs a hoe" in red: X digs the tile down, by hand too."""
    x, y = game.pos()
    game.face(1, 0)
    assert "hoe" not in game.js("intent(facingTile(), true).text")           # (asked of that tile alone: tilling is E's, with a hoe)
    assert game.js("facingNow(true).it.text") == "Dig down"
    game.press("x", 100)
    game.wait(f"topAt({x + 1}, {y}) === -1 && !myAction", 20000)
    assert game.tile(1, 0) == "." and "hoe" not in game.toast()


def test_paths_and_planks(game):
    game.give(path=1, plank=1)
    game.hold_item("path")
    game.face(1, 0)
    game.press("e", 700)
    x, y = game.pos()
    assert game.js(f"gndAt({x + 1}, {y})") == "_"
    game.hold_item("plank")
    game.face(-1, 0)
    game.press("e", 700)
    assert game.js(f"gndAt({x - 1}, {y})") == "n"


def test_chest_store_and_take(game):
    game.give(chest=1, stone=5)
    game.hold_item("chest")
    game.face(1, 0)
    game.press("e", 800)
    game.hold_item("stone")
    assert "Store in chest" in game.actions()
    game.press("e", 800)
    assert game.inv("stone") == 0
    game.press("0", 200)
    game.press("e", 800)                                 # empty hands: open (take out)
    assert game.inv("stone") == 5


def test_a_wall_goes_by_a_dug_pit_as_a_block_does(game):
    """The owner, 2026-11-28 (#439): holding a wall by a pit dug in flat land, E said "Nothing stays on the edge of a
    hill" and placed nothing, where a block went. A pit makes the 8 tiles round it rims (lower ground beside them),
    and nothing placed by hand stayed on a rim. What you place by hand goes wherever a block goes."""
    x, y = game.pos()
    lv = game.js(f"floorAt({x}, {y})")
    low = "abcdefghijkl"[-lv] if lv <= 0 else str(lv - 1)
    here = "abcdefghijkl"[-lv - 1] if lv < 0 else str(lv)
    game.stamp(0, 0, ["..."], levels=[here + here + low])          # flat land, and a pit a level down two tiles east
    game.settle(f"floorAt({x + 2}, {y}) === {lv - 1} && rimAt({x + 1}, {y})")
    game.give(fence=1)                                             # (a fence: there is no wall piece, #457)
    game.hold_item("fence")
    game.face(1, 0)
    said = game.actions()
    assert "Nothing stays" not in said and "Place" in said, f"by the pit, a wall in hand, the keys say: {said!r}"
    game.press("e")
    game.settle(f"combAt({x + 1}, {y}) === CHAR.fence")
    state = f"at ({x + 1}, {y}): {game.js(f'combAt({x + 1}, {y})')!r}, fences left {game.inv('fence')}, toast {game.toast()!r}, keys {game.actions()!r}"
    assert game.js(f"combAt({x + 1}, {y}) === CHAR.fence") and game.inv("fence") == 0, state
