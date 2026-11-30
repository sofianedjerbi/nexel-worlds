"""A stamp over the far land stays as stamped while the world ticks in lockstep (#615: far_things' meadow, laid over the
far land, read back as the generated land on the server itself, 3 runs in 4 on main since #303). far_things' ops replayed
on a fresh world, at the server, with no browser: a join's day jump, lockstep, the far land prefetched as a page's far
asks bring it in, a stamp from the far land's edge (chunk row -4, past unload_far's 3 chunks from you) down to you, then
the page's dev_step ticks, the stamped tiles read every tick; every set_tile that touches them written down."""

import asyncio

import pytest

from nexel_worlds import world as world_mod
from nexel_worlds.devtools import dev_op
from nexel_worlds.server import GameServer

ROWS, COLS = 130, 13


def replay(tmp_path, threads: bool, pending: bool, ticks: int = 400):
    """far_things' ops on a fresh world -> (the stamped tiles not as stamped after each tick: [(tick, x, y, now)], the
    set_tile calls on them after the stamp: [(tick, x, y, cause)], where the stamp began)."""
    world_mod.THREADS = threads
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim = gs.sim
    a = sim.login("Pip", "t")
    page, wrong, writes = object(), [], []
    x0, y0 = a.x - 6, a.y - ROWS
    mine = {(x0 + i, y0 + j) for i in range(COLS) for j in range(ROWS)}
    set0, laid = sim.set_tile, [False]

    def set_tile(x, y, *args, **kw):
        if laid[0] and (x, y) in mine:
            writes.append((sim.tick, x, y, kw.get("cause")))
        return set0(x, y, *args, **kw)
    sim.set_tile = set_tile

    async def play():
        loop = asyncio.create_task(gs.tick_loop())
        dev_op(sim, a, "dev_time", {"phase": .3})                     # (a join: the world sent on to the morning, a day on)
        t = gs.lockstep(page, {"on": True})["tick"]
        dev_op(sim, a, "dev_creatures", {"clear": 120})
        if pending:                                                   # (the page's far asks: those chunks being made off the tick)
            for cy in range(y0 >> 5, (a.y >> 5) + 1):
                for cx in range(x0 >> 5, (x0 + COLS - 1 >> 5) + 1):
                    sim.world.prefetch(cx, cy)
        dev_op(sim, a, "dev_stamp", {"x": x0, "y": y0, "rows": ["." * COLS] * ROWS, "levels": []})
        laid[0] = True
        assert all(sim.world.char(x, y) == "." and sim.world.level(x, y) == 0 for x, y in mine)     # (laid, every tile of it)
        t0 = t
        for k in range(1, ticks + 1):
            t = (await gs.step(page, {"to": t + 1}))["tick"]
            for x, y in sorted(mine):
                if sim.world.char(x, y) != "." or sim.world.level(x, y) != 0:
                    wrong.append((t, x, y, sim.world.char(x, y)))
            if wrong:
                break
        assert wrong or t >= t0 + ticks, (t0, t)                       # (and the world ticked that many times)
        gs.lockstep(page, {"on": False})
        gs.stopping.set()
        await loop
    try:
        asyncio.run(play())
    finally:
        gs.sim.close()
        world_mod.THREADS = True
    return wrong, writes, (x0, y0, a.x, a.y)


@pytest.mark.parametrize("threads", [True, False], ids=["threads", "no-threads"])
@pytest.mark.parametrize("pending", [False, True], ids=["loaded", "prefetching"])
def test_a_stamp_over_the_far_land_stays_while_the_world_ticks_in_lockstep(tmp_path, threads, pending):
    wrong, writes, at = replay(tmp_path, threads, pending)
    said = f"stamp from {at[:2]}, you at {at[2:]}; not as stamped: {wrong[:8]}; set_tile on them after it: {writes[:8]}"
    assert not wrong and not writes, said
