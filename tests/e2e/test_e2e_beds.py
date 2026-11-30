"""Beds (#502): set down, a bed's head points away from you, as its ghost showed; each way has its own picture, and
any of them is slept in."""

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
WAYS = {(0, -1): ("B", "furniture", 16, 32), (1, 0): ("3", "beds", 32, 17), (0, 1): ("5", "beds", 16, 19), (-1, 0): ("$", "beds", 32, 17)}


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
