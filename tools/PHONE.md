# A phone, measured

Two ways: a phone simulated on this Mac (`tools/phone_sim.py`), and the real phone over a cable.

## On this Mac

    PYTHONPATH=src ~/nexel/nexel-worlds/.venv/bin/python tools/phone_sim.py --preset mid
    PYTHONPATH=src ~/nexel/nexel-worlds/.venv/bin/python tools/phone_sim.py --preset low --gpu soft --profile stair
    PYTHONPATH=src ~/nexel/nexel-worlds/.venv/bin/python tools/phone_sim.py --bench --preset mid      (the calibration only)

- It starts its own server (a free port, a new world, never 7777) and one headless Chrome held like a phone: 390x844,
  3 device px a px (1170x2532, a phone's real px: its GPU is slowed by the px it fills), touch.
- **CPU** (`--preset mid|low`, or `--cpu 6`): Chrome slows its page's CPU by a rate. The rate is calibrated each run,
  as Chrome's DevTools makes its "mid-tier / low-tier mobile" presets: a fixed piece of JS (`BENCH`,
  `tools/phone_sim_js.py`) is timed here, and the rate is what makes it as slow as on the reference phone (`REF` in
  `phone_sim.py`: mid = a 2021 mid Android, Galaxy A52; low = a 2021 budget one, Moto G Power), checked once more at
  that rate. A busy Mac gets a lower rate.
