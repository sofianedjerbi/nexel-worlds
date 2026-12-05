"""Which tests to run for what changed.

    PYTHONPATH=src .venv/bin/python tools/affected.py [files...] [--run] [--why]

Changed files: those given, or `git diff --name-only main...HEAD` plus the working tree's changes and new files.
Printed: the e2e test files to run (and the unit test files), one a line. The map is static, built each time:
- a web/js file: the e2e tests whose text names one of the globals it makes (top-level const/let/var/function/class,
  window.X =; names of 4 letters or more, or a module's of 3: Nyx) or the file itself ("hd_sun.js": in its code or in its
  words, a docstring's "tool_art.js draws each" is the test saying whose work it checks, #563); an hd*.js or vox_*.js file: and every
  test_e2e_hd*.py; and the unit tests naming the file (a vox_* file: those naming vox_, test_vox_layer.py); a part of
  another (its globals used by that one file alone: hd_cards.js's HdCards by hd_things.js, build_do.js's by build.js):
  and what that file selects (the tests name the whole: a part's change ran none of them); a script that all of this
  gives no browser test (race_list.js: no test names it or RaceList, and races.js, wear.js and others use it): what the
  scripts that use its globals select, and with none of those either, every e2e test (#563: a change to it ran none);
- web/index.html, web/scripts.txt, web_bundle.py (how every script of the page is named and loaded): every e2e test; and
  web/scripts.txt test_web.py, test_bundle.py;
- a .css file: the ui, menu, title and phone tests; web/index.html: those and the e2e tests naming an id it has changed (not
  read: all of the ui set);
- a python file of the game (src/nexel_worlds/**.py, not web/): the unit tests that name its module, all of them if
  none does, and the server-facing e2e (tests naming the module, test_e2e_world.py, test_e2e_edits.py);
- the sound pipeline (tools/build_audio.py, music/**, the CI workflow that builds the sounds): what web/js/audio.js
  selects, the tests that play sound (sounds, sfx, music, the boss's loop...), as their audio is rebuilt;
- the demo's build (tools/build_pages.py, tools/build_stdlib.py and its tools/stdlib_used.txt): the demo's browser test and
  test_bundle.py (#656: a smaller Python library ran neither);
- a test file: itself and the test files that import it (test_e2e_hd_sun.py's hd()); a helper of tests/e2e (game.py,
  waits.py, pages.py...): the test files that import it, directly or through another helper (game.py imports waits.py);
  conftest.py, and what it imports: every e2e test (their fixtures). A file of tests/e2e that nothing imports: the quick
  set (below). (A helper's change ran no browser test at all: #146.)
--run: the e2e files with `pytest -m e2e -n 3`, then the quick set (`-m "e2e and quick"`), then the unit files, each
with stdin from /dev/null. Exit code: the first run that failed."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = "src/nexel_worlds/web/js/"
E2E = "tests/e2e/"
UI_SET = ("test_e2e_ui.py", "test_e2e_menu.py", "test_e2e_title.py", "test_e2e_title_scene.py", "test_e2e_phone.py",
          "test_e2e_phone_taps.py", "test_e2e_hd_phone.py", "test_e2e_touch.py", "test_e2e_help.py")
SERVER_E2E = ("test_e2e_world.py", "test_e2e_edits.py")
# how you move (a walk, a jump, a fall, your body's place): a change to one runs the movement suite whole. body_trace
# names none of their globals (it pins BodyPlace's record) and caught #222's one-frame shift that the rest missed
MOVE_JS = ("leap.js", "jump.js", "walk.js", "body_place.js", "render.js")
MOVE_SET = ("test_e2e_body_trace.py", "test_e2e_leap.py", "test_e2e_leap_terrain.py", "test_e2e_leap_view.py",
            "test_e2e_jump.py", "test_e2e_jump_camera.py", "test_e2e_jump_feel.py")
# what the pointer names (mouse.js tileAtScreen, reached through keyboard.js too: their globals name none of these
# tests): the aim, the build mode's faces and ghost, the floors, the box of the target (#250)
AIM_JS = ("mouse.js",)
AIM_SET = ("test_e2e_aim.py", "test_e2e_build_face.py", "test_e2e_buildghost.py", "test_e2e_floors.py", "test_e2e_target.py",
           "test_e2e_target_px.py", "test_e2e_place_air.py")
AUDIO_JS = JS + "audio.js"                       # what plays it: its globals name the tests that play sound
SOUND_PIPELINE = ("tools/build_audio.py", ".github/workflows/ci.yml")                # (and music/**)
DEMO_BUILD = ("tools/build_pages.py", "tools/build_stdlib.py", "tools/stdlib_used.txt")   # the demo's build: its page, its Python library
DEMO_TESTS = (E2E + "test_e2e_demo.py", "tests/test_bundle.py")
# how every script of the page is named and loaded: a change to it runs every browser test (as ci.yml does for how they are dealt out)
PAGE_LOAD = ("src/nexel_worlds/web/index.html", "src/nexel_worlds/web/scripts.txt", "src/nexel_worlds/web_bundle.py")
TOP = re.compile(r"^(?:const|let|var)\s+([A-Za-z_$][\w$]*)|^(?:async\s+)?function\*?\s+([A-Za-z_$][\w$]*)|^class\s+([A-Za-z_$][\w$]*)"
                 r"|^window\.([A-Za-z_$][\w$]*)\s*=|^(?:const|let|var)\s+\{([^}]*)\}\s*=", re.M)


def globals_of(text: str) -> set[str]:
    """The names a plain script makes global (its top-level declarations), 4 letters or more, or a module's name of 3 (Nyx:
    capitalised, not a constant like IMG)."""
    out = set()
    for m in TOP.finditer(text):
        if m.group(5):
            out |= {n.split(":")[-1].strip() for n in m.group(5).split(",")}
        else:
            out.add(next(g for g in m.groups() if g))
    return {n for n in out if len(n) >= 4 or re.fullmatch(r"[A-Z][a-z][a-z0-9]", n)}


def mentions(text: str, names) -> list[str]:
    return [n for n in names if n in text and re.search(r"(?<![\w$])" + re.escape(n) + r"(?![\w$])", text)]   # (in it at all, first: the quick look)


def named(text: str, filename: str) -> bool:
    """Does the text name the file ("hd_sun.js"; not a call like game.js(...))?"""
    return re.search(r"(?<![\w$])" + re.escape(filename) + r"(?![\w$(])", text) is not None


READ: dict = {}


def read(p: Path, how=None) -> str:
    """A file's text (through `how`: code, code_js), kept while the file is as it is (a question a script of the page reads them all)."""
    st = p.stat()
    k = (str(p), how, st.st_mtime_ns, st.st_size)
    if k not in READ:
        text = p.read_text(errors="replace")
        READ[k] = how(text) if how else text
    return READ[k]


