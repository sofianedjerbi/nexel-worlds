"""Recorded sessions (#604): an account that opted in has what it did and saw written next to the save, in the form an
agent's play has; nobody else is recorded, and what was said is kept only when the account asked for it."""

import asyncio
import gzip
import json
from pathlib import Path

from nexel_worlds.recorder import Recorder
from nexel_worlds.server import GameServer


def session(tmp_path, record, account="ash@example.com", ops=(), name="w", sent=None):
    """A person's socket (through a gate that knows `account`) doing `ops`, the world's ticks made between them ->
    (the world dir, the records of the session's file or None)."""
    world = tmp_path / name
    world.mkdir(exist_ok=True)
    (world / "record.txt").write_text(record)
    gs = GameServer(world, seed=3)
    gs.gate = type("G", (), {"who": lambda self, msg, host: account, "url": ""})() if account else None

    class Ws:
        request = type("R", (), {"path": "/agent", "headers": {}})()
        remote_address = ("127.0.0.1", 0)

        async def send(self, m):
            if sent is not None:
                sent.append(json.loads(m))

        async def close(self, *x):
            pass

        def __aiter__(self):
            async def it():
                for i, m in enumerate([{"op": "hello", "name": "Ash", "token": "tok"}, *ops]):
                    yield json.dumps({"id": i, **m})
                    for _ in range(40):                           # (a long tick count: observe's gap, each call answered)
                        gs.sim.step()
                    await asyncio.sleep(0)
            return it()
    asyncio.run(gs.agent_session(Ws()))
    files = list((world / "sessions").rglob("*.jsonl.gz"))
    return world, ([json.loads(ln) for ln in gzip.open(files[0], "rt")] if files else None)


OPS = [{"op": "act", "tool": "say", "args": {"text": "hello there"}}, {"op": "away", "away": True},
       {"op": "act", "tool": "dig", "args": {"dir": "N"}}]


def test_an_account_that_opted_in_has_its_calls_results_looks_and_away_time_written(tmp_path):
    world, recs = session(tmp_path, "ash@example.com\n", ops=OPS)
    kinds = [r["k"] for r in recs]
    assert kinds[0] == "start" and kinds[-1] == "end", kinds
    acts = [r for r in recs if r["k"] == "act"]
    assert [a["tool"] for a in acts] == ["say", "dig"] and acts[1]["args"] == {"dir": "N"}, acts
    assert [r["tool"] for r in recs if r["k"] == "res"] == ["say", "dig"], kinds
    obs = next(r for r in recs if r["k"] == "obs")["obs"]
    assert {"self", "tick", "events"} <= set(obs) and "grid" in obs, sorted(obs)
    assert [r["away"] for r in recs if r["k"] == "away"] == [True], kinds
    assert all("t" in r for r in recs)


def test_what_was_said_is_not_kept_unless_the_account_asked(tmp_path):
    _, plain = session(tmp_path, "ash@example.com\n", ops=OPS)
    assert next(r for r in plain if r["k"] == "act")["args"] == {}, "chat text kept without opt-in"
    _, chat = session(tmp_path, "ash@example.com chat\n", ops=OPS, name="w2")
    assert next(r for r in chat if r["k"] == "act")["args"] == {"text": "hello there"}


def test_the_file_never_holds_the_account(tmp_path):
    world, recs = session(tmp_path, "ash@example.com\n", ops=OPS)
    path = next((world / "sessions").rglob("*.jsonl.gz"))
    assert "ash@example.com" not in str(path) and "ash@example.com" not in gzip.open(path, "rt").read()


def test_an_account_not_opted_in_and_an_ai_player_are_not_recorded(tmp_path):
    assert session(tmp_path, "someone@else.com\n", ops=OPS)[1] is None
    assert session(tmp_path, "ash@example.com\n", account=None, ops=OPS, name="w2")[1] is None


def test_the_recorded_person_is_told_at_login_and_nobody_else_is(tmp_path):
    sent = []
    session(tmp_path, "ash@example.com\n", ops=OPS, sent=sent)
    hello = next(m for m in sent if m.get("agent"))                    # (the reply to hello, which names the body)
    assert hello["recorded"] is True, hello
    other = []
    session(tmp_path, "someone@else.com\n", ops=OPS, name="w2", sent=other)
    assert "recorded" not in next(m for m in other if m.get("agent"))
    page = (Path(__file__).parent.parent / "src/nexel_worlds/web/js")
    assert "RECORDED = !!r.recorded" in (page / "agent.js").read_text()                 # the page says so at login...
    assert "This session is recorded" in (page / "menu.js").read_text()                 # ...and in Settings


def test_other_people_in_a_look_are_a_salted_hash_and_their_words_only_if_they_opted_into_chat(tmp_path):
    for bob_chat, kept in (("", False), (" chat", True)):
        world = tmp_path / f"s{bob_chat.strip()}"
        world.mkdir()
        sim = GameServer(world, seed=3).sim
        ash, bob = sim.enter("ash", "Ash", "t1"), sim.enter("bob", "Bobby", "t2")
        bob.x, bob.y, bob.online, ash.online = ash.x + 1, ash.y, True, True
        rec = Recorder(sim, world)
        rec.opted.update({"ash": True, "bob": bool(bob_chat)})          # (the recorded player keeps chat; the speaker may not)
        ses = rec.open(ash, "ash")
        sim.emit("say", bob.x, bob.y, z=sim.height(bob), **{"from": "Bobby"}, text="secret words")
        ses.look()
        ses.close()
        text = gzip.open(next((world / "sessions").rglob("*.jsonl.gz")), "rt").read()
        assert "Bobby" not in text, "another person's name in the file"
        assert rec.hashed("Bobby") in text and '"name":"Ash"' in text      # (the same salted hash; its own name in clear)
        assert '"type":"say"' in text                                       # (that a line was said stays)
        assert ("secret words" in text) is kept, (bob_chat, "what another said")
