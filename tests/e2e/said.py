"""What the test server said (its log, conftest.py: game.SERVER_LOG), for a red's words: a player who did not get in
(game.py join), a dev op not done (game.py rpc), a stamp's tiles that never came (waits.py stamped)."""


def server_said(path, name=None) -> list[str]:
    """The log's lines on `name` (a player) and anything that went wrong in it, then its last words."""
    if not path or not path.exists():
        return []
    lines = path.read_text(errors="replace").splitlines()
    return ([ln[:200] for ln in lines if (name and name in ln) or "Traceback" in ln or "ERROR" in ln or "Error" in ln or "WARNING" in ln][-12:]
            + ["...the log's end:"] + [ln[:160] for ln in lines[-14:]])