def tests(root: Path, kind="e2e") -> dict[str, str]:
    """test file (repo path) -> its text"""
    pat = (root / E2E).glob("test_e2e_*.py") if kind == "e2e" else (root / "tests").glob("test_*.py")
    return {str(p.relative_to(root)): read(p, code) for p in sorted(pat)}


DOC = re.compile(r'^[ \t]*[rbu]?("""|\'\'\')[\s\S]*?\1', re.M)       # a docstring: a triple-quoted string that is a statement
NOTE = re.compile(r"(?:^|(?<=\s\s))#\s.*$", re.M)                    # a comment ("  # ..." or a line of one; not '#tA' in a selector)


IMPORT = re.compile(r"^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import|import[ \t]+([\w., \t]+))", re.M)


def importers(root: Path) -> dict[str, set[str]]:
    """A module of tests/e2e (its stem) -> the modules of tests/e2e that import it."""
    mods = {p.stem: p for p in (root / E2E).glob("*.py")}
    out: dict[str, set[str]] = {}
    for stem, p in mods.items():
        for m in IMPORT.finditer(p.read_text(errors="replace")):
            names = [m.group(1)] if m.group(1) else [n.split()[0] for n in m.group(2).split(",") if n.split()]
            for n in names:
                n = n.split(".")[0]
                if n in mods and n != stem:
                    out.setdefault(n, set()).add(stem)
    return out


