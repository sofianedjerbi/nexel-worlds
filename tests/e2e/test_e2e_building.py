"""Building: crafting with the keyboard, placing things in front of you, structures, farming, containers."""
import json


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


def chest_state(game):
    """All a chest's window read, as words (a red says it whole)."""
    return game.js("""JSON.stringify({open: isOpen('chest'), tile: chestTile, chest: chestItems, at: chestAt, busy: chestBusy, moved: chestMoved,
      inv: meObs.self.inventory, says: $('chestsays').textContent, toast: $('toastt').textContent, cells: [...document.querySelectorAll('#chestin .cell span, #chestpack .cell span')].map((c) => c.textContent)})""")


def chest_is(game, **items):
    """Until the window shows exactly these in the chest, its last action answered."""
    game.until(f"isOpen('chest') && !chestBusy && JSON.stringify(Object.entries(chestItems).sort()) === JSON.stringify({json.dumps(sorted([k, v] for k, v in items.items()))})")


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
    game.press("e", 200)                                 # empty hands: its window opens (#503: it took everything out, in a line of words)
    chest_is(game, stone=5)
    assert game.inv("stone") == 0, chest_state(game)     # (opening takes nothing)
    game.press("e", 200)                                 # E on the lit cell: the stack comes out
    chest_is(game)
    assert game.inv("stone") == 5, chest_state(game)


def works_state(game):
    """All a furnace's window read, as words (a red says it whole)."""
    return game.js("""JSON.stringify({open: isOpen('chest'), tile: worksTile, works, at: worksAt, busy: worksBusy, block: worksTile && combAt(worksTile.x, worksTile.y),
      inv: meObs.self.inventory, says: $('chestsays').textContent, title: $('chesttitle').textContent, toast: $('toastt').textContent, chestin: $('chestin').style.display})""")


def test_a_furnaces_window_smelts_over_time_and_says_what_a_click_does(game):
    """#506: a furnace's window: ore in, coal under it, the ingot out a few seconds of the world later, and the line
    under the cells says what a click does. Every step waits for the window's own state (the server's word of the
    furnace, at each change), never for time: the smelting is the world's, whatever a frame lasts."""
    game.stamp(1, 0, ["8"])
    game.face(1, 0)
    game.press("0", 200)
    game.give(copper_ore=2, coal=1, egg=1)
    game.until("!busy && meObs.self.inventory.copper_ore === 2 && meObs.self.inventory.egg === 1")
    assert "Smelt" in game.actions(), game.actions()
    game.press("e", 200)
    game.until("isOpen('chest') && !!works && works.kind === 'furnace'")
    said = works_state(game)
    assert '"title":"Furnace"' in said and '"chestin":"none"' in said, said
    at = "worksAt = {{zone: 'pack', i: chestPack().indexOf('{}')}}, chestDraw()"
    game.js(at.format("egg"))
    assert "A furnace does not take it." in works_state(game), works_state(game)
    game.js(at.format("copper_ore"))
    assert "Copper ore, 2. " in works_state(game) and "put them in to smelt." in works_state(game), works_state(game)
    game.press("x", 200)                                 # half of the ore: one of two
    game.until("!worksBusy && works.in.copper_ore === 1 && meObs.self.inventory.copper_ore === 1")
    game.js(at.format("coal"))
    assert "put it under to burn. A piece smelts 4." in works_state(game), works_state(game)
    game.press("e", 200)                                 # the coal: lit at once, the ore being there
    game.until("!worksBusy && !(meObs.self.inventory.coal > 0)")
    game.until("works.out.copper_ingot === 1 && works.left === null", 3000)      # (the world's seconds: its word when it is made)
    said = works_state(game)
    assert '"burn":3' in said and '"in":{}' in said and '"block":"8"' in said, said     # one of the coal's four used; cold again
    game.js("worksAt = {zone: 'pack', i: 0}, chestDraw()")
    for key, i in (("ArrowUp", 1), ("ArrowUp", 0), ("ArrowRight", 2)):     # off your first row: what burns, what goes in, what is made
        game.press(key, 200)
        game.until(f"worksAt.zone === 'works' && worksAt.i === {i}")
    assert "Copper ingot. " in works_state(game) and "take it out." in works_state(game), works_state(game)
    game.press("e", 200)
    game.until("!worksBusy && meObs.self.inventory.copper_ingot === 1 && !works.out.copper_ingot")
    game.press("Escape", 200)
    game.until("!isOpen('chest')")
    said = works_state(game)
    assert '"tile":null' in said and '"chestin":""' in said, said      # (the chest's window is a chest's again)


def test_a_chests_window_moves_stacks_both_ways_and_says_what_changed(game):
    """#503: the chest's things over yours; a click (E) moves the stack across, a right-click (X) half of it, "take
    all" and "put alike" do as they say, the line under the cells says what a click does, and closing says what
    changed, all in all. Every step waits for the window's own state (the server answered and it is drawn), never
    for time."""
    x, y = game.pos()
    game.stamp(1, 0, ["C"])
    game.face(1, 0)
    game.press("0", 200)
    game.give(wood=7, coal=3, egg=1)
    for item, n in (("wood", 4), ("coal", 3)):          # into it, as the server's own hand
        assert game.js("(a) => rpc('act', a)", {"tool": "store", "args": {"x": x + 1, "y": y, "item": item, "n": n}})["ok"]
    game.until("!busy && (meObs.self.inventory.coal || 0) === 0 && meObs.self.inventory.wood === 3")
    game.press("e", 200)
    chest_is(game, wood=4, coal=3)
    said = chest_state(game)
    assert '"zone":"chest","i":0' in said and "Wood, 4. " in said and "take them out" in said and "take 2." in said, said
    game.press("x", 200)                                 # half of the wood: 2 of 4
    chest_is(game, wood=2, coal=3)
    assert game.inv("wood") == 5, chest_state(game)
    game.press("ArrowDown", 200)                         # off the chest's last row: onto your pack
    game.until("chestAt.zone === 'pack'")
    game.js("chestAt = {zone: 'pack', i: chestPack().indexOf('egg')}, chestDraw()")
    assert "Egg. " in chest_state(game) and "put it in" in chest_state(game), chest_state(game)
    game.page.click("#chestpack .cell.cur")              # a click: the egg goes in
    chest_is(game, wood=2, coal=3, egg=1)
    assert game.inv("egg") == 0, chest_state(game)
    game.page.click("#chestalike")                       # every kind of yours the chest holds: the wood, and only it
    chest_is(game, wood=7, coal=3, egg=1)
    assert game.inv("wood") == 0, chest_state(game)
    game.page.click("#chestall")
    chest_is(game)
    assert (game.inv("wood"), game.inv("coal"), game.inv("egg")) == (7, 3, 1), chest_state(game)
    game.press("Escape", 200)
    game.until("!isOpen('chest')")
    said = chest_state(game)                             # in all: 4 wood and 3 coal out (the egg went in and came back)
    assert "Chest: took " in said and "4 wood" in said and "3 coal" in said and "egg" not in json.loads(said)["toast"] and "put" not in json.loads(said)["toast"], said
    assert game.tile(1, 0) == "C"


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
