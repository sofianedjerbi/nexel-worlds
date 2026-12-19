"""Beds (#502): set down, a bed's head points away from you, as its ghost showed; each way has its own picture, and
any of them is slept in."""

import json
import os

SHOT = os.environ.get("BED_SHOTS")           # a folder to keep a picture of each bed slept in

# a bed's picture: its sheet, its size, and how many of its px are there (objectSprite: sprites.js BED_AT)
PICTURE = """([c, x, y]) => { const [img, sx, sy, w, h] = objectSprite(c, x, y, 0), k = document.createElement('canvas'); k.width = w; k.height = h;
  const g = k.getContext('2d'); g.drawImage(img, sx, sy, w, h, 0, 0, w, h); const d = g.getImageData(0, 0, w, h).data; let n = 0;
  for (let i = 3; i < d.length; i += 4) if (d[i] === 255) n++;
  return [img === IMG.beds ? 'beds' : img === IMG.furniture ? 'furniture' : '?', w, h, n]; }"""
# What the page shows while you sleep, read at the very moment the world says the sleep began (the page turns you to
# what you do then: BodyPlace.faceAction). A sleep is one tick of the world: a look once a frame can fall wholly before
# it and after it on a slow frame, so it is read where it happens, not waited for.
ASLEEP = """([c, x, y]) => { window.slept = null; const turn = BodyPlace.faceAction;
  BodyPlace.faceAction = (...a) => { turn(...a);
    if (myAction && myAction.tool === 'sleep') { BodyPlace.faceAction = turn;
      window.slept = {inbed: sleeperIn(x, y) === ents.get('agent' + myId), picture: (%s)([c, x, y]), doing: JSON.stringify(myAction)}; } }; }""" % PICTURE
WAYS = {(0, -1): ("B", "furniture", 16, 32), (1, 0): ("3", "beds", 32, 17), (0, 1): ("5", "beds", 16, 19), (-1, 0): ("7", "beds", 32, 17)}


def test_a_bed_points_away_from_you_as_its_ghost_showed_and_any_is_slept_in(game):
    game.clear_area(4)
    game.give(bed=4)
    x, y = game.pos()
    bare = {}                                # each bed's picture, nobody in it
    for (dx, dy), (c, sheet, w, h) in WAYS.items():
        game.hold_item("bed")
        game.face(dx, dy)
        at = [x + dx, y + dy]
        assert game.js(f"blockAs('bed', {at[0]}, {at[1]})") == c, f"the ghost {dx, dy}: {game.js(f'blockAs(\"bed\", {at[0]}, {at[1]})')!r}, you {game.pos()}"
        game.press("e", 800)
        game.until(f"combAt({at[0]}, {at[1]}) === {c!r}")                # (the server's word, drawn: however late)
        img, pw, ph, n = bare[c] = game.js(PICTURE, [c, *at])
        assert (img, pw, ph) == (sheet, w, h) and n > w * h * .5, f"the bed {dx, dy} {c!r}: its picture {img} {pw}x{ph}, {n} px of it there"
    for (dx, dy), (c, *_) in WAYS.items():
        game.press("0", 100)
        game.face(dx, dy)
        assert "Sleep" in game.actions(), f"the bed {dx, dy} {c!r}: {game.actions()!r}"
        at = [x + dx, y + dy]
        game.js(ASLEEP, [c, *at])
        game.press("e", 0)
        game.until("window.slept")                                        # (myAction.tool === 'sleep', as the world said it: ASLEEP)
        slept = game.js("window.slept")
        assert slept["inbed"], f"the bed {dx, dy} {c!r}: nobody in it; {slept}, you {game.pos()}"
        if c != "B":                                                      # (their head on its pillow, in the bed's own picture)
            asleep = slept["picture"]
            assert asleep[0] == "?" and asleep[1:3] == bare[c][1:3] and asleep[3] >= bare[c][3], f"the bed {dx, dy} {c!r}: slept in {asleep}, bare {bare[c]}"
        if SHOT:
            v = game.page.viewport_size
            game.page.screenshot(path=f"{SHOT}/bed_{'NESW'[list(WAYS).index((dx, dy))]}.png", clip={"x": v["width"] / 2 - 200, "y": v["height"] / 2 - 200, "width": 400, "height": 400})
        game.until_world(lambda s, at=[x + dx, y + dy]: (s["spawn"] or [])[:2] == at)
        game.until("!myAction")
        assert game.js(PICTURE, [c, x + dx, y + dy]) == bare[c], f"the bed {dx, dy} {c!r}, left: {game.js(PICTURE, [c, x + dx, y + dy])}, bare {bare[c]}"
    assert not game.errors


