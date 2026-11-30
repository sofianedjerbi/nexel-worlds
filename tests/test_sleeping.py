"""Sleeping (#502, sim/sleeping.py): you lie in a bed at night, and the night passes when more than the game rule
`sleep_share` of the players in the world lie in one."""

from helpers import run

from nexel_worlds.sim import Creature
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


def lie(sim, a, ticks=12):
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
    r = run(sim, a, "sleep", {"dir": "E"})
    assert r["slept"] is False and r["why"] == "prowl" and a.id not in sim.lying, r


def test_a_bed_someone_lies_in_is_taken(world):
    sim, a = world
    b = player(sim, "Bo", 2)                              # (the bed is between them)
    player(sim, "Cy", 12)
    bed(sim, a); night(sim)
    lie(sim, a)
    r = run(sim, b, "sleep", {"dir": "W"})
    assert r["error"] == "bed_taken" and r["data"]["name"] == "Ash", r
