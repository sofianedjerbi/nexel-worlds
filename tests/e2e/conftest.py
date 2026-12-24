"""End-to-end fixtures: a fresh server on a temporary world, Chrome, and a player who has just woken up.

Run with `uv run pytest -m e2e` (needs Google Chrome). Every test fails on any page error.
"""

import contextlib
import os
import shlex
import socket
import subprocess
import sys
import time
import zlib
from pathlib import Path

import clock
import pytest
from game import Game, new_name
import pages
from pages import Pages
from quick import QUICK
from said import server_said

ROOT = Path(__file__).parents[2]
# The sounds are built files, not in git (tools/build_audio.py; the demo's test builds them): a new worktree has none.
# A test that waits for them says so at once (one waited a minute for them, twice).
SOUNDS = (ROOT / "src" / "nexel_worlds" / "web" / "audio" / "sfx.json").exists()
needs_sounds = pytest.mark.skipif(not SOUNDS,
                                  reason="no sounds built: uv run python tools/build_audio.py")


def pytest_collection_modifyitems(config, items):
    # (no second try: "all tests should pass first try. a test that needs many tries to pass is a regression OR should be fixed", 2026-11-23)
    for item in items:                                    # everything in this folder is end-to-end
        if "e2e" in item.path.parts:
            item.add_marker(pytest.mark.e2e)
            if QUICK.get(item.path.name[len("test_e2e_"):-3]) == getattr(item, "originalname", item.name):
                item.add_marker(pytest.mark.quick)


def stepped(item) -> bool:
    """Its pages' time 1/60 s a frame (clock.py STEP), and its world's ticks when its page asks (LOCKSTEP): every test
    but a `realtime` one (E2E_LOCKSTEP=0: those marked `stepped` only)."""
    return item.get_closest_marker("stepped") is not None or (clock.LOCKSTEP and item.get_closest_marker("realtime") is None)


def pace_of(item) -> float:
    return 1.0 if item.get_closest_marker("realtime") or stepped(item) else clock.PACE


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """The test's own result, kept on it for its fixtures' teardown (a failed test's pages are photographed: pages.py)."""
    rep = yield
    if rep.when == "call":
        item.rep_call = rep
    return rep


def seed_of(item) -> int:
    """A test's own chances (clock.py SEED, devtools.py dev_seed): from its id, the same at every run, in any order."""
    return zlib.crc32(item.nodeid.encode())


def pytest_runtest_protocol(item, nextitem):
    """What the test after this one will play on, for the page that is loaded ahead (pages.py)."""
    clock.seed, clock.coming_seed = seed_of(item), seed_of(nextitem) if nextitem is not None else 0
    clock.coming = pace_of(nextitem) if nextitem is not None and "game" in getattr(nextitem, "fixturenames", ()) and not stepped(nextitem) else None


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


SERVERS = {}            # a test world's address -> its process, its log (serve): `gone` reads them


def answers(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=.2).close()
        return True
    except OSError:
        return False


def gone(url: str) -> str | None:
    """Why the test world at `url` is not there (its process ended, or it does not answer), with the end of its
    server.log; None when it is there (#740: a runner's 18 tests ended on ERR_CONNECTION_REFUSED, not a word of why)."""
    proc, log = SERVERS[url]
    code = proc.poll()
    if code is None and answers(int(url.rsplit(":", 1)[1])):
        return None
    what = f"ended, exit code {code}" if code is not None else f"is running (pid {proc.pid}) and does not answer"
    return f"the game server at {url} {what}; its server.log: " + " | ".join(server_said(log))


@contextlib.contextmanager
def serve(saves):
    """A fresh world (fixed seed) with dev tools on, its files in `saves`; stopped at the end. It is up once it answers;
    one that ends first, or does not answer in 120 s (a guard for a hang only: it starts in a few), fails by name."""
    port, log = free_port(), saves / "server.log"
    proc = subprocess.Popen([sys.executable, "-m", "nexel_worlds.server", "--saves", str(saves), "--world", "e2e",
                             "--port", str(port), "--seed", "7", "--dev"], cwd=ROOT,
                            stdout=open(log, "w"), stderr=subprocess.STDOUT)   # (what it prints and its errors, one log)
    url, t0 = f"http://127.0.0.1:{port}", time.monotonic()
    SERVERS[url] = (proc, log)
    try:
        while proc.poll() is None and not answers(port) and time.monotonic() - t0 < 120:
            time.sleep(.1)
        why = gone(url)
        if why:
            raise RuntimeError(f"not up after {time.monotonic() - t0:.1f} s: {why}")
        yield url
    finally:
        proc.terminate()
        proc.wait(10)


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    """A world of this test file's own (`serve`): what another file's tests left in theirs (land, things, animals, the
    hour) is not in it, so which files a runner is dealt together (tools/e2e_shards.py) changes nothing."""
    import game as game_module
    saves = tmp_path_factory.mktemp("saves")
    game_module.SERVER_LOG = saves / "server.log"         # (what the server says is kept: a player who does not get in reads it)
    with serve(saves) as url:
        yield url