def says(game, text):
    """Until the keys beside what you face say `text`; red with what they say."""
    try:
        game.until(f"$('prompts').innerText.includes({json.dumps(text)})")
    except AssertionError:
        raise AssertionError(f"not said: {text!r}; said: {game.actions()!r}, you {game.pos()}") from None


def test_a_bed_turned_east_lies_on_two_tiles_and_from_its_head_is_slept_in(game):
    """#542: a bed turned east covers its head's tile too. A rock there: its ghost says so and nothing is put; put, its
    head's tile is a part of it, and from beside its head the keys say Sleep, and E lies down in the bed."""
    game.clear_area(4)
    game.give(bed=1)
    x, y = game.pos()
    game.stamp(2, 0, ["M"])                                           # (a rock where its head would lie)
    game.hold_item("bed")
    game.face(1, 0)
    says(game, "Needs a clear 2×1 spot")
    game.stamp(2, 0, ["."])
    says(game, "Place bed")
    game.press("e")
    game.until(f"combAt({x + 1}, {y}) === '3' && combAt({x + 2}, {y}) === 'Z'")   # (the server's word, drawn: however late)
    assert game.rpc("dev_teleport", x=x + 3, y=y)
    game.arrive()
    game.press("0", 100)
    game.face(-1, 0)
    says(game, "Sleep")
    game.js(ASLEEP, ["3", x + 1, y])
    game.press("e", 0)
    game.until("window.slept")                                        # (myAction.tool === 'sleep', as the world said it: ASLEEP)
    slept = game.js("window.slept")
    assert slept["inbed"], f"nobody in the bed at {[x + 1, y]}: {slept}, you {game.pos()}"
    game.until_world(lambda s: (s["spawn"] or [])[:2] == [x + 1, y])
    assert not game.errors


def test_a_planned_bed_keeps_the_way_its_ghost_pointed_and_r_turns_it(game):
    """#542 part 2: in build mode, a bed in hand, R turns its ghost a quarter clockwise (N, E, S, W) and says so by the
    cursor; the plan keeps the way its ghost pointed, and the bed is built that way, not away from where your character
    stands to put it (it was: planned west, built east from where you stood)."""
    game.clear_area(5)
    game.give(bed=1)
    x, y = game.pos()
    game.hold_item("bed")
    game.face(1, 0)
    game.press("b")
    game.until("Build.on")
    game.press("ArrowRight")
    seen = lambda: game.js(f"JSON.stringify({{at: Build.S.at, face: Build.S.face, ghost: blockAs('bed', {x + 2}, {y}), rows: Build.rows(), plans: [...Build.S.plans.values()]}})")
    assert game.js(f"blockAs('bed', {x + 2}, {y})") == "3", seen()                   # (none turned yet: away from you, east)
    assert [game.js("capOf('up')"), "Turn the bed"] in [r[:2] for r in game.js("Build.rows()")], seen()
    for face, c in (("S", "5"), ("W", "7")):
        game.press("r")
        game.until(f"Build.S.face === {face!r} && blockAs('bed', {x + 2}, {y}) === {c!r}")
    game.press("Space")
    try:
        game.until(f"combAt({x + 2}, {y}) === '7' && combAt({x + 1}, {y}) === 'Z' && Build.S.plans.size === 0", 2400)   # (the server's word, drawn: its head west, on the tile beside)
    except AssertionError:
        raise AssertionError(f"built: {game.js(f'[combAt({x + 2}, {y}), combAt({x + 1}, {y}), combAt({x + 3}, {y})]')}, you {game.pos()}; {seen()}") from None
    assert game.inv("bed") == 0 and not game.errors
