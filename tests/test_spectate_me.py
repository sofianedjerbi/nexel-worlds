"""A screen says whose it is (`me`) and hears what that player hears (#627): its message's own `id` (sendSpec's count) took
the place of the player's, every screen was the second agent's, and a player 300 tiles off heard the Nyxwing's entrance."""

import asyncio
import json

from nexel_worlds.server import GameServer


def test_a_screen_is_the_agent_it_says_not_its_messages_count(tmp_path):
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim = gs.sim
    a, b = sim.login("Pip", "t"), sim.login("Lark", "t")
    seen = []

    class Ws:
        request = type("R", (), {"path": "/spectate", "headers": {}})()
        remote_address = ("127.0.0.1", 0)

        async def send(self, m):
            pass

        def __aiter__(self):
            async def it():
                yield json.dumps({"op": "me", "agent": b.id, "id": a.id})   # (the message's own id: what sendSpec counts)
                await asyncio.sleep(0)
                seen.extend(gs.players.values())
            return it()

    asyncio.run(gs.spectate(Ws()))
    gs.sim.close()
    assert a.id != b.id and seen == [b.id], (a.id, b.id, seen)