# What draws the land: E2E_CHROME_ARGS picks it (ci.yml: on runners with no GPU Chrome draws on the CPU, and the renderer
# it uses for that sets how slow every frame is); the run's last line names the one it got
RENDERER = []


def webgl_renderer(b) -> str:
    page = b.new_page()
    try:
        return page.evaluate("""() => { const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return 'no WebGL2';
          const d = gl.getExtension('WEBGL_debug_renderer_info'); return d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); }""")
    finally:
        page.close()


def pytest_terminal_summary(terminalreporter):
    if RENDERER:
        terminalreporter.write_line(f"WebGL renderer: {RENDERER[0]} (E2E_CHROME_ARGS={os.environ.get('E2E_CHROME_ARGS', '')!r})")
    if MACHINE:
        terminalreporter.write_line(f"Pace: {MACHINE[1]} (a frame of the game: {MACHINE[0]:.0f} ms; E2E_PACE={os.environ.get('E2E_PACE', '4')})")


# RUNNER-LIKE (#275, tools/e2e_local.sh): E2E_RUNNER_LIKE=<rate> plays a GitHub runner on the Mac, to loop one flaky test
# in minutes: the land drawn on the CPU (SwiftShader, as the runners' lavapipe) and every page's CPU slowed `rate` times
# (CDP Emulation.setCPUThrottlingRate), its frames ~100-120 ms as in the CI logs. Never the whole suite: that is GitHub's
RUNNER_LIKE = float(os.environ.get("E2E_RUNNER_LIKE") or 0)


def runner_like():
    """Each game's page slowed RUNNER_LIKE times once it is in (Game.join): its frames as a runner's. (Slowed from its
    making, its boot at 30x took over 30 s and the name box was not clicked.)"""
    join = Game.join
    def slowed(self, *a, **kw):
        out = join(self, *a, **kw)
        self.page._throttle = self.page.context.new_cdp_session(self.page)   # (kept: the rate holds while the session lives)
        self.page._throttle.send("Emulation.setCPUThrottlingRate", {"rate": RUNNER_LIKE})
        return out
    Game.join = slowed