def users(stem: str, root: Path) -> tuple[list[str], str]:
    """The e2e test files that use a module of tests/e2e, through the imports between them: every one if conftest.py is
    among them (pytest gives its fixtures to all). -> (test files, why)"""
    imp, seen, stack = importers(root), set(), [stem]
    while stack:
        for u in imp.get(stack.pop(), ()):
            if u not in seen:
                seen.add(u)
                stack.append(u)
    if stem == "conftest" or "conftest" in seen:
        return [str(p.relative_to(root)) for p in sorted((root / E2E).glob("test_e2e_*.py"))], "conftest.py: every test's fixtures"
    return [f"{E2E}{s}.py" for s in sorted(seen) if s.startswith("test_e2e_")], "imports it"


JS_NOTE = re.compile(r"//.*$|/\*[\s\S]*?\*/", re.M)


def code_js(text: str) -> str:
    """A script without its comments: the names it uses, not those its comments say."""
    return JS_NOTE.sub("", text)


def code(text: str) -> str:
    """A test's text without its docstrings and comments: the names it uses, not the words it says ("said", "xray")."""
    return NOTE.sub("", DOC.sub("", text))


def affected(changed, root: Path = ROOT, why=None, within=frozenset()):
    """(e2e test files, unit test files, quick: bool) for the changed files (repo paths). `within`: the scripts being asked
    about already (two that use each other's globals do not ask for each other for ever)."""
    e2e, unit, quick, picked = set(), set(), False, []
    why = {} if why is None else why
    E, U = tests(root, "e2e"), tests(root, "unit")
    said = {t: read(root / t) for t in E}      # an e2e test's whole text, its docstrings and comments too

    def add(s, f, reason):
        s.add(f)
        if s is e2e:
            picked.append(f)
        why.setdefault(f, reason)
    for f in changed:
        if f in PAGE_LOAD:                                          # (the page's scripts, how they are named and loaded: every test)
            for t in E:
                add(e2e, t, f"{Path(f).name}: how the page loads every script")
        if f in SOUND_PIPELINE or f.startswith("music/"):        # (the sounds made again: every test that plays them)
            for t in affected([AUDIO_JS], root)[0]:
                add(e2e, t, f"{Path(f).name}: the game's sounds")
            if f.startswith("music/") or f == "tools/build_audio.py":
                continue
        if f in DEMO_BUILD:                                       # (the demo built again: its browser test and the bundle's)
            for t in DEMO_TESTS:
                if (root / t).exists():
                    add(e2e if t.startswith(E2E) else unit, t, f"{Path(f).name}: the demo's build")
            continue
        p = Path(f)
        name = p.name
        if f.startswith(E2E):
            if name.startswith("test_e2e_") and name.endswith(".py") and (root / f).exists():
                add(e2e, f, "changed")
            us, how = users(p.stem, root) if name.endswith(".py") else ([], "")
            for t in us:
                add(e2e, t, f"{name}: {how}")
            if not us and not name.startswith("test_e2e_"):
                quick = True                                   # (nothing imports it: the quick set tries every area)
            continue
        if f.startswith("tests/") and name.startswith("test_") and name.endswith(".py"):
            if (root / f).exists():
                add(unit, f, "changed")
            continue
        if f.startswith(JS) and name.endswith(".js"):
            at = len(picked)
            if name in MOVE_JS:
                for t in MOVE_SET:
                    if E2E + t in E:
                        add(e2e, E2E + t, f"{name}: how you move")
            if name in AIM_JS:
                for t in AIM_SET:
                    if E2E + t in E:
                        add(e2e, E2E + t, f"{name}: what the pointer names")
            names = globals_of(read(root / f)) if (root / f).exists() else set()
            for t, text in E.items():
                hit = mentions(text, names) or ([name] if named(said[t], name) else [])   # (its file's name, in the test's words too)
                if hit:
                    add(e2e, t, f"{name}: {hit[0]}")
            for t, text in U.items():
                if named(text, name) or (name.startswith("vox_") and "vox_" in text):
                    add(unit, t, f"{name}: named")
            whole = [j for j in (root / JS).glob("*.js") if j.name != name and mentions(read(j, code_js), names)]   # (in its code: a comment naming it, "split out of TitleCast", is no use of it)
            if len(whole) == 1:
                for t in affected([JS + whole[0].name], root, None, within | {name})[0] if whole[0].name not in within else ():
                    add(e2e, t, f"{name}: a part of {whole[0].name}")
            if name.startswith(("hd", "vox_")):
                for t in E:
                    if Path(t).name.startswith("test_e2e_hd"):
                        add(e2e, t, f"{name}: the HD look")
            if len(picked) == at:                              # (no test names it: what the scripts that use it select)
                for j in sorted(whole):
                    for t in affected([JS + j.name], root, None, within | {name})[0] if j.name not in within else ():
                        add(e2e, t, f"{name}: no test names it; {j.name} uses it")
            if len(picked) == at and not within:               # (nor them: every browser test, never none, #563)
                for t in E:
                    add(e2e, t, f"{name}: no browser test names it or what uses it: every one")
            continue
        if name.endswith(".css") or (f.startswith("src/nexel_worlds/web/") and name.endswith(".html")) or f == "src/nexel_worlds/web/scripts.txt":
            for t in E:
                if Path(t).name in UI_SET or (name == "scripts.txt" and Path(t).name in ("test_e2e_bundle.py", "test_e2e_loading.py")):
                    add(e2e, t, f"{name}: the screen's layout" if Path(t).name in UI_SET else f"{name}: the page's scripts, their order")
            if name == "scripts.txt":
                for t in U:
                    if Path(t).name in ("test_web.py", "test_bundle.py"):
                        add(unit, t, f"{name}: the page's scripts, their order")
            continue
        if f.startswith("src/nexel_worlds/") and name.endswith(".py") and "/web/" not in f:
            mod = p.stem
            hit = [t for t, text in U.items() if re.search(r"(?<!\w)" + re.escape(mod) + r"(?!\w)", text)]
            for t in hit or U:
                add(unit, t, f"{name}" + ("" if hit else ": no unit test names it"))
            for t, text in E.items():
                if Path(t).name in SERVER_E2E or re.search(r"(?<!\w)" + re.escape(mod) + r"(?!\w)", text):
                    add(e2e, t, f"{name}: the server")
    return sorted(e2e), sorted(unit), quick


