"""The client as few files (web_bundle.py), what the server sends (web_static.py), and Python's library for the demo
(tools/build_stdlib.py): the bundle says what the plain files say, a picture in the pack is its file, nothing the
game uses is left out of the library."""

import gzip
import shutil
import sys
import types
import zipfile
from pathlib import Path

import pytest

from nexel_worlds import web_bundle, web_static

ROOT = Path(__file__).parent.parent
WEB = ROOT / "src" / "nexel_worlds" / "web"
sys.path.insert(0, str(ROOT / "tools"))
import build_stdlib  # noqa: E402



def test_notes_and_indents_go_and_strings_templates_and_regular_expressions_stay():
    src = ("const a = `x // not a note\n   ${b ? `in // ner ${ {c: 1}.c }` : 2} y`; // gone\n"
           "  const r = /['\"/]\\//.test(s) ? 1 / 2 : \"http://x\"; /* gone */ let u = 'a//b';\n\n\n   f(); // c\n"
           "  return /\\/\\/ kept/.test(q) || q.split(/[/*]+/);\n  const d = (a + b) / 2; // half\n  x = y / z; // gone\n")
    out = web_bundle.strip(src)
    assert out == ("const a = `x // not a note\n   ${b ? `in // ner ${ {c: 1}.c }` : 2} y`;\n"
                   "const r = /['\"/]\\//.test(s) ? 1 / 2 : \"http://x\";  let u = 'a//b';\nf();\n"
                   "return /\\/\\/ kept/.test(q) || q.split(/[/*]+/);\nconst d = (a + b) / 2;\nx = y / z;\n")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_one_script_is_every_script_smaller_and_node_reads_it():
    page = web_bundle.plain_page(WEB)
    names = web_bundle.SCRIPT.findall(page)
    js = web_bundle.script(WEB, page)
    plain = sum(len((WEB / "js" / n).read_text()) for n in names)
    assert len(names) > 90 and web_bundle.checked(js) and len(js) < .8 * plain
    for n in names:                                         # (each file's code is there: its longest line of code, to the letter)
        line = max((s.strip() for s in web_bundle.strip((WEB / "js" / n).read_text()).split("\n")), key=len)
        assert line in js, n


def test_the_one_script_is_cut_at_files_starts_into_parts_of_about_the_same_size():
    """Each part is run as a script of its own, a task of its own: the page answers between them (index.html's wait moves).
    A part begins where a file does: the files share the page's scope as the plain ones do in development."""
    page = web_bundle.plain_page(WEB)
    starts = []
    js = web_bundle.script(WEB, page, starts=starts).encode()
    cut = web_bundle.cuts(starts, len(js))
    assert len(cut) == 3 and all(c in starts for c in cut) and cut == sorted(cut)
    sizes = [b - a for a, b in zip([0] + cut, cut + [len(js)])]
    assert max(sizes) < len(js) / 2, sizes
    assert all(js[c - 2:c] == b";\n" for c in cut)           # (between two files)


def test_the_page_names_one_script_and_the_pack_holds_each_picture_as_its_file():
    page, files = web_bundle.packed(WEB)
    (js_name, js), (pack_name, pack) = files.items()
    # (the one script is read by the page itself, its bytes counted for the wait's bar, and run where its tag was: no tag of it)
    assert page.count("<script src=") == 0 and f'"game":"{js_name}"' in page and '<link rel="stylesheet"' not in page
    assert js_name.startswith("js/game.") and pack_name.startswith("assets/pack.") and web_bundle.mark(js) in js_name and web_bundle.mark(pack) in pack_name
    assert page.index("window.ASSET_PACK") < page.index("</head>") < page.index('<div id="joinbox"') < page.index("ASSET_PACK.run()") < page.index("</body>")
    _, table, need = web_bundle.pack(WEB)
    assert len(table) > 60 and "gen.txt" in table
    late = web_bundle.late(WEB)                 # (the sheets the first screen never shows: after all the others, past what it waits for)
    assert "emoji.png" in late and "character.png" not in late and all((table[n][0] >= need) == (n in late) for n in table)
    for name, (at, size) in table.items():
        assert pack[at:at + size] == (WEB / "assets" / name).read_bytes(), name
    assert "url(../" not in page and "url(assets/panel.png)" in page          # (the styles are in the page: their pictures from where the page is)


class Ask:
    def __init__(self, path, **headers):
        self.path, self.headers = path, types.SimpleNamespace(get=lambda k, d="": {k.lower(): v for k, v in headers.items()}.get(k.lower(), d))


