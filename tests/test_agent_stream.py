"""An agent can make its view from the world's stream (#624): the rules it is made with come in the hello, the land in
`region`, the bodies, items and events in the ticks of a `watch` on its own socket. What observe sends is the reference:
made again from the stream alone, its grid's land, its heights, in_cave and its signs are the same."""

import asyncio
import json

from nexel_worlds import tiles as T
from nexel_worlds.cells import LOW as CELL_LOW
from nexel_worlds.cells import col_top, runs_col
from nexel_worlds.devtools import dev_op
from nexel_worlds.server import GameServer
from nexel_worlds.sim import observe as O
from nexel_worlds.sim.constants import VIEW_R
from nexel_worlds.sim.specs import LEGEND


def test_the_rules_an_agent_s_view_is_made_with_are_in_the_hello():
    from nexel_worlds.server import RULES_TABLE as R
    assert R["view"] == VIEW_R and R["lead"] == T.LEAD and R["legend"] == LEGEND and R["ores_seen"] == O.ORES_SEEN
    assert R["chars"]["you"] == O.YOU and R["chars"]["items"] == O.ITEMS and R["chars"]["water"] == O.WATER and R["chars"]["agent"] == O.AGENT
    assert R["height_chars"] == {"low": O.LOW, "high": O.HIGH} and R["reach"] == T.REACH and "layer" in R and "wide" in R
    from nexel_worlds.sim.climbing import STAIRS
    assert R["stairs"] == STAIRS


def stream(gs, a, ops):
    """`ops` on an agent socket of `a` (after its hello), a tick made and sent after them -> every message it got."""
    got = []

    class Ws:
        request = type("R", (), {"path": "/agent", "headers": {}})()
        remote_address = ("127.0.0.1", 0)

        async def send(self, m):
            got.append(json.loads(m))

        async def close(self, *x):
            pass

        def __aiter__(self):
            async def it():
                for i, m in enumerate([{"op": "hello", "name": a.name, "token": "tok"}, *ops]):
                    yield json.dumps({"id": i, **m})
                    await asyncio.sleep(0)
                gs.push_ticks()                                   # (a tick: what the watch sends)
                await asyncio.sleep(0.01)
            return it()
    asyncio.run(gs.agent_session(Ws()))
    return got


def test_an_agent_s_view_made_from_its_stream_is_observe_s(tmp_path):
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim = gs.sim
    a = sim.login("Ash", "tok")
    R, x0, y0 = VIEW_R, a.x - VIEW_R, a.y - VIEW_R
    dev_op(sim, a, "dev_stamp", {"x": a.x + 2, "y": a.y - 4, "rows": ["...."] * 3, "levels": ["3333", "3443", "3333"]})   # (a hill)
    dev_op(sim, a, "dev_col", {"tiles": [[a.x - 3, a.y + 2]], "col": [1, 3, 6]})   # (a cave: land over a floor)
    sim.world.set_meta(a.x - 2, a.y, {"text": "keep out", "by": "Ash"})
    sim.world.set_meta(a.x + R + 5, a.y, {"text": "far off", "by": "Ash"})      # (past the view: neither observe nor the stream tells it)
    sim.add_items(a.x + 1, a.y + 1, {"wood": 2})
    w = 2 * R + 1
    got = stream(gs, a, [{"op": "watch", "x": x0, "y": y0, "w": w, "h": w}, {"op": "region", "x": x0, "y": y0, "w": w, "h": w}])
    hello, region = got[0], next(m for m in got if m.get("rows"))
    tick = next(m for m in got if m.get("type") == "tick")
    assert hello["rules"]["view"] == VIEW_R
    obs = sim.observe(a, consume_events=False)
    sea, cols = region["sea"], {int(k): runs_col(v) for k, v in region["cols"].items()} if "cols" in region else {}

    def level(i, j):
        return ord(region["levels"][j][i]) - sea

    def top(i, j):                                          # (sim/storeys.py top_seen: the level, or the land's top over a cave)
        k = j * w + i
        return max(level(i, j), col_top(cols[k])) if k in cols else level(i, j)
    me = next(e for e in tick["entities"] if e.get("kind") == "agent" and e["id"] == a.id)
    inside = R * w + R in cols and bool(cols[R * w + R] >> (me["z"] - CELL_LOW + 1))   # (sim/bodies.py in_cave: land over your head)
    assert inside == obs["self"]["in_cave"]
    heights = ["".join(O.height_char(level(i, j) if inside else top(i, j)) for i in range(w)) for j in range(w)]
    assert heights == obs.get("heights", ["0" * w] * w), (heights, obs.get("heights"))
    bodies = {O.YOU, O.ITEMS, O.WATER, "P", *hello["rules"]["chars"]["bodies"].values()}     # (the grid's own chars, over the land's)
    lands = {(i, j) for j in range(w) for i in range(w) if obs["grid"][j][i] not in bodies}
    assert all(region["rows"][j][i] == obs["grid"][j][i] for i, j in lands if region["rows"][j][i] not in "Zz"), "the land's chars"
    assert "signs" not in region                            # (a region is the land: a sign's text is not, wherever it is)
    near = sorted(((x - a.x, y - a.y, t) for x, y, t in tick["signs"]), key=lambda s: (abs(s[0]) + abs(s[1]), s[1], s[0]))   # (observe's order)
    assert near[:10] == [(s["dx"], s["dy"], s["text"]) for s in obs["signs"]]
    screen = asyncio.Queue()                                 # (a screen's watch: no sign's text, as before: its player reads the one beside it)
    gs.spectators[screen] = (x0, y0, w, w)
    gs.push_ticks()
    assert "signs" not in json.loads(screen.get_nowait()) and "far off" not in json.dumps(tick)
    del gs.spectators[screen]
    assert me["z"] == sim.height(a) and [p[:2] for p in tick["items"]] == [[a.x + 1, a.y + 1]]
    assert gs.spectators == {} and gs.players == {}          # (the socket gone: its stream with it)
    gs.sim.close()



def test_me_is_your_body_as_observe_says_it_and_nothing_of_the_land(tmp_path):
    """(#643) One interface for players and agents: the page and an agent read their own body with `me`, observe's own
    tick, time, self and events, and nothing of the land or who is round you (those are the screen's: watch, region,
    ticks). It hands over the events heard since it was last asked, as observe did."""
    gs = GameServer(tmp_path / "w", seed=3, dev=True)
    sim = gs.sim
    a = sim.login("Ash", "tok")
    a.add("wood", 3)
    a.events.append({"tick": sim.tick, "type": "said", "text": "hi"})
    want = sim.observe(a, consume_events=False)
    got = stream(gs, a, [{"op": "me"}])
    me = next(m for m in got if m.get("id") == 1)
    assert me.get("ok", True) and set(me["me"]) == {"tick", "time", "self", "events"}, f"me's keys: {sorted(me.get('me', me))}"
    assert me["me"]["self"] == json.loads(json.dumps(want["self"])), f"me: {me['me']['self']}; observe: {want['self']}"
    assert me["me"]["events"] == json.loads(json.dumps(want["events"])) and me["me"]["tick"] == want["tick"], f"{me['me']['events']}; {want['events']}"
    assert a.events == [], f"heard, not handed over: {a.events}"