def git_changed(root: Path = ROOT) -> list[str]:
    def run(*a):
        r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
        return r.stdout.split("\n") if r.returncode == 0 else []
    files = run("diff", "--name-only", "main...HEAD") + run("diff", "--name-only", "HEAD") + run("ls-files", "--others", "--exclude-standard")
    return sorted({f.strip() for f in files if f.strip()})


def pytest(args):
    py = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv").exists() else str(Path.home() / "nexel_worlds/.venv/bin/python")
    cmd = [py, "-m", "pytest", *args]
    print("$", " ".join(cmd[1:]), flush=True)
    with open("/dev/null") as nul:
        return subprocess.run(cmd, cwd=ROOT, stdin=nul, env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}).returncode


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("files", nargs="*", help="changed files (repo paths); default: git's")
    a.add_argument("--run", action="store_true", help="run them (-n 3) and the quick set")
    a.add_argument("--why", action="store_true", help="say why each test is there")
    o = a.parse_args(argv)
    changed = o.files or git_changed()
    why = {}
    e2e, unit, quick = affected(changed, ROOT, why)
    print(f"# {len(changed)} changed file(s) -> {len(e2e)} e2e, {len(unit)} unit" + (" (a test helper changed: the quick set)" if quick else ""))
    for f in e2e + unit:
        print(f + (f"    # {why[f]}" if o.why else ""))
    if not o.run:
        return 0
    rc = 0
    if e2e:
        rc = pytest(["-m", "e2e", "-n", "3", *e2e]) or rc
    rc = pytest(["-m", "e2e and quick", "-n", "3", E2E]) or rc
    if unit:
        rc = pytest(["-q", "-n", "3", *unit]) or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())
