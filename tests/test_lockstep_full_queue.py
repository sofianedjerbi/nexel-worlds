"""In lockstep, the tick a page asks for comes to it even when its queue is full (#681): test_e2e_hd_sky's stamp, 81 by
130 tiles, filled the page's queue at once (2000, views.py QUEUE_MAX), the tick it then asked for was dropped,
and page and world each waited on the other for ever ("the page made no frame in 30 s"). The page's ops replayed at the
server, no browser: a join's day jump, lockstep, the page's ask, that test's two stamps, then the tick asked for."""

import asyncio
import json

from nexel_worlds.devtools import dev_op
from nexel_worlds.server import GameServer
from nexel_worlds.views import QUEUE_MAX


def lev(t, i):
    """test_e2e_hd_sky's hill of steps and its mountain."""
    if 40 <= t <= 64 and 5 <= i <= 25:
        return max(0, 30 - 2 * max(abs(i - 15), abs(t - 52)))
    return max(0, min(6, (t - 10) // 2 + 1, 6 - (t - 26) // 2)) if 10 <= t < 38 else 0


def test_the_tick_asked_for_comes_through_a_full_queue(tmp_path):
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim, page, said = gs.sim, object(), []
    a = sim.login("Pip", "t")
    q: asyncio.Queue = asyncio.Queue()

    async def play():
        loop = asyncio.create_task(gs.tick_loop())
        try:
            dev_op(sim, a, "dev_time", {"phase": .3})
            gs.spectators[q] = (a.x - 21, a.y - 19, 42, 38)                  # (the page's view round you)
            t = gs.lockstep(page, {"on": True})["tick"]
            asked = asyncio.create_task(gs.step(page, {"to": t + 1}))
            ch = lambda v: str(v) if v < 10 else chr(55 + v)                # noqa: E731
            dev_op(sim, a, "dev_stamp", {"x": a.x - 40, "y": a.y - 100, "rows": ["." * 81] * 100,
                                         "levels": ["".join(ch(lev(r, i)) for i in range(-40, 41)) for r in range(100, 0, -1)]})
            dev_op(sim, a, "dev_stamp", {"x": a.x - 40, "y": a.y, "rows": ["." * 81] * 30})
            full = q.qsize()
            got = (await asyncio.wait_for(asked, 10))["tick"]
            while not q.empty():
                m = json.loads(q.get_nowait())
                if m["type"] == "tick":
                    said.append(m["tick"])
            return t, full, got
        finally:
            gs.lockstep(page, {"on": False})
            gs.stopping.set()
            loop.cancel()

    t, full, got = asyncio.run(play())
    assert full >= QUEUE_MAX, f"the stamp left {full} messages in the queue, not the {QUEUE_MAX} that drop a tick: this replay no longer fills it"
    assert got == t + 1 and t + 1 in said, f"asked for tick {t + 1}, the world at {got}; the page's queue ({full} before it) had the ticks {said}"
