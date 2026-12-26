"""Down a passage in the HD look (split out of test_e2e_hd_xray.py, one file a concern, tests/test_code_size.py): a level floor has no band across it, a step up shows its
riser, a step down its rim; a shaft at a passage's end is a level floor, not a band. #729: read from where you stand, on the px the circle clears (HdLook.lens)."""

import functools

import pytest
from conftest import new_name
from test_e2e_hd_sun import hd
from test_e2e_hd_window import PX
from test_e2e_hd_xray import SCR, calm, far, lum, quiet


AGENT_TINTS = ["#f4b6b6", "#a9cdf2", "#b8e0a0", "#f2d58f", "#d3b6ef", "#9fdcd0", "#f3b7d6", "#e8c9a4", "#c9d0f5", "#f6c79a"]   # (sprites.js: a player's colour is drawn from their name)
GREEN = AGENT_TINTS.index("#b8e0a0")


def _name_with_cat(green):
    """A name nobody has whose cat is meadow green (the scan's `g`: green over red by 15 and over blue by 30) or is not. The cat's colour came from the
    random name: a test that reads px near the body read the body's green for the meadow's, in one run of ten."""
    while True:
        name = new_name()
        hashed = functools.reduce(lambda h, c: (h * 31 + ord(c)) & 0xFFFFFFFF, name, 7)       # (sprites.js agentTint's hash, 32 bits)
        if (hashed % len(AGENT_TINTS) == GREEN) == green:
            return name


