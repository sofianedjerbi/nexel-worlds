"""Sleeping (#502, sim/sleeping.py): you lie in a bed at night, and the night passes when more than the game rule
`sleep_share` of the players in the world lie in one."""

from helpers import run

from nexel_worlds.sim import Creature
from nexel_worlds.sim.entities import ActionError
from nexel_worlds.stream_land import ROUND, StreamLand
from nexel_worlds.views import Views
from nexel_worlds.sim.constants import DAY_TICKS

NIGHT = int(DAY_TICKS * 0.8)


def player(sim, name, x):
    """One more player in the world, `x` tiles east of the first, on flat empty land."""
    b = sim.login(name, "tok-" + name)
    b.x, b.y = sim.agents[min(sim.agents)].x + x, sim.agents[min(sim.agents)].y
    return b


def bed(sim, a):
    """A bed east of them."""
    sim.world.set(a.x + 1, a.y, block="bed")
    return a


def night(sim):
    sim.tick = sim.world.tick = NIGHT


def chosen(game, a, args):
    """The bed a sleep would lie in, (x, y, z), or its refusal: its code and its words (Sleeping.bed_at)."""
    try:
        return game.bed_at(a, dict(args))
    except ActionError as e:
        return e.code, str(e)


def agree(sim, a, args):
    """The sleep's bed, asked of the world and of an agent's copy of the land made from what a page is told round it
    (stream_land.py, views.py region): the same answer (nexel-agent#278: the agent offers the beds the game takes)."""
    page = Views()
    page.sim, page.players = sim, {}
    land = StreamLand()
    land.add(page.region(a.x - ROUND - 4, a.y - ROUND - 4, 2 * (ROUND + 4) + 1, 2 * (ROUND + 4) + 1))
    me = StreamLand.body(a.x, a.y, sim.height(a))
    assert chosen(land, me, args) == chosen(sim, a, args), (args, chosen(land, me, args), chosen(sim, a, args))


def lie(sim, a, ticks=12):
    agree(sim, a, {"dir": "E"})
    act = sim.submit(a, "sleep", {"dir": "E"})
    for _ in range(ticks):
        sim.step()
    return act


def events(a, what):
    return [e for e in a.events if e["type"] == "sleep" and e["what"] == what]


def test_alone_the_night_passes_as_you_lie_down(world):
    sim, a = world
    bed(sim, a); night(sim)
    act = lie(sim, a)
    assert act.result["ok"] and act.result["slept"] is True, act.result
    assert sim.tick % DAY_TICKS < 20 and not sim.is_night(), sim.tick      # the morning of the next day
    assert sim.world.tick == sim.tick
    assert events(a, "down")[0]["players"] == 1 and len(events(a, "passed")) == 1
    assert events(a, "down")[0]["z"] == sim.world.stands(a.x + 1, a.y), events(a, "down")   # (a land bed: its height, #676)
    assert not sim.lying


def test_two_of_three_pass_the_night_and_one_does_not(world):
    sim, a = world
    b, c = player(sim, "Bo", 6), player(sim, "Cy", 12)
    bed(sim, a); bed(sim, b); night(sim)
    first = lie(sim, a)
    assert first.result is None and sim.is_night(), "one of three is not more than a half"
    assert {k: events(c, "down")[0][k] for k in ("name", "asleep", "players", "needed")} == {"name": "Ash", "asleep": 1, "players": 3, "needed": 2}
    second = lie(sim, b)
    assert not sim.is_night()
    assert first.result["slept"] and second.result["slept"]
    assert events(c, "down")[1]["asleep"] == 2 and len(events(c, "passed")) == 1    # (told to who is far and up, too)


def test_the_rule_says_how_many(world):
    sim, a = world
    b = player(sim, "Bo", 6)
    bed(sim, a); night(sim)
    assert sim.sleepers()["needed"] == 2                 # a half: more than one of two
    sim.rules.set("sleep_share", 1)
    assert sim.sleepers()["needed"] == 2                 # never more than everyone
    sim.rules.set("sleep_share", 0)
    assert sim.sleepers()["needed"] == 1
    lie(sim, a)
    assert not sim.is_night() and b.id not in sim.lying