def test_the_server_sends_text_packed_and_says_not_modified(monkeypatch):
    plain = web_static.serve_http(None, Ask("/js/state.js"))
    assert plain.status_code == 200 and "Content-Encoding" not in plain.headers and plain.body == (WEB / "js" / "state.js").read_bytes()
    small = web_static.serve_http(None, Ask("/js/state.js", **{"Accept-Encoding": "gzip, deflate"}))
    assert small.headers["Content-Encoding"] == "gzip" and gzip.decompress(small.body) == plain.body and len(small.body) < len(plain.body) / 2
    assert small.headers["ETag"] == plain.headers["ETag"] and small.headers["Cache-Control"] == "no-cache"
    again = web_static.serve_http(None, Ask("/js/state.js", **{"If-None-Match": plain.headers["ETag"]}))
    assert again.status_code == 304 and again.body == b""
    art = web_static.serve_http(None, Ask("/assets/grass.png", **{"Accept-Encoding": "gzip"}))
    assert "Content-Encoding" not in art.headers and art.body == (WEB / "assets" / "grass.png").read_bytes()      # (a picture is packed already)
    page = web_static.serve_http(None, Ask("/"))
    assert page.body.count(b"<script src=") > 90                                # (the plain files, unless asked)
    monkeypatch.setattr(web_static, "BUNDLE", [True])
    page = web_static.serve_http(None, Ask("/", **{"Accept-Encoding": "gzip"}), accounts="http://a")
    body = gzip.decompress(page.body).decode()
    assert body.count("<script src=") == 0 and body.count("ASSET_PACK.run()") == 1 and '<body data-accounts="http://a">' in body and page.headers["Cache-Control"] == "no-cache"
    name = body.split('"game":"')[1].split('"')[0]
    js = web_static.serve_http(None, Ask("/" + name, **{"Accept-Encoding": "gzip"}))
    assert js.status_code == 200 and "immutable" in js.headers["Cache-Control"] and b"function joinGame" in gzip.decompress(js.body)
    pack = web_static.serve_http(None, Ask("/" + body.split('"url":"')[1].split('"')[0]))
    assert pack.status_code == 200 and pack.headers["Content-Type"] == "application/octet-stream" and len(pack.body) > 300000


def test_no_sounds_built_is_said_without_an_error(monkeypatch, tmp_path):
    """A checkout with no sounds built (they are not in git): the page asks for their list and plays without them.
    The answer was a 404: an error in every page's console (the bundle's browser test failed on it)."""
    (tmp_path / "audio").mkdir()
    monkeypatch.setattr(web_static, "WEB", tmp_path)
    r = web_static.serve_http(None, Ask("/audio/sfx.json"))
    assert r.status_code == 204 and r.body == b""


def test_pythons_library_keeps_only_what_the_game_used(tmp_path):
    used = (ROOT / "tools" / "stdlib_used.txt").read_text().split()
    assert len(used) > 150 and "asyncio" in used and "json.decoder" in used
    full = tmp_path / "full.zip"
    with zipfile.ZipFile(full, "w") as z:
        for name in ("os.py", "json/", "json/__init__.py", "json/decoder.py", "json/tool.py", "encodings/utf_8.py", "encodings/cp932.py",
                     "unittest/__init__.py", "pdb.py", "site-packages/README.txt"):
            z.writestr(name, "x = 1\n")
    assert build_stdlib.trim(full, tmp_path / "out.zip") == (5, 10)
    assert zipfile.ZipFile(tmp_path / "out.zip").namelist() == ["os.py", "json/", "json/__init__.py", "json/decoder.py", "encodings/utf_8.py"]
    first = (tmp_path / "out.zip").read_bytes()
    build_stdlib.trim(full, tmp_path / "out.zip")
    assert (tmp_path / "out.zip").read_bytes() == first      # (the same files: the same bytes, the same name in the build)


# Imports the demo never runs, though a module it loads has them: the line that holds each says why.
NOT_IN_DEMO = {("nexel_worlds.gate", "urllib.request")}      # (a world with a door, server.py --accounts: the demo has none)

GAME_FILES = """
import json, sys
sys.path.insert(0, sys.argv[1])
import nexel_worlds.browser, nexel_worlds.showcase      # (showcase: built on every new world, browser.start)
stubs = [m for m, v in sys.modules.items() if v.__spec__ is None and m != "__main__"]     # (browser.py's own, for what Pyodide has not)
print(json.dumps([{m: v.__file__ for m, v in sys.modules.items() if m.startswith("nexel_worlds")}, stubs]))
"""