@pytest.fixture(scope="session")
def browser():
    pw = pytest.importorskip("playwright.sync_api").sync_playwright().start()
    args = shlex.split(os.environ.get("E2E_CHROME_ARGS", "")) + (["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] if RUNNER_LIKE else [])
    try:
        b = pw.chromium.launch(channel="chrome", headless=True, args=args)
    except Exception as e:  # noqa: BLE001 - no Chrome here: skip the suite rather than fail it
        pw.stop()
        pytest.skip(f"Chrome is needed for the end-to-end suite: {e}")
    if RUNNER_LIKE:
        runner_like()
    RENDERER.append(webgl_renderer(b))
    yield Pages(b)                                        # (its pages on the tests' clock, counted and shut: pages.py)
    b.close()
    pw.stop()


def open_game(browser, server, name=None, zoom=4) -> Game:
    g = (zoom == 4 and browser.take()) or Game(browser.new_page(viewport={"width": 1200, "height": 800}), server)
    if g.url != server:                                   # (asked for ahead, for another world: test_e2e_curve.py has one of its own)
        g.page.close()
        g = Game(browser.new_page(viewport={"width": 1200, "height": 800}), server)
    g.join(name or new_name(), zoom)
    return g


_world_pace = {}         # a world's address -> the pace it was last given
MACHINE = []             # [ms of the machine's time a frame of the game took, the pace fitted to it]

# the frames' length on a page that plays (ms, of 40: the one a quarter are longer than)
FRAMES = """() => new Promise((ok) => { const t = []; const f = (n) => { t.push(n); if (t.length <= 40) requestAnimationFrame(f);
  else { const d = t.slice(1).map((v, i) => v - t[i]).sort((a, b) => a - b); ok(d[Math.floor(d.length * .75)]); } }; requestAnimationFrame(f); })"""


@pytest.fixture(scope="session")
def machine(browser, tmp_path_factory):
    """What a frame of the game costs this machine, measured once on a player's page at the game's own pace, sprinting
    over the land (the frames a test has), and the tests' pace fitted to it (clock.fit: on the runners, Chrome drawing
    on the CPU, it is about 1; on the Mac, 4)."""
    if clock.PACE > 1:
        page = browser._inner.new_page(viewport={"width": 1200, "height": 800})     # (not paced: its frames as they are)
        world = serve(tmp_path_factory.mktemp("pace"))                               # (a world of its own, for the measure alone: a test file's world starts untouched)
        server = world.__enter__()
        try:
            g = Game(page, server)
            g.join(new_name("pace"))
            # (sprinting, the land made as it comes: what a test's frames cost. Standing in the meadow just woken, a runner
            # measured 17 ms a frame and got pace 4, and its tests then walked at 1.3 tiles a second, frames of 0.1 s
            # and more cut there: what costs a frame is the land being made and drawn as you go)
            page.keyboard.down("Shift")
            page.keyboard.down("d")
            try:
                ms = page.evaluate(FRAMES)
            finally:
                page.keyboard.up("d")
                page.keyboard.up("Shift")
        finally:
            page.close()
            world.__exit__(None, None, None)
        was = clock.PACE
        MACHINE.extend([ms, clock.fit(ms)])
        if clock.coming == was:                           # (the first test's next page, asked for at the pace before)
            clock.coming = clock.PACE


@pytest.fixture(autouse=True)
def motion(request):
    """Animations off on this test's pages (pages.py `motion`), unless it is marked `animated`: it checks one."""
    pages.motion = "no-preference" if request.node.get_closest_marker("animated") else "reduce"
    yield
    pages.motion = "reduce"


@pytest.fixture(autouse=True)
def pace(request):
    """The game's time runs clock.PACE times as fast in this test, in its world and on its pages (clock.py); a test
    marked `realtime` has it as it is."""
    if "browser" in request.fixturenames:
        request.getfixturevalue("machine")
    clock.now = pace_of(request.node)
    clock.step = stepped(request.node)                    # (its pages' time 1/60 s a frame: clock.py STEP)
    clock.pages = 0                                       # (its own pages' chances counted from its first: clock.py SEED)
    clock.joined.clear(); clock.driven.clear()          # noqa: E702 - (after machine's own page: the test's worlds from here, clock.py)
    if "server" in request.fixturenames:
        url = request.getfixturevalue("server")
        why = gone(url)                                   # (this file's world ended in an earlier test: said, not a refused page)
        if why:
            pytest.fail(why, pytrace=False)
        if _world_pace.get(url, 1.0) != clock.now:
            clock.set_world(url, clock.now)
            _world_pace[url] = clock.now
        clock.tell_world(url, {"op": "dev_seed", "seed": clock.seed})   # (its world's chances from its own seed)
    yield
    lost = None
    if "browser" in request.fixturenames:                 # (a page left open is a player left awake in the next test's world: pages.py)
        rep = getattr(request.node, "rep_call", None)
        lost = request.getfixturevalue("browser").lock_lost() if clock.step and clock.LOCKSTEP else None   # (its world off lockstep: clock.py)
        never = clock.joined - clock.driven if clock.step and clock.LOCKSTEP else set()
        lost = lost or (never and f"no page of the test drove the world it joined at {sorted(never)} (its first page there never called clock.drive)")
        request.getfixturevalue("browser").shut(failed=bool(rep and rep.failed))
    if clock.step and "server" in request.fixturenames:  # (a stepped page set the world's pace to its own, 0.15 on a slow runner: unknown now, so the
        _world_pace[request.getfixturevalue("server")] = None   # next test sets it whatever its pace, 1 too: dropped, it read as 1 and a test at 1 kept 0.15)
        if clock.LOCKSTEP:                                # (and the world let go of its driver now, not when the server hears its page shut: a
            clock.let_go(request.getfixturevalue("server"))   # realtime test next would start on a world still waiting for a page's ticks)
    clock.now, clock.step = 1.0, False
    if lost:                                              # (after the world is let go and the clock set back: the next test starts clean)
        pytest.fail(f"{request.node.nodeid}: its world's ticks left lockstep, the page ran on the wall's clock: {lost}", pytrace=False)


@pytest.fixture
def game(request, browser, server):
    """A new player, daytime, standing in the middle of a cleared 21x21 meadow with no animals nearby."""
    g = open_game(browser, server)
    browser.ahead(lambda page: Game(page, server).load(4, wait="commit"))      # (the next test's page comes while this one plays: pages.py)
    g.rpc("dev_luck", luck=1)                             # (a test before made every drop sure, lucky(): for as long as the server runs)
    g.js("opt('depth') || setOpt('depth', true)")       # (the land's depth, on as a player has it: a test that turned it off to look at the land as painted does not leave it off for the next)
    g.clear_area()
    if request.node.path.name == "test_e2e_sound.py":     # (the music's tests were written at the old pace of this
        g.sleep(750)                                      #  set-up, 0.75 s of sleeps: the first screen's piece has receded by then)
    yield g
    errors = g.errors
    g.page.close()
    assert not errors, f"page errors: {errors}"