def test_who_is_offline_does_not_count(world):
    sim, a = world
    sim.logout(player(sim, "Bo", 6))
    bed(sim, a); night(sim)
    lie(sim, a)
    assert not sim.is_night()


def test_getting_up_takes_you_out_of_the_count(world):
    sim, a = world
    b = player(sim, "Bo", 6)
    bed(sim, a); night(sim)
    act = lie(sim, a)
    assert a.id in sim.lying and act.result is None
    sim.interrupt(a)
    assert a.id not in sim.lying and act.result["error"] == "interrupted" and sim.is_night()
    assert events(b, "up")[0]["asleep"] == 0


def test_by_day_the_bed_is_yours_and_you_do_not_sleep(world):
    sim, a = world
    bed(sim, a)
    sim.tick = sim.world.tick = DAY_TICKS // 4
    agree(sim, a, {"dir": "E"})
    r = run(sim, a, "sleep", {"dir": "E"})
    assert r["ok"] and r["slept"] is False and r["why"] == "day" and a.spawn == [a.x + 1, a.y], r
    assert not events(a, "down") and sim.tick < DAY_TICKS


def test_something_that_bites_nearby_keeps_you_up(world):
    sim, a = world
    player(sim, "Bo", 6)
    bed(sim, a); night(sim)
    c = Creature(sim.next_creature, "pincer", a.x + 4, a.y, 5); sim.next_creature += 1
    c.cooldown = 10**6
    sim.creatures[c.id] = c
    agree(sim, a, {"dir": "E"})
    r = run(sim, a, "sleep", {"dir": "E"})
    assert r["slept"] is False and r["why"] == "prowl" and a.id not in sim.lying, r


def test_a_bed_someone_lies_in_is_taken(world):
    sim, a = world
    b = player(sim, "Bo", 2)                              # (the bed is between them)
    player(sim, "Cy", 12)
    bed(sim, a); night(sim)
    lie(sim, a)
    agree(sim, b, {"dir": "W"})
    r = run(sim, b, "sleep", {"dir": "W"})
    assert r["error"] == "bed_taken" and r["data"]["name"] == "Ash", r


def test_a_bed_left_up_over_a_tunnel_dug_under_it_is_slept_in(world):
    """A bed stays up where it stood when a tunnel is dug under it (standing.py): 2 up on the land beside you, the tunnel
    under it at your own height. The sleep reached it up there (target) and then looked on the tunnel's floor, the
    ground nearest you: "grass, not a bed" (nexel-agent#250)."""
    sim, a = world
    x, y, z0 = a.x + 1, a.y, sim.height(a)
    sim.world.set(x, y, level=z0 + 2)
    bed(sim, a); night(sim)
    sim.world.set_cell(x, y, z0 + 1, False)                 # (the cell under the bed's ground: a tunnel at your height)
    assert (sim.world.stands(x, y), sim.world.level(x, y)) == (z0 + 2, z0), (sim.world.stands(x, y), sim.world.level(x, y))
    act = lie(sim, a)
    assert act.result["ok"] and act.result["slept"] is True, act.result


def test_a_bed_on_a_floor_under_the_storey_you_stand_on_is_not_slept_in(world):
    """Upstairs beside an empty cell of the floor over a bed laid on a block downstairs: the sleep reached the empty cell
    at your height and finds no bed there; it does not go down through the floor to the one under it (the reach was
    never counted at its height)."""
    sim, a = world
    x, y, z0 = a.x + 1, a.y, sim.height(a)
    sim.set_block(x, y, z0 + 1, "plank", "bed")         # (a bed on a block on the land)
    sim.set_block(x, y, z0 + 5, "plank")               # (the floor over it, nothing on it)
    sim.set_block(a.x, a.y, z0 + 5, "plank")           # (and you up on that floor)
    a.z = z0 + 5
    night(sim)
    assert sim.height(a) == z0 + 5 and sim.world.block(x, y) == "none", (sim.height(a), sim.world.block(x, y))
    act = lie(sim, a)
    assert not act.result["ok"] and act.result["error"] == "no_bed", act.result