def test_every_library_module_a_demo_game_file_imports_is_kept():
    """The kept library is what one played session loaded (tools/stdlib_used.txt): an import inside a function the
    session never called would be missing from the demo's Python, an ImportError on a player's phone. So every import
    in every game file the demo loads (`import nexel_worlds.browser`, as the worker does), those in functions too,
    names a kept module."""
    import ast
    import importlib.util
    import json
    import subprocess
    files, stubs = json.loads(subprocess.run([sys.executable, "-c", GAME_FILES, str(ROOT / "src")], capture_output=True, text=True, check=True).stdout)
    keep, missing = build_stdlib.used(), []
    for module, f in sorted(files.items()):
        for node in ast.walk(ast.parse(Path(f).read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 else []
            if (isinstance(node, ast.ImportFrom) and node.level == 0 and node.module.split(".")[0] in sys.stdlib_module_names
                    and importlib.util.find_spec(node.module).submodule_search_locations is not None):   # (from X import Y: Y may be a module of X's)
                names += [f"{node.module}.{a.name}" for a in node.names if importlib.util.find_spec(f"{node.module}.{a.name}") is not None]
            missing += [f"{module}:{node.lineno} {n}" for n in names
                        if n.split(".")[0] in sys.stdlib_module_names and n not in keep and n not in stubs and (module, n) not in NOT_IN_DEMO]
    assert len(files) > 40 and not missing, "imported by the demo's game, left out of its Python (tools/stdlib_used.txt): " + ", ".join(missing)


PLAY = """
import importlib.machinery, json, os, sys, sysconfig

keep, codes, src, saves = set(json.loads(sys.argv[1])), set(json.loads(sys.argv[2])), sys.argv[3], sys.argv[4]
STD = os.path.realpath(sysconfig.get_paths()["stdlib"]) + os.sep


class Refuse:
    @staticmethod
    def find_spec(name, path=None, target=None):
        top, _, code = name.partition(".")
        if name in keep or (top == "encodings" and code in codes):
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec and spec.origin and os.path.realpath(spec.origin).startswith(STD) and spec.origin.endswith(".py") and "site-packages" not in spec.origin:
            raise ImportError(name + " is not in the demo's Python (tools/stdlib_used.txt)")
        return None


sys.meta_path.insert(0, Refuse)
sys.path.insert(0, src)
import asyncio
from nexel_worlds import browser

async def play(n):
    said = []
    browser.start(saves)
    ws = browser.connect("/agent", said.append, lambda: None)
    for i, m in enumerate([{"op": "hello", "name": f"Pip{n}", "token": "t"}, {"op": "act", "tool": "say", "args": {"text": "h\\u00e9llo \\u4e16\\u754c"}},
                           {"op": "act", "tool": "step", "args": {"dir": "E"}}, {"op": "act", "tool": "dig", "args": {"dir": "E"}},
                           {"op": "cmd", "line": "/help"}, {"op": "me"}]):
        ws.push(json.dumps({"id": i + 1, **m}))
        while not any(json.loads(r).get("id") == i + 1 for r in said):     # (its answer: the subprocess's timeout the only bound)
            await asyncio.sleep(0)
    browser.save()
    ws.shut()
    await asyncio.sleep(0)
    browser.game.sim.close()
    answers = {m["id"]: m for m in map(json.loads, said) if "id" in m}
    return {i: [m.get("ok"), m.get("error")] for i, m in sorted(answers.items())}


print(json.dumps([asyncio.run(play(1)), asyncio.run(play(2))]))           # (the second on the world the first saved)
"""


def test_a_played_demo_needs_nothing_left_out_of_its_python(tmp_path):
    """What the import check cannot see: Python's own files importing others when called (time.strptime, _strptime; the
    idna codec, stringprep). The demo's game played under a Python that refuses every library file the build leaves
    out: a new world, hello, a line said in other letters, a step, a dig, /help, a save, and the world opened again."""
    import json
    import subprocess
    r = subprocess.run([sys.executable, "-c", PLAY, json.dumps(sorted(build_stdlib.used())), json.dumps(sorted(build_stdlib.KEEP_CODES)),
                        str(ROOT / "src"), str(tmp_path)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    # every answer came, and all but the dig's are ok: dig E tills the grass east, which asks for a hoe (need_tool), the dig's
    # whole path run all the same
    one = {"1": [True, None], "2": [True, None], "3": [True, None], "4": [False, "need_tool"], "5": [True, None], "6": [True, None]}
    assert json.loads(r.stdout.splitlines()[-1]) == [one, one], r.stdout[-2000:]