- **GPU**: Chrome cannot slow a GPU. `--gpu soft` draws with SwiftShader (the CPU doing the GPU's work): far slower
  than this Mac's GPU, a pessimistic stand-in. `hw` is the Mac's GPU: its GPU ms say what is drawn, not a phone's time.
- **Line**: `--line 4g|fast3g` (the lines of `tools/perf_serve.py`).
- **The demo itself**: `--url http://127.0.0.1:PORT` plays a page served already (the demo's build:
  `python tools/build_pages.py DIR`, then `python -m http.server PORT` in DIR): its Python server in the page's worker,
  no dev tools, so `title,stand,walk,sprint` only, wherever the new player wakes.
- **The wait's budget** (#10): `python tools/perf_load.py demo --budget --dist DIR --pyodide PY` plays a first visit
  (nothing kept) and a returning one (every file kept) into the world, on 4G at CPU x7.5 (the mid phone), and exits 1
  when one is over `BUDGET` (`perf_load.py`): a returning player in the world in 6 s, a first visit in 10.2 s, the first
  screen's bar never still for a second. DIR is a build with Pyodide's files on the measured line
  (`DEMO_PYODIDE=/pyodide/ python tools/build_pages.py DIR`), PY a folder holding them as the CDN sends them
  (`pyodide.mjs`, `pyodide.asm.mjs`, `pyodide.asm.wasm`, `pyodide-lock.json`, `python_stdlib.zip`, each with its
  brotli form beside it as `<file>.br`, asked for with `Accept-Encoding: br`). Without them a first visit reads 4 s
  too short: Pyodide's 3.6 MB comes from the CDN at the Mac's speed. Run on the Mac, not on CI: a runner is not a phone.
- **The rate drifts**: on 2026-11-21 this Mac's BENCH was 11 ms (21.9 when `REF` was set), so `low` slowed it x27, twice
  the Geekbench ratio (x12.7), and Chrome's throttle is worse than linear past x10 (a land of 6 chunks: 7 ms at x1,
  61 at x8, 407 at x27). For numbers comparable with older ones, a fixed `--cpu 13`.
  `REF` stands on this Mac's BENCH unslowed, 12 ms (11 on 2026-11-21, 12.1 to 14.2 on 2026-11-29 with other work
  running, Chrome 158; 21.9 was read once and never again), times each phone's Geekbench ratio: `mid` 90 ms (x7.5),
  `low` 152.4 ms (x12.7). The runs of 2026-11-21 to 29 named "mid" stood on 164 ms and were at x12.7 to x14: the low
  phone (#10). When Chrome or the Mac changes, `--bench --preset none` on an idle Mac gives the new 12.
- **Place**: `--at 40,40` plays there (a teleport after waking). A new player wakes somewhere else each run, and what
  is round them (trees, water) moved walk's fps from 36 to 55 between two runs of the same code: to compare two versions,
  the same place, a fixed `--cpu` rate, and the runs of the two taken in turn (the Mac is shared: a run alone can be
  slowed by others' work; its GPU ms going up says so).
- **Scenarios** (`--only stand,walk,...`, `--secs 5` each): stand; walk and sprint (the touch stick pushed 40 / 80 px,
  east then west); stair (down a dug stair into a room under the land); swim (across deep water); title (the page
  loaded, the first screen, Wake up, until the land is drawn). Each is set up at full speed, then played slowed.
  The title's parts: `title` (the island shown till Wake up), `woke` (from Wake up on), each with fps, long tasks,
  `build_ms` (the land's making) and `hd_ms` (the HD look's script); `land_s` (Wake up to the land drawn, s);
  `back` (the most tiles the land made trailed you); `long200` (tasks over 200 ms, s from the island shown: under 0 is the page's load). `went` holds timestamps, not
  durations. `--profile title` profiles the island's frames alone.
- **A frame**: its gap since the last, the script's ms, the HD look's draws and faces, the GPU's ms (the GPU's own
  clock: `js/gpu_time.js`), long tasks, the heap. `--profile stair,title`: a CPU profile of those, their top
  functions (self time, a canvas call named with the game's function that called it; and total time).
- Out: a table; `--dir` (default the job's mockups folder) `p1_<preset>_<gpu>.json` and `.png` (a bar a frame).

In the game itself: F3 (or `?perf=1`) shows the same per frame: fps, frame and script ms, and `GPU x ms a frame`
("n/a" where the browser has no timer: Safari).

**The phone's budget** (#10, `PERF_BUDGET` in `js/f3.js`): first paint under 1.5 s, in the world under 6 s, a frame
while you move under 33 ms at p95. F3's section under the frames says them, `OVER` past the budget:

    load: paint 0.6 s, in the world 4.1 s (budget 1.5 / 6 s)
    moving: frame p95 24.1 ms, 2/180 over 33 ms (budget p95 33)

"In the world" is from the visit's start to the land drawn round you, less the time spent on the first screen before
Wake up. The moving frames are counted while F3 is open: on the phone, open the demo, Wake up, open F3 (hold the goals'
chip), walk and sprint for a few seconds, then read (or screenshot) the two lines. `F3.report()` gives the same numbers.
The browser tests check only that they are measured (`test_e2e_demo.py`): a runner drawing on its CPU is not a phone,
so the budget is checked on a real one.

## The real phone: Android (Chrome), by USB

1. On the phone: Settings, About phone, tap "Build number" seven times. Then Settings, Developer options: USB debugging on.
2. Cable to the Mac; on the phone, allow this computer. `adb devices` lists it.
3. Open Chrome on the phone (any page).
4. `PYTHONPATH=src ~/nexel/nexel-worlds/.venv/bin/python tools/phone_sim.py --device android --bench` prints the phone's
   own BENCH ms: written into `REF` (mid or low), the simulation matches that phone.
5. `PYTHONPATH=src ~/nexel/nexel-worlds/.venv/bin/python tools/phone_sim.py --device android` plays the same scenarios on
   the phone (`adb forward` reaches its Chrome, `adb reverse` lets it reach the server on the Mac), no slowing.
6. By hand: on the Mac, Chrome at `chrome://inspect#devices`, "Port forwarding" 7777 to localhost:7777; on the
   phone open `localhost:7777/?perf=1`; on the Mac, "inspect", the Performance panel: record while playing.

## The real phone: iPhone (Safari), by USB

1. On the iPhone: Settings, Apps, Safari, Advanced: Web Inspector on.
2. On the Mac: Safari, Settings, Advanced: "Show features for web developers".
3. Cable; the iPhone trusts the Mac. The iPhone opens the game: the demo's address, or the Mac's own on the same
   Wi-Fi (`--host 0.0.0.0` for the server, then `http://<the Mac's address>:7777/?perf=1`).
4. On the Mac: Safari, Develop, the iPhone's name, the game's page. Timelines: record while playing; "Rendering
   Frames" has each frame's ms, "JavaScript & Events" the functions, "CPU" the threads.
5. F3 on the iPhone: frames and script as anywhere; GPU n/a (Safari has no timer query).