def test_a_bed_upstairs_over_a_bed_on_the_land_is_slept_in(world):
    """Upstairs beside a bed laid on the floor over a bed of the land (#666): the sleep reached the tile at the land
    bed's height, under the floor, so the floor stood between ("behind the land") or the height put it out of reach. It
    is reached at the height of the bed it lies in: the one upstairs, nearest you."""
    sim, a = world
    x, y, z0 = a.x + 1, a.y, sim.height(a)
    sim.world.set(x, y, block="bed")                    # (the land's own bed)
    sim.set_block(x, y, z0 + 5, "plank", "bed")         # (a floor over it, a bed on it)
    sim.set_block(a.x, a.y, z0 + 5, "plank")            # (and you up on that floor)
    a.z = z0 + 5
    night(sim)
    assert sim.height(a) == z0 + 5 and sim.world.block(x, y) == "bed", (sim.height(a), sim.world.block(x, y))
    act = lie(sim, a)
    assert act.result["ok"] and act.result["slept"] is True and a.spawn == [x, y, z0 + 5], str((act.result, a.spawn))
    down = events(a, "down")
    assert [(e["dx"] + a.x, e["dy"] + a.y, e["z"]) for e in down] == [(x, y, z0 + 5)], down   # (the one upstairs, told
    #                                                     apart from the land's bed on its tile by its height: #676)


def test_after_dying_you_wake_beside_a_land_bed_at_its_height_wherever_you_died(world):
    """A bed of the land is where you wake (#666): beside it, at its height. The body kept the height it died at, so
    on a tile with a tunnel under its land you woke on the land when you died up high and in the tunnel when you died
    down low."""
    sim, a = world
    bx, y, z0 = a.x + 1, a.y, sim.height(a)
    round_ = [(x, yy) for x in range(a.x - 1, a.x + 4) for yy in range(y - 1, y + 2)]
    for x, yy in round_:                                # (the land round the bed up 2, the bed on it...)
        sim.world.set(x, yy, level=z0 + 2)
    sim.world.set(bx, y, block="bed")
    for x, yy in round_:                                # (...and a tunnel under all of it at your old height)
        sim.world.set_cell(x, yy, z0 + 1, False)
    assert sim.world.stands(bx, y) == z0 + 2 and sim.world.surfaces(bx - 1, y) == [z0, z0 + 2], sim.world.surfaces(bx - 1, y)
    a.spawn = [bx, y]
    for died_at in (z0 + 2, z0):                        # (up on the land, then down in the tunnel)
        a.z = died_at
        sim.kill_agent(a, "dev", None)
        assert sim.height(a) == sim.world.stands(bx, y) == z0 + 2, (died_at, (a.x, a.y, a.z), sim.height(a), sim.world.surfaces(a.x, a.y))


def upstairs_over(sim, a, block):
    """An empty built floor east of you over the land's own `block`, and you up on a floor beside it."""
    x, y, z0 = a.x + 1, a.y, sim.height(a)
    sim.world.set(x, y, block=block)
    sim.set_block(x, y, z0 + 5, "plank")
    sim.set_block(a.x, a.y, z0 + 5, "plank")
    a.z = z0 + 5
    assert sim.height(a) == z0 + 5
    return x, y, z0


def test_a_land_bed_under_an_empty_floor_upstairs_is_not_slept_in(world):
    """Upstairs over a bed of the land, nothing on the floor east (#670's review): the sleep reaches the floor and finds
    no bed on it; it does not go down through the floor to the land's bed."""
    sim, a = world
    upstairs_over(sim, a, "bed")
    night(sim)
    act = lie(sim, a)
    assert not act.result["ok"] and a.spawn is None, str((act.result, a.spawn))


def test_a_land_chest_under_a_floor_upstairs_is_behind_it(world):
    """A chest of the land under the floor east of you, upstairs: the floor stands between, it is not opened through it
    (only the sleep reaches what is on a floor; a chest is the land's, #670's review)."""
    sim, a = world
    upstairs_over(sim, a, "chest")
    act = sim.submit(a, "take", {"dir": "E", "list": True})
    for _ in range(12):
        sim.step()
    assert not act.result["ok"] and act.result["error"] == "out_of_range", str(act.result)
