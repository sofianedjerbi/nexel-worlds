"""Recorded sessions (#604): what a person did and saw, in the form an agent's play has, so the two can be compared
(nexel-agent#179: a classifier telling an agent's play from people's, AUC 0.5 = indistinguishable).

Opt-in per account, never on by default: an account is recorded when saves/<world>/record.txt has a line for it
("<account>", or "<account> chat" to keep what it said too; read when the server starts). Only people who came by
ticket (gate.py) can be, never an AI player. One file per session, saves/<world>/sessions/<who>/<date>.jsonl.gz, one
JSON record a line: `who` is a hash of the account (salted by record.salt, made with the world), never its name.

    {"k":"start","t":tick,"ts":epoch}                    session opened
    {"k":"act","t","tool","args"}                        a tool call the client sent (say/shout text only if opted in)
    {"k":"res","t","tool","ok","error"}                  what the game answered
    {"k":"obs","t","obs":{...}}                          what observe() gives this player (the dict an agent gets), after
                                                         each call and at most once every OBS_EVERY ticks while it looks about
    {"k":"away","t","away":bool}                         the page hidden or shown again (idle minutes from active ones)
    {"k":"end","t","ts"}                                 session closed"""

import gzip
import hashlib
import json
import secrets
import time
from pathlib import Path

OBS_EVERY = 20          # ticks (2 s): the most often a look is kept when nothing was asked
SPOKEN = ("say", "shout")
FLUSH_EVERY = 25        # records between flushes to disk (a crash loses at most these)


class Recorder:
    def __init__(self, sim, world_dir: Path):
        self.sim, self.dir = sim, Path(world_dir)
        self.opted: dict[str, bool] = {}                     # account -> keeps chat too
        file = self.dir / "record.txt"
        for ln in file.read_text().splitlines() if file.exists() else []:
            words = ln.split("#")[0].split()
            if words:
                self.opted[words[0]] = words[1:2] == ["chat"]

    def who(self, account: str) -> str:
        salt = self.dir / "record.salt"
        if not salt.exists():
            salt.write_text(secrets.token_hex(16))
        return hashlib.sha256((salt.read_text().strip() + account).encode()).hexdigest()[:16]

    def open(self, agent, account):
        """The session of a player who came in, or None: no account (an AI player), or not opted in."""
        if not account or account not in self.opted:
            return None
        return Session(self, agent, self.dir / "sessions" / self.who(account), self.opted[account])


class Session:
    def __init__(self, rec: Recorder, agent, folder: Path, chat: bool):
        self.sim, self.agent, self.chat, self.last, self.n = rec.sim, agent, chat, -OBS_EVERY, 0
        folder.mkdir(parents=True, exist_ok=True)
        self.out = gzip.open(folder / (time.strftime("%Y-%m-%dT%H%M%S") + ".jsonl.gz"), "wt")
        self.write("start", ts=round(time.time()))

    def write(self, k: str, **kw):
        self.out.write(json.dumps({"k": k, "t": self.sim.tick, **kw}, separators=(",", ":")) + "\n")
        self.n += 1
        if self.n % FLUSH_EVERY == 0:
            self.out.flush()

    def look(self, every: int = 0):
        """What it sees now (observe, its events kept for the game to tell it): at most once per `every` ticks."""
        if self.sim.tick - self.last >= every:
            self.last = self.sim.tick
            self.write("obs", obs=self.sim.observe(self.agent, consume_events=False))

    def act(self, tool: str, args: dict):
        self.look()
        self.write("act", tool=tool, args={k: v for k, v in args.items() if self.chat or tool not in SPOKEN})

    def result(self, tool: str, ok: bool, error=None):
        self.write("res", tool=tool, ok=ok, **({"error": error} if error else {}))
        self.look()

    def away(self, away: bool):
        self.write("away", away=away)

    def close(self):
        self.write("end", ts=round(time.time()))
        self.out.close()
