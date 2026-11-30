"""A world's game rules (#501): named settings with a default, kept in the world's save, read by the sim where it
decides and set by an admin (`/gamerule`, admin_cmds.py). Only a rule that was set is stored (meta `rules`): one
left alone follows its default, also when a later version changes it.

A new rule is a line of RULES; the sim reads it with `self.rules.get(name)`."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    default: float
    lo: float
    hi: float
    desc: str


RULES = {
    "sleep_share": Rule(0.5, 0.0, 1.0, "the night passes when more than this share of the players in the world lie in a bed"),
}


class GameRules:
    def __init__(self, store):
        self.store = store
        self.changed = {k: v for k, v in (store.get_meta("rules", {}) or {}).items() if k in RULES}   # (a rule a later version dropped is left out)

    def get(self, name: str) -> float:
        return self.changed.get(name, RULES[name].default)

    def set(self, name: str, value: float | None) -> float:
        """Sets a rule (None: back to its default) and returns what it is now. A value out of its range: ValueError."""
        r = RULES[name]
        if value is None:
            self.changed.pop(name, None)
        elif not r.lo <= value <= r.hi:                      # (also refuses nan)
            raise ValueError(f"{name} is from {r.lo:g} to {r.hi:g}")
        else:
            self.changed[name] = value
        self.store.set_meta("rules", self.changed)
        return self.get(name)
