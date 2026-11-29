"""A world's game rules (#501, sim/gamerules.py): their defaults, that an admin sets them and nobody else, that a
wrong word changes nothing, and that the save keeps what was set."""

import pytest

from nexel_worlds.sim.gamerules import RULES


@pytest.fixture
def gs(tmp_path):
    from nexel_worlds.server import GameServer
    s = GameServer(tmp_path / "w", seed=3, admins=["Boss"])
    yield s
    s.sim.close()


def test_a_rule_left_alone_is_its_default_and_every_default_is_in_its_range(gs):
    for name, r in RULES.items():
        assert gs.sim.rules.get(name) == r.default and r.lo <= r.default <= r.hi, name
    assert gs.sim.rules.get("sleep_share") == 0.5
    assert gs.sim.store.get_meta("rules") is None            # (nothing set: nothing stored)


def test_an_admin_sees_and_sets_a_rule_and_a_player_does_not(gs):
    boss, joe = gs.sim.login("Boss", "t", "human"), gs.sim.login("Joe", "t", "human")
    assert gs.admin.run(joe, "/gamerule sleep_share 1") == {"ok": False, "text": "You can't do that"}
    assert gs.sim.rules.get("sleep_share") == 0.5
    assert "gamerule" not in [c["name"] for c in gs.admin.cmds(joe)["cmds"]]
    mine = gs.admin.cmds(boss)
    assert mine["rules"] == list(RULES) and next(c for c in mine["cmds"] if c["name"] == "gamerule")["args"] == ["rule"]
    seen = gs.admin.run(boss, "/gamerule")
    assert seen["ok"] and all(f"**{n}** {RULES[n].default:g}" in seen["text"] for n in RULES), seen
    assert gs.admin.run(boss, "/gamerule sleep_share 0.25") == {"ok": True, "text": "sleep_share set to 0.25"}
    assert gs.sim.rules.get("sleep_share") == 0.25
    one = gs.admin.run(boss, "/gamerule sleep_share")
    assert one["ok"] and one["text"].startswith("**sleep_share** 0.25 (default 0.5)"), one
    assert gs.admin.run(boss, "/gamerule sleep_share default") == {"ok": True, "text": "sleep_share set to 0.5"}
    assert gs.sim.rules.get("sleep_share") == 0.5 and gs.sim.store.get_meta("rules") == {}


@pytest.mark.parametrize("line, says", [
    ("/gamerule sleep_share 1.5", "sleep_share is from 0 to 1"),
    ("/gamerule sleep_share -0.1", "sleep_share is from 0 to 1"),
    ("/gamerule sleep_share nan", "sleep_share is from 0 to 1"),
    ("/gamerule sleep_share half", "half is no number"),
    ("/gamerule sheep_share 1", "No rule called sheep_share (the rules: " + ", ".join(RULES) + ")"),
])
def test_a_wrong_word_is_refused_and_the_rule_stays(gs, line, says):
    boss = gs.sim.login("Boss", "t", "human")
    gs.admin.run(boss, "/gamerule sleep_share 0.75")
    assert gs.admin.run(boss, line) == {"ok": False, "text": says}
    assert gs.sim.rules.get("sleep_share") == 0.75


def test_the_save_keeps_a_rule_that_was_set_and_drops_one_it_no_longer_knows(tmp_path):
    from nexel_worlds.sim import Simulation
    sim = Simulation(tmp_path / "w", seed=3)
    sim.rules.set("sleep_share", 1.0)
    sim.store.set_meta("rules", {**sim.store.get_meta("rules"), "a_rule_of_old": 3})
    sim.close()
    again = Simulation(tmp_path / "w")
    assert again.rules.get("sleep_share") == 1.0 and again.rules.changed == {"sleep_share": 1.0}
    again.close()
