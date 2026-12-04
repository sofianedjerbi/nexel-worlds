"""An agent's own socket that watches (#633's `watch`) is not a screen, and is told of the land's changes only as far as its
regions reach round what it watches (#636, from t8's review: a stream agent stopped what spawns round it, and got every
tile changed in the world in the same queue as its replies)."""

import asyncio
import json

from nexel_worlds.server import GameServer
from nexel_worlds.stream_land import ROUND


def test_an_agent_s_watch_is_no_screen_and_hears_the_land_only_within_its_reach(tmp_path):
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    rect = (0, 0, 21, 21)
    mine, page = asyncio.Queue(), asyncio.Queue()
    gs.spectators[mine], gs.agent_watch = rect, {mine}
    gs.spectators[page] = rect
    assert gs.sim.screens() == [rect]                       # (the page's watch only: nothing comes or goes there)
    near, far = (21 + ROUND - 1, 5), (21 + ROUND + 100, 5)
    for x, y in (near, far):
        gs._broadcast({"type": "tile", "x": x, "y": y})
    gs._broadcast({"type": "water", "x": far[0], "y": far[1], "cells": [[far[0], far[1], 0, 1], [near[0], near[1], 0, 1]]})
    got = lambda q: [(e["ev"]["type"], e["ev"]["x"]) for e in map(json.loads, iter(lambda: q.get_nowait() if not q.empty() else None, None))]
    assert got(mine) == [("tile", near[0]), ("water", far[0])], "an agent: within its reach, a water whose cells reach it"
    assert got(page) == [("tile", near[0]), ("tile", far[0]), ("water", far[0])], "a page: every change of the land, as before"
    gs.sim.close()
