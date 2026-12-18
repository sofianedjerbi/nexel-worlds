"""The sheep (#414): a grazer that gives wool. Shorn by hand, it goes bare until its fleece is back; the wool clothes
are made of wool."""

from helpers import run

from nexel_worlds.sim.constants import SHEAR_EVERY, SHEAR_WOOL, sec
from nexel_worlds.sim.entities import CREATURES, Creature
from nexel_worlds.views import Views
from nexel_worlds.wearables import WEAR_RECIPES


def sheep_beside(s, a):
    c = Creature(s.next_creature, "sheep", a.x + 1, a.y, CREATURES["sheep"]["hp"])
    s.next_creature += 1
    s.creatures[c.id] = c
    return c


def seen(s, a, c):
    page = Views()
    page.sim = s
    return next(e for e in page.entities_in(a.x - 4, a.y - 4, 9, 9) if e.get("id") == c.id and e["kind"] == "sheep")


def test_a_sheep_is_shorn_for_wool_and_its_fleece_grows_back(world):
    s, a = world
    c = sheep_beside(s, a)
    assert "shorn" not in seen(s, a, c)
    r = run(s, a, "shear", {"target": c.id})
    assert r["ok"] and r["got"] == {"wool": SHEAR_WOOL} and a.count("wool") == SHEAR_WOOL, str(r)
    assert seen(s, a, c)["shorn"] is True                                  # the page draws it bare
    r = run(s, a, "shear", {"target": c.id})
    assert r["error"] == "not_ready" and a.count("wool") == SHEAR_WOOL, str(r)
    assert r["data"]["ready_at"] == c.milked + sec(SHEAR_EVERY), str(r)    # (when its fleece is back: as data)
    s.tick = r["data"]["ready_at"]                                         # its fleece is back
    assert "shorn" not in seen(s, a, c)
    assert run(s, a, "shear", {"target": c.id})["ok"] and a.count("wool") == 2 * SHEAR_WOOL


def test_only_a_sheep_is_shorn(world):
    s, a = world
    cow = Creature(s.next_creature, "cow", a.x + 1, a.y, 6)
    s.creatures[cow.id] = cow
    r = run(s, a, "shear", {"target": cow.id})
    assert r["error"] == "bad_target" and a.count("wool") == 0, str(r)


def test_a_bare_sheep_leaves_no_wool(world):
    s, a = world
    s.luck = 100                                                           # every line of its drops is sure
    c = sheep_beside(s, a)
    assert run(s, a, "shear", {"target": c.id})["ok"]
    left = []
    s.listeners.append(lambda e: e["type"] == "creature_died" and left.append(e["drops"]))
    s.kill_creature(c, a)
    assert len(left) == 1 and "meat" in left[0] and "wool" not in left[0], str(left)
    fleeced = sheep_beside(s, a)                                           # one with its fleece leaves it
    s.kill_creature(fleeced, a)
    assert "wool" in left[1], str(left)


def test_the_wool_clothes_are_made_of_wool():
    assert WEAR_RECIPES["wool_beanie"] == {"wool": 3} and WEAR_RECIPES["wool_sweater"] == {"wool": 6}


def test_sheep_come_in_herds_and_eat_at_the_trough():
    from nexel_worlds.sim.constants import FARM
    from nexel_worlds.sim.spawning import HERD, PASSIVE
    assert "sheep" in FARM and "sheep" in PASSIVE and HERD["sheep"] == (2, 3)