def test_down_a_passage_a_level_floor_has_no_band_a_step_up_its_riser_a_step_down_its_lip(browser, server):
    """doben1: "see the line in the path in front of me? I am unable to tell whether it goes up or down." Three passages north
    from your corridor: one level, one a level up, one a level down."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = {(dx, -1): "0" for dx in range(-6, 7)}
    for dy in range(-6, -1):
        lv[(-4, dy)], lv[(0, dy)], lv[(4, dy)] = "0", "0" if dy > -4 else "1", "0" if dy > -4 else "a"
    rows = ["".join("-" if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)                              # (an earth hill, four high: in a stone one, five and over, the floors are stone: too pale for a lit lip, test_e2e_hd_trench.py)
    g.stamp(-8, -7, rows, levels=["".join(lv.get((dx, dy), "4") for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=[r.replace("-", "4").replace(".", "0") for r in rows], heads=[r.replace("-", "2").replace(".", "0") for r in rows])
    # (#729: you see through a circle round you, 24 px clear, not a window over the whole passage: each claim is read from where you stand at that passage, on the px the circle
    #  clears (HdLook.lens < .5), as many as the claim needs. The passages are 3 to 4 tiles from one another: from your corridor the other two are land)
    def at(dx, dy):
        g.rpc("dev_teleport", x=x + dx, y=y + dy, z=0)
        g.wait("HdLook.win.a === 1 && HdLook.win.ce >= .999 && !HdLook.busy", timeout=8000)     # (the circle open and at rest: where it is eased, a px read is of its fade)
        quiet(g)
    clear = lambda px, py, z: g.js(f"HdLook.lens({px}, {py}, {z}) < .02")           # (whole clear: not on the circle's fade, where the land shows through)
    at(-3, -1)                                                                # (beside the passage's mouth, not in it: your body stood over its floor's px)
    col = lambda dx, z: [g.js(PX, [x + dx + .5, y - 1 + .5 - i * .05, z]) for i in range(70)]
    # (a band is a row of the floor darker ACROSS the passage: each row's median of three px across the floor's middle, .35 to .65
    #  of the tile. Not out to its sides: seen aslant, the passage's walls stand over the floor's edges there, more in some rows
    #  than others, and a median out to .2 and .8 went from the floor's grey to the walls' at one row: a "band" that was the walls)
    across = [[g.js(PX, [x - 4 + k, y - 1 + .5 - i * .05, 0]) for k in (.35, .5, .65)] for i in range(70) if clear(x - 3.5, y - .5 - i * .05, 0)]
    assert len(across) >= 12, f"only {len(across)} rows of the level passage are in the circle (nothing to prove)"
    level = [sorted(lum(c) for c in row)[1] for row in across]
    med = sorted(level)[len(level) // 2]
    assert min(level) > med * .8, f"median {med:.1f}; rows at or under .8 of it (row, lum): {[(i, round(v, 1)) for i, v in enumerate(level) if v <= med * .8]}; all rows: {' '.join(str(round(v)) for v in level)}; px of row 0..2: {across[:3]}; lens at the sample {g.js(f'HdLook.lens({x - 3.5}, {y - .5}, 0)')}, screen {g.js(SCR, [x - 3.5, y - .5, 0])}, you {g.js(SCR, [x + .5, y - .5, 0])}, win {g.js(f'HdLook.winAt({x - 4}, {y - 1})')}"   # level: no band across it (the dark rows: i * .05 of a tile north of y - .5)
    at(0, -2)
    up = [c for i, c in enumerate(col(0, 0)) if 30 <= i < 54 and clear(x + .5, y - .5 - i * .05, 0)]                                                     # (the step's edge is at y - 3.5 .. y - 4: its riser over the lower floor)
    assert len(up) >= 10 and any(far(c, up[0]) > 40 for c in up), f"{len(up)} px in the circle: {up}"                            # a step up: its riser, another tone than the floor
    at(4, -2)
    bx = x + 4.12                                                             # (beside your body, not under it: its fur stood over the sample, a floor read as the character's own colour)
    down = [lum(g.js(PX, [bx, y - 3 + .01 + i * .015, 0])) for i in range(5)]
    near, low = lum(g.js(PX, [bx, y - 3 + .2, 0])), lum(g.js(PX, [bx, y - 3.5, -1]))
    lens = [round(g.js(f"HdLook.lens({bx}, {y - 3 + d}, {z})"), 2) for d, z in ((.01, 0), (.2, 0), (-.5, -1), (-1.5, -1))]
    assert all(v < .02 for v in lens[:3]), f"lens at the lip rows, the near floor, the lower floor .5 north of the lip: {lens}"
    me, at_, nx = g.js(SCR, [x + 4.5, y - 2.5, 0]), g.js(SCR, [bx, y - 3.5, -1]), g.js(SCR, [x + 5.5, y - 2.5, 0])
    half = 9 / 2 * abs(nx[0] - me[0]) / 16                                    # (your body is 9 art px wide, a tile 16: half its drawn width, in the screen px SCR gives)
    assert abs(me[0] - at_[0]) >= half, f"the sample is {abs(me[0] - at_[0]):.1f} screen px from your middle, your body's half width is {half:.1f}: you {me}, sample {at_}"
    assert max(down) > near * 1.15 and max(down) > low * 1.3, f"lip rows {[round(v) for v in down]}, near floor {near:.0f}, lower floor {low:.0f}"   # a step down: the near floor's edge, lit, over the lower floor (its lip was one row of paint: left out at this pitch)


def test_a_shaft_at_a_passage_s_end_is_a_level_floor_not_a_band(browser, server):
    """doben1's cave: a passage north from his corridor ends in a shaft open to the sky, its floor level with the passage's. It was a
    dark band across the way (a mouth's shade laid on it, the hole's step of shade): "up or down?". Up the passage into the shaft
    no row is much darker than the passage: a level floor reads level."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = {(dx, -1): "0" for dx in range(-6, 7)} | {(0, dy): "0" for dy in range(-5, -1)}
    rows = ["".join("-" if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    covered = lambda dx, dy: (dx, dy) in lv and dy > -5                     # (the shaft: (0, -5), open to the sky, land north, east, west of it)
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)
    g.stamp(-8, -7, rows, levels=["".join(lv.get((dx, dy), "4") for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=["".join("4" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)],
            heads=["".join("2" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)])
    g.rpc("dev_teleport", x=x, y=y - 1, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy", timeout=8000)
    quiet(g)
    # (up the passage's middle, y - 1.1 to y - 4, then the shaft's floor to y - 4.55, short of its north wall's foot: that wall's
    #  foot shade (vox_style_glsl.js, 7 px out in three steps) ends 5.8 px out, at y - 4.64, and the last px read at y - 4.65 was
    #  in it or not by a part of a px, by where you woke: 140 against 173, one run in five)
    way = [lum(g.js(PX, [x + .5, y - 1.1 - i * .05, 0])) for i in range(70)]
    passage, shaft = way[:56], way[62:]
    med = sorted(passage)[len(passage) // 2]
    assert min(shaft) > med * .7 and max(shaft) - min(shaft) < .05 * med, f"{med} {' '.join(str(round(v)) for v in way)}"   # no band: one tone across the shaft's floor, lit by your lantern as the passage is (it was 51 against 173, darkest at the passage's end: the walls' corner shade, the sun's, a mouth's).
    # (.7: the shaft's floor is its own tile's paint under the sky, the passage's the soil under the land: a little darker, the same light)


def test_the_circle_opens_the_same_to_the_left_and_to_the_right_of_a_symmetric_place(browser, server):
    """#729: the space seen round you is the same on both sides of a place that is the same on both sides. From the middle of a passage into a corridor
    across it, the corridor's tiles at dx and at -dx are both in your space or both out of it (a line to a tile half a tile off the middle was rounded
    toward one side only: the corridor was open on its west and solid earth on its east)."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = {(dx, -1): "0" for dx in range(-6, 7)} | {(0, dy): "0" for dy in range(-5, -1)}
    rows = ["".join("-" if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    covered = lambda dx, dy: (dx, dy) in lv and dy > -5
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)
    g.stamp(-8, -7, rows, levels=["".join(lv.get((dx, dy), "4") for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=["".join("4" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)],
            heads=["".join("2" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)])
    g.rpc("dev_teleport", x=x, y=y - 3, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy && (HdLook.win.ce === undefined || HdLook.win.ce >= .999)", timeout=8000)
    quiet(g)
    sp = {(dx, dy): g.js(f"HdLook.spaceAt({x + dx}, {y - 3 + dy})") is not None for dx in range(-7, 8) for dy in range(-7, 8)}
    odd = [(dx, dy) for dx in range(1, 8) for dy in range(-7, 8) if sp[(dx, dy)] != sp[(-dx, dy)]]
    seen = {k: v for k, v in sp.items() if v}
    assert not odd, f"tiles (dx, dy from you) in your space on one side and not the mirror one: {odd}; your space: {sorted(seen)}"


def _land_with_open_tiles(g, open_tiles, passage_to=-2, level_of=None, meadow=None, water=()):
    """A four-high hill with a passage north from a corridor, roofed up to dy -4, and `open_tiles` (dx, dy): floor at your level, no roof, under the sky
    (`level_of`: a level of its own for some of them; `water`: some of them water, not land; `meadow`: a level for all the open ground north of the passage's end, dy -7 to -5, the rest of the row)."""
    x, y = g.pos()
    lv = {(dx, -1): "0" for dx in range(-6, 7)} | {(0, dy): "0" for dy in range(-4, -1)} | {t: "0" for t in open_tiles}
    lv |= level_of or {}
    open_tiles = list(open_tiles) + [(dx, dy) for dx in range(-8, 9) for dy in range(-7, -4) if meadow and (dx, dy) not in lv]
    lv |= {t: meadow for t in open_tiles if t not in lv}
    rows = ["".join(("~" if (dx, dy) in water else "-") if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    covered = lambda dx, dy: (dx, dy) in lv and (dx, dy) not in open_tiles
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)
    g.stamp(-8, -7, rows, levels=["".join(lv.get((dx, dy), "4") for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=["".join("4" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)],
            heads=["".join("2" if covered(dx, dy) else "0" for dx in range(-8, 9)) for dy in range(-7, 2)])
    g.rpc("dev_teleport", x=x, y=y + passage_to, z=0)
    g.wait("HdLook.win.a === 1 && !HdLook.busy && (HdLook.win.ce === undefined || HdLook.win.ce >= .999)", timeout=8000)
    quiet(g)
    return x, y


def test_a_shaft_two_tiles_wide_at_a_passage_s_end_is_lit_like_the_passage(browser, server):
    """#729, one logic: a lit tile in a cave is a hole in its roof, whatever its width. A shaft 2 x 2 at the passage's end, shut in by land on every side,
    is the cave's: in your space, its floor lit as the passage's (a rule for a shaft one tile wide left a wider one dark, the sky's light on its floor)."""
    g = hd(browser, server)
    calm(g)
    x, y = _land_with_open_tiles(g, [(0, -5), (1, -5), (0, -6), (1, -6)], passage_to=-2)
    out = [(dx, dy) for dx, dy in ((0, -5), (0, -6)) if g.js(f"HdLook.spaceAt({x + dx}, {y + dy})") is None]
    assert not out, f"tiles of the 2 x 2 shaft in your line (the two north of you) not in your space: {out}"
    way = [lum(g.js(PX, [x + .5, y - 1.1 - i * .05, 0])) for i in range(90)]                       # (to y - 5.55: short of the shaft's north wall's foot shade, as the one tile wide shaft's)
    passage, shaft = way[:36], way[56:]
    med = sorted(passage)[len(passage) // 2]
    assert min(shaft) > med * .7 and max(shaft) - min(shaft) < .25 * med, f"{med} {' '.join(str(round(v)) for v in way)}"   # (.25: your lantern's light falls in steps with distance, 186 then 157 two tiles on; the sky's light on this floor was 51 against 173)


def test_a_tunnel_s_mouth_into_a_one_wide_cutting_to_the_meadow_is_not_your_space(browser, server):
    """#729, one logic: ground outside, seen through a mouth, keeps the light of outside. A passage that comes out into a cutting one tile wide with a wall on
    each side, leading on to the meadow, is outdoors: it goes on past the reach (a rule for a tile with walls on two sides took the cutting into the cave's space)."""
    g = hd(browser, server)
    calm(g)
    x, y = _land_with_open_tiles(g, [(0, -5), (0, -6), (0, -7)], passage_to=-2)
    inside = [(dx, dy) for dx, dy in ((0, -5), (0, -6), (0, -7)) if g.js(f"HdLook.spaceAt({x + dx}, {y + dy})") is not None]
    assert not inside, f"tiles of the cutting in your space: {inside}"


def test_a_shaft_with_a_step_up_and_a_step_down_in_its_floor_is_lit_like_the_passage(browser, server):
    """#729, one logic: the patch of joined open air is walked as the game walks, a step of one level up or down included. A shaft one tile wide whose floor
    steps up and down again, with the hill's wall at its end, is shut in by land on every side: the cave's (a step down ended the patch as outdoors, the shaft went dark)."""
    g = hd(browser, server)
    calm(g)
    x, y = _land_with_open_tiles(g, [(0, -5), (0, -6)], passage_to=-2, level_of={(0, -5): "1"})
    out = [(dx, dy) for dx, dy in ((0, -5), (0, -6)) if g.js(f"HdLook.spaceAt({x + dx}, {y + dy})") is None]
    assert not out, f"tiles of the stepped shaft (dx, dy from you) not in your space: {out}; your space north of you: {[(dy, g.js(f'HdLook.spaceAt({x}, {y + dy})')) for dy in range(-8, 0)]}"


def test_a_hollow_one_block_deep_in_the_meadow_outside_a_tunnel_s_mouth_is_not_your_space(browser, server):
    """#729, one logic: a step up onto land you can step onto does not close a patch. A tunnel comes out in a hollow one block deep in a meadow one level
    higher: the patch goes up onto the meadow and on past the reach, it is outdoors (a step up counted as a wall, the hollow entered the cave's space)."""
    g = hd(browser, server)
    calm(g)
    x, y = _land_with_open_tiles(g, [(0, -5)], passage_to=-2, meadow="1")
    inside = [(dx, dy) for dx, dy in ((0, -5),) if g.js(f"HdLook.spaceAt({x + dx}, {y + dy})") is not None]
    assert not inside, f"tiles of the hollow in your space: {inside}"


def _ledge_at_a_tunnel_s_end(g, far, water):
    """A tunnel ending on a ledge one level up, and `far` north of it, 11 levels under the ledge, bare ground or (`water`) a lake: the tiles of both in your space."""
    x, y = _land_with_open_tiles(g, [(0, -5), (0, -6)], passage_to=-2, level_of={(0, -5): "1", (0, -6): far}, water={(0, -6)} if water else ())
    return [(dx, dy) for dx, dy in ((0, -5), (0, -6)) if g.js(f"HdLook.spaceAt({x + dx}, {y + dy})") is not None], [(dy, g.js(f"HdLook.spaceAt({x}, {y + dy})")) for dy in range(-8, 0)]


def test_a_ledge_over_a_drop_at_a_tunnel_s_end_is_not_your_space(browser, server):
    """#729, one logic: only land higher than you can step onto closes a patch of open air; a drop (or water far under the ledge) is air, outdoors. A tunnel ends
    on a ledge one level up, with a drop of 11 levels north of it, to bare ground: the ledge is outdoors, not the cave's (the drop read as a wall)."""
    g = hd(browser, server)
    calm(g)
    inside, col = _ledge_at_a_tunnel_s_end(g, "j", False)
    assert not inside, f"tiles of the ledge and the drop (dx, dy from you) in your space: {inside}; your space north of you: {col}"


def test_a_ledge_over_a_lake_at_a_tunnel_s_end_is_not_your_space(browser, server):
    """#729, the same with water: the lake lies 11 levels under the ledge, more than one level from you, which floorOf answers null for as for a wall."""
    g = hd(browser, server)
    calm(g)
    inside, col = _ledge_at_a_tunnel_s_end(g, "j", True)
    assert not inside, f"tiles of the ledge and the lake (dx, dy from you) in your space: {inside}; your space north of you: {col}"


def test_a_level_passage_that_winds_back_is_walk_joined_to_its_far_arm_as_main_s_flood_is(browser, server):
    """#729: your floor's light is the walk's (as far as the land goes, not the sight's seven steps): a U of level passage under a hill, you at one end, the other arm two
    tiles from you on the screen and twelve steps along the walk. Its floor is walked to (class 1: lit as yours), not dropped to (2: the dimmer light of a drop). A hollow shut in by rock
    beside them, a cave not joined to you, has no walk class at all (it stays cold, as on main)."""
    g = hd(browser, server)
    calm(g)
    x, y = g.pos()
    lv = {(0, dy) for dy in range(-6, 0)} | {(dx, -6) for dx in range(0, 3)} | {(2, dy) for dy in range(-6, 0)} | {(5, -3)}   # (and a hollow of its own, shut in by rock: a cave not joined to you)
    rows = ["".join("-" if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)
    g.stamp(-8, -7, rows, levels=["".join("0" if (dx, dy) in lv else "4" for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=[r.replace("-", "4").replace(".", "0") for r in rows], heads=[r.replace("-", "2").replace(".", "0") for r in rows])
    g.rpc("dev_teleport", x=x, y=y - 1, z=0)
    g.wait("HdLook.win.a === 1 && HdLook.win.ce >= .999 && !HdLook.busy", timeout=8000)
    quiet(g)
    got = {(2, dy): g.js(f"HdLook.walkAt({x + 2}, {y + dy})") for dy in range(-5, 0)}
    assert g.js(f"HdLook.walkAt({x + 5}, {y - 3})") is None, f"the hollow not joined to you has a walk class: {g.js(f'HdLook.walkAt({x + 5}, {y - 3})')}"
    assert all(v == [0, 1] for v in got.values()), f"the far arm's floors by the walk (dx 2, dy from you: [level, 1 walked to | 2 dropped to]): {got}; the near arm's: {[(0, dy, g.js(f'HdLook.walkAt({x}, {y + dy})')) for dy in range(-6, 0)]}"


@pytest.mark.parametrize("green_cat", [False, True])
def test_the_circle_s_rim_shows_the_back_wall_to_its_top_not_the_meadow_behind_the_hill(browser, server, green_cat):
    """#729: a 3 px line of the far meadow, 23 tiles north, ran along the circle's top rim over a passage's back wall (the wall's top rows were taken out
    with the ceiling in front of them). In every column across the circle, once the hill's top is left behind, no px of meadow green comes again."""
    g = hd(browser, server, name=_name_with_cat(green_cat))
    calm(g)
    x, y = g.pos()
    lv = {(dx, -1): "0" for dx in range(-6, 7)} | {(-4, dy): "0" for dy in range(-6, -1)}
    rows = ["".join("-" if (dx, dy) in lv else "." for dx in range(-8, 9)) for dy in range(-7, 2)]
    g.stamp(-8, -7, ["." * 17] * 9, levels=["4" * 17] * 9)
    g.stamp(-8, -7, rows, levels=["".join(lv.get((dx, dy), "4") for dx in range(-8, 9)) for dy in range(-7, 2)],
            roofs=[r.replace("-", "4").replace(".", "0") for r in rows], heads=[r.replace("-", "2").replace(".", "0") for r in rows])
    g.rpc("dev_teleport", x=x - 4, y=y - 2, z=0)
    g.wait("HdLook.win.a === 1 && HdLook.win.ce >= .999 && !HdLook.busy", timeout=8000)
    quiet(g)
    scan = """([cx, y0, y1]) => { const k = devicePixelRatio, d = HdLook.read(Math.round(cx * k), Math.round(y0 * k), 1, Math.round((y1 - y0) * k)).data, r = [];
      for (let i = 0; i < d.length; i += 4) r.push(d[i + 1] > d[i] + 15 && d[i + 1] > d[i + 2] + 30 ? "g" : "."); return r.join(""); }"""   # (g: meadow green; . anything else)
    mid = g.js(SCR, [x - 3.5, y - 4, 0])
    head = g.js(SCR, [x - 3.5, y - 3.5, 0])[1]                                  # (one tile north of your tile's middle: your head's top, your body is under it)
    cols = {dx: g.js(scan, [mid[0] + dx, mid[1] - 130, head if dx < 24 else mid[1] + 130]) for dx in (0, 12, 24, 36, 48)}   # (the two columns over your body end at your head, not past it: your colour is a cat's, green for one in ten; the others, beside the body, to the old end, 130 px below the middle; the second scan leaves your body's columns out)
    bad = {dx: c for dx, c in cols.items() if "g" in c.lstrip("g")}
    assert not bad, "columns (px right of the passage's middle) where meadow green comes back after the hill's top: " + " | ".join(f"{dx}: {c}" for dx, c in bad.items())
    scan = """([cx0, y0, y1, n, me]) => { const k = devicePixelRatio, bad = [], D = (d, a, b) => Math.abs(d[a] - d[b]) + Math.abs(d[a + 1] - d[b + 1]) + Math.abs(d[a + 2] - d[b + 2]);
      for (let j = 0; j < n; j++) { const cx = cx0 + j / 4; if (Math.abs(cx - me) < 24) continue; const d = HdLook.read(Math.round(cx * k), Math.round(y0 * k), 1, Math.round((y1 - y0) * k)).data, rows = d.length / 4;
        for (let r = 1; r + 3 < rows; r++) for (const len of [1, 2]) { const a = (r - 1) * 4, z = (r + len) * 4;                          // (the rows r .. r+len-1 against the row above and the row below)
          if (D(d, a, z) > 24) continue; let all = true; for (let q = r; q < r + len; q++) if (D(d, q * 4, a) <= 40 || D(d, q * 4, z) <= 40) all = false;
          if (all) { bad.push([cx - cx0, r, len, [a, r * 4, z].map(i => d.slice(i, i + 3).join(','))]); break; } } } return bad; }"""   # (a sliver: one or two px rows of a colour far from the rows above and below, which are alike: a line. A fade or a gradient moves by steps, a tuft is three rows or more. Columns every quarter px from the passage's middle to 48 px east of it, but not those of your own sprite)
    for size in ({"width": 1200, "height": 800}, {"width": 390, "height": 844}):                  # (the screen and a phone's)
        g.page.set_viewport_size(size)
        for dy in (-2, -3, -4, -5):                                                               # (and along the passage: the circle's rim goes over its back wall from each place)
            g.rpc("dev_teleport", x=x - 4, y=y + dy, z=0)
            g.wait("HdLook.win.a === 1 && HdLook.win.ce >= .999 && !HdLook.busy", timeout=8000)
            quiet(g)
            mid = g.js(SCR, [x - 3.5, y - 4, 0])
            me = g.js(SCR, [x - 4, y + dy, 0])                                                        # (not the columns of your own body: its sprite is no meadow, and not below it: the passage's mouth opens on the meadow)
            bad = g.js(scan, [mid[0], mid[1] - 130, me[1] - 30, 193, me[0]])
            assert not bad, f"viewport {size}, you at dy {dy}: a sliver (a line of one or two px of a colour far from the rows above and below, which are alike) in the rim: {len(bad)} columns (px east of the passage's middle, row from the scan's top, rows, colours above/in/below), the first: {bad[:2]}"
