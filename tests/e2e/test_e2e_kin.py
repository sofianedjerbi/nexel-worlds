"""The grumblestump, the snapbloom and the hob in Chrome: drawn, warning before they hurt, and the hob on your side."""

import json

from test_e2e_wild import kind, shot

WINDUP = "[...ents.values()].some((q) => q.e && q.e.kind === '{}' && q.e.act === 'windup')"


def test_the_grumblestump_is_a_stump_by_day_and_slams_at_night(game):
    game.clear_area(8)
    game.rpc("dev_needs", hp=20, hunger=17)                    # (whole, and not healing by itself)
    game.rpc("dev_time", phase=.3)
    game.spawn("grumblestump", 3, 0)
    game.tick(9)
    assert kind(game, "grumblestump")["act"] == "sleep"       # by day: eyes shut, a stump
    assert game.server()["hp"] == 20
    game.rpc("dev_time", phase=.85)
    game.wait(WINDUP.format("grumblestump"), 8000)             # night: it came, and its arms are going up
    shot(game, "stump_arms_up")
    game.wait("meObs.self.hp < 20", 15000)                     # we stood in the ring when they came down
    shot(game, "stump_slam")
    assert not game.errors


def test_the_snapbloom_rears_back_then_bites(game):
    game.clear_area(8)
    game.rpc("dev_needs", hp=20, hunger=17)
    game.rpc("dev_time", phase=.3)
    game.spawn("snapbloom", 1, 0)
    game.wait(WINDUP.format("snapbloom"), 10000)
    shot(game, "bloom_rears")
    # (that the warning itself hurts nobody is the sim's: tests/test_stump.py. Read here, the page saw the windup after the bite on a slow runner)
    game.wait("meObs.self.hp < 20", 15000)                     # and then it bites
    assert not game.errors


def test_a_hob_set_down_burns_a_grumblestump_and_it_runs(game):
    try:
        game.clear_area(8)
        game.rpc("dev_needs", hp=20, hunger=17)
        game.rpc("dev_time", phase=.85)
        game.give(hob=1)
        game.hold_item("hob")
        game.face(1, 0)
        assert "Light the hob" in game.actions()
        game.press("e", wait=1200)
        hob = kind(game, "hob")
        assert hob and game.inv("hob") == 0                        # lit: a creature now, beside us
        game.spawn("grumblestump", 3, 0)
        game.wait(WINDUP.format("hob"), 10000)                     # it saw it: it hunches, its fire draws in
        shot(game, "hob_hunch")
        game.tick(5)
        shot(game, "hob_burst")
        game.wait("[...ents.values()].some((q) => q.e && q.e.kind === 'grumblestump' && q.e.hp < 14)", 15000)
        assert not game.errors
    finally:
        # (a hob never goes away, its owner gone or not: left in the world the tests share, it went on flaring at what it had
        # burnt, and the next test heard its bursts, #688. Taken away with what it burnt, red or green; it stays beside us, within reach)
        game.rpc("dev_creatures", clear=40)


HEAR = "(() => { window.__heard = []; const play = sfx; sfx = (n, ...a) => { window.__heard.push(n); return play(n, ...a); }; })()"
# THIS hob's moves as the page is told them (sim/hob.py: hob_lit as it is set down, by us; then a windup, then a flare),
# each with the sounds it played (HEAR's): [type, ...sounds]. An older hob's are not its: it has another id (#688)
OURS = """(() => { window.__hob = {id: null, moves: []}; const on = onEvent; onEvent = (e) => { const n = window.__heard.length;
  const out = on(e); if (e.type === 'hob_lit' && e.owner === me) window.__hob.id = e.id;
  if (window.__hob.id !== null && e.kind === 'hob' && e.id === window.__hob.id) window.__hob.moves.push([e.type, ...window.__heard.slice(n)]);
  return out; }; })()"""


def hob_until(game, expr):
    """game.until, a red printing what it read: this hob's moves and every sound heard."""
    try:
        game.until(expr)
    except AssertionError as e:
        raise AssertionError(f"{e}; the hob: {json.dumps(game.js('window.__hob'))}; heard: {', '.join(game.js('window.__heard'))}") from None


def test_each_creature_makes_its_own_sounds(game):
    """Picked by ear (music/sfx.py "Creatures"): a warning, a blow and a cry of its own, never the bare-hands punch."""
    game.clear_area(8)
    game.rpc("dev_needs", hp=20, hunger=17)
    game.rpc("dev_time", phase=.3)
    game.js(HEAR)
    game.spawn("tusker", 4, 0)
    game.wait("window.__heard.includes('tusker_ram')", 15000)   # it warns, then charges us down
    game.spawn("snapbloom", 0, 1)
    game.wait("window.__heard.includes('snapbloom_bite')", 15000)
    heard = game.js("window.__heard")
    assert {"tusker_warn", "tusker_ram", "snapbloom_warn", "snapbloom_bite"} <= set(heard), ", ".join(heard)
    assert "punch" not in heard, ", ".join(heard)
    # (the tusker and the snapbloom sent away: the tusker still about set the hob off from three tiles, out of its burst's two)
    game.rpc("dev_creatures", clear=40)
    game.rpc("dev_time", phase=.85)
    game.give(hob=1)
    game.hold_item("hob")
    game.face(-1, 0)
    game.js(OURS)
    game.press("e")
    hob_until(game, "window.__hob.id !== null")                      # set down: lit, and ours (its hob_lit, owner: us)
    game.spawn("grumblestump", -3, 0)
    # it saw it: its warning, then its burst, and what it burnt cried out (world_decor.js)
    hob_until(game, "window.__hob.moves.some((m) => m[0] === 'flare' && m.includes('grumblestump_hurt'))")
    moves = json.dumps(game.js("window.__hob"))
    hob = json.loads(moves)["moves"]
    assert hob[0][0] == "hob_lit" and "hob_lit" in hob[0], moves
    first = next(i for i, m in enumerate(hob) if m[0] == "flare")
    assert any(m[0] == "windup" for m in hob[1:first]), moves             # it warned before it burst
    assert all("hob_warn" in m for m in hob if m[0] == "windup"), moves
    assert all("hob_burst" in m for m in hob if m[0] == "flare"), moves
    assert not game.errors


def test_the_skeleton_walks_up_rattles_and_swipes_who_stays(game):
    game.clear_area(8)
    game.rpc("dev_needs", hp=20, hunger=17)
    game.rpc("dev_time", phase=.85)                           # night: it is out
    game.spawn("skeleton", 3, 0)
    game.until("IMG.skeleton && IMG.skeleton.complete && IMG.skeleton.naturalWidth === 24 * 26")   # (its sheet: idle, walk, the act)
    # it walks up and rattles; its act plays from the warning (world_decor.js: windAt, set as it is drawn)
    game.until(WINDUP.format("skeleton") + " && [...ents.values()].find((q) => q.e && q.e.kind === 'skeleton').windAt > 0")
    shot(game, "skeleton_rattles")
    game.until("meObs.self.hp < 20")                           # we stood beside it: swiped
    shot(game, "skeleton_swipes")
    assert not game.errors


def test_the_redknee_rears_up_pounces_and_pins_you_in_silk(game):
    game.clear_area(8)
    game.rpc("dev_needs", hp=20, hunger=17)
    game.rpc("dev_time", phase=.85)                           # night: it is out
    game.spawn("redknee", 3, 0)
    game.until("IMG.redknee && IMG.redknee.complete && IMG.redknee.naturalWidth === 62 * 28")   # (its sheet: idle, walk, the act)
    # it rears up, aimed at where we stand; its act plays from the warning (world_decor.js: windAt, set as it is drawn)
    game.until(WINDUP.format("redknee") + " && [...ents.values()].find((q) => q.e && q.e.kind === 'redknee').windAt > 0")
    shot(game, "redknee_rears")
    at = game.pos()
    # every frame while the silk holds, where the screen has us and where the world does (a frame of 16 ms or of 200 ms,
    # each one is looked at: none can slip by between two of the test's own looks)
    game.js("""(() => { window.__pinned = []; const look = () => { if (performance.now() < silkUntil) { const p = myPos();
      __pinned.push([p.x, p.y, meObs.self.x, meObs.self.y]); } if (!window.__pinDone) requestAnimationFrame(look); }; requestAnimationFrame(look); })()""")
    game.until("meObs.self.hp < 20 && silkUntil > performance.now()")     # we stayed: bitten, and pinned
    shot(game, "redknee_pinned")
    game.page.keyboard.down("a")                               # pinned: holding a walk key takes us nowhere...
    try:
        game.until("performance.now() >= silkUntil && __pinned.length > 0")
        seen = game.js("(() => { window.__pinDone = true; return JSON.stringify(__pinned); })()")
        assert all((x, y) == at and (sx, sy) == at for x, y, sx, sy in json.loads(seen)), f"at {at}: {seen}"
        game.until(f"myPos().x <= {at[0] - 1}")                # ...until the silk lets go
    finally:
        game.page.keyboard.up("a")
    assert not game.errors
