"""tools/affected.py: which tests a change asks for (a small repo of its own in tmp_path, and the real one)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import affected as A  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def repo(tmp_path, files):
    for f, text in files.items():
        p = tmp_path / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


def test_the_globals_a_script_makes():
    js = "const WayShow = (() => {})();\nlet busyNow = 0, x = 1;\nfunction drawTile(a) {}\nclass Keyhole {}\nwindow.HdLook = {};\n  const inner = 1;\nconst {alpha, beta: gamma} = Q;\nconst ab = 1;"
    assert A.globals_of(js) == {"WayShow", "busyNow", "drawTile", "Keyhole", "HdLook", "alpha", "gamma"}
    assert A.globals_of("const Nyx = 1;\nconst IMG = {}, now = 0;") == {"Nyx"}      # (a module's name of 3, not a constant or a word)


def test_a_part_of_a_split_file_asks_for_the_tests_of_the_whole(tmp_path):
    """(nyxwing_sky.js is a part of nyxwing.js, the one file that calls NyxSky: its tests use Nyx, the whole's, and a part's
    change ran none of them)"""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/nyxwing.js": "const Nyx = (() => { const K = NyxSky({}); })();\n",
                        "src/nexel_worlds/web/js/nyxwing_sky.js": "const NyxSky = (K) => {};\n",
                        "src/nexel_worlds/web/js/shared.js": "const SharedThing = 1;\n",
                        "src/nexel_worlds/web/js/one.js": "const OneUser = SharedThing;\n",
                        "src/nexel_worlds/web/js/two.js": "const TwoUser = SharedThing;\n",
                        "tests/e2e/test_e2e_nyx.py": 'def test_a(g):\n    g.wait("Nyx.owns")\n',
                        "tests/e2e/test_e2e_one.py": 'def test_o(g):\n    g.wait("OneUser")\n'})
    assert A.affected(["src/nexel_worlds/web/js/nyxwing_sky.js"], r)[0] == ["tests/e2e/test_e2e_nyx.py"]
    # (used by two files: a part of neither. No test names it: what the files that use it select, #563; it selected none)
    assert A.affected(["src/nexel_worlds/web/js/shared.js"], r)[0] == ["tests/e2e/test_e2e_one.py"]


def test_a_js_change_asks_for_the_tests_that_use_its_globals_not_those_that_only_say_the_word(tmp_path):
    r = repo(tmp_path, {"src/nexel_worlds/web/js/wayshow.js": "const WayShow = {};\nfunction wayTrail() {}\n",
                        "tests/e2e/test_e2e_way.py": 'def test_a(g):\n    g.wait("WayShow.cur")\n',
                        "tests/e2e/test_e2e_doc.py": '"""WayShow is drawn by wayshow"""\ndef test_b(g):\n    pass  # WayShow\n',
                        "tests/e2e/test_e2e_file.py": 'def test_c(g):\n    """x"""\n    p = "web/js/wayshow.js"\n',
                        "tests/e2e/test_e2e_call.py": 'def test_d(game):\n    game.js("1")\n'})
    e2e, unit, quick = A.affected(["src/nexel_worlds/web/js/wayshow.js"], r)
    assert e2e == ["tests/e2e/test_e2e_file.py", "tests/e2e/test_e2e_way.py"] and unit == [] and not quick
    r2 = repo(tmp_path, {"src/nexel_worlds/web/js/game.js": "const gameThing = 1;\n"})
    # (game.js("..."): the test's method, not the file. No test names game.js then, and it asks for every one, #563: none
    # is picked as naming it)
    why = {}
    assert len(A.affected(["src/nexel_worlds/web/js/game.js"], r2, why)[0]) == 4 and all("every one" in w for w in why.values()), why


def test_a_script_named_in_a_test_s_words_asks_for_that_test(tmp_path):
    """(#563: tool_art.js makes ToolArt alone, which no test calls; the tests of its swings name the file in their
    docstrings, and its change ran no browser test)"""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/tool_art.js": "const ToolArt = {};\n",
                        "tests/e2e/test_e2e_swings.py": 'def test_a(game):\n    """tool_art.js draws each on the axe\'s frames"""\n    game.js("1")\n',
                        "tests/e2e/test_e2e_note.py": 'def test_b(game):\n    game.js("1")     # (the pickaxe: tool_art.js)\n',
                        "tests/e2e/test_e2e_word.py": '"""ToolArt and the art of tools"""\ndef test_c(game):\n    game.js("1")\n'})
    assert A.affected(["src/nexel_worlds/web/js/tool_art.js"], r)[0] == ["tests/e2e/test_e2e_note.py", "tests/e2e/test_e2e_swings.py"]
    real = A.affected(["src/nexel_worlds/web/js/tool_art.js"], ROOT)[0]
    assert "tests/e2e/test_e2e_races.py" in real and "tests/e2e/test_e2e_gear_tiers.py" in real, real


def test_the_hd_look_css_python_and_test_files_fall_back_to_their_sets(tmp_path):
    r = repo(tmp_path, {"src/nexel_worlds/web/js/vox_water.js": "const VoxWater = {};\n",
                        "tests/e2e/test_e2e_hd_sky.py": "def test_a(g): pass\n", "tests/e2e/test_e2e_menu.py": "def test_m(g): pass\n",
                        "tests/e2e/test_e2e_world.py": "def test_w(g): pass\n", "tests/e2e/test_e2e_dig.py": "def test_d(g): g.rpc('x')  # building\n",
                        "tests/test_vox_layer.py": "F = 'vox_engine.js'\n", "tests/test_building.py": "from nexel_worlds import building\n",
                        "tests/test_other.py": "def test_o(): pass\n"})
    e2e, unit, _ = A.affected(["src/nexel_worlds/web/js/vox_water.js"], r)
    assert e2e == ["tests/e2e/test_e2e_hd_sky.py"] and unit == ["tests/test_vox_layer.py"]
    assert A.affected(["src/nexel_worlds/web/css/menu.css"], r)[0] == ["tests/e2e/test_e2e_menu.py"]
    e2e, unit, _ = A.affected(["src/nexel_worlds/building.py"], r)
    assert e2e == ["tests/e2e/test_e2e_world.py"] and unit == ["tests/test_building.py"]
    assert A.affected(["src/nexel_worlds/nowhere.py"], r)[1] == ["tests/test_building.py", "tests/test_other.py", "tests/test_vox_layer.py"]   # (no unit test names it: all)
    assert A.affected(["tests/e2e/test_e2e_menu.py", "tests/e2e/game.py"], r) == (["tests/e2e/test_e2e_menu.py"], [], True)


def test_on_the_real_repo_known_files_ask_for_their_tests():
    e2e = A.affected(["src/nexel_worlds/web/js/wayshow.js"], ROOT)[0]
    assert "tests/e2e/test_e2e_wayshow.py" in e2e and "tests/e2e/test_e2e_sound.py" not in e2e
    e2e = A.affected(["src/nexel_worlds/web/js/hd_sun.js"], ROOT)[0]
    assert "tests/e2e/test_e2e_hd_sun.py" in e2e and all(Path(t).name.startswith("test_e2e_hd") for t in e2e if "hd" in t)
    e2e, unit, _ = A.affected(["src/nexel_worlds/devtools.py"], ROOT)
    assert "tests/test_devtools.py" in unit and "tests/e2e/test_e2e_world.py" in e2e


def test_the_texts_a_script_writes():
    js = 'const a = {text: "Hang torch"}, b = `Place ${label(it)} here`, c = "Place " + n, d = "Jump", e = "HdLook";\n' \
         "// \"Said only in a comment\"\nconst f = 'Pick up', g = `Roll up rug`, h = \"a//b\", i = \"Go home\";"
    assert A.texts_of(js) == {"Hang torch", "Place ", "Pick up", "Roll up rug", "Go home"}     # (a // in a string is no comment)


def test_a_js_change_asks_for_the_tests_that_check_a_text_it_writes(tmp_path):
    """#658: intent.js's labels changed ("Hang torch", "Place ..."): the tests that read them (torch, menu, climb, build)
    name none of its globals, and none of them ran. A text of it a test's string starts with asks for that test; a word
    of it in the test's own words does not."""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/intent.js": 'const intentOf = (it) => it === "torch" ? {text: "Hang torch"} : {text: `Place ${it}`};\n',
                        "tests/e2e/test_e2e_intent.py": 'def test_i(g):\n    g.wait("intentOf")\n',
                        "tests/e2e/test_e2e_torch.py": 'def test_a(g):\n    assert "Hang torch" in g.actions()\n',
                        "tests/e2e/test_e2e_ladder.py": "def test_b(g):\n    g.wait(\"$('prompts').innerText.includes('Place ladder')\")\n",
                        "tests/e2e/test_e2e_walk.py": 'def test_c(g):\n    """Place it, then hang torch."""\n    g.walk("Placed")\n'})
    assert A.affected(["src/nexel_worlds/web/js/intent.js"], r)[0] == ["tests/e2e/test_e2e_intent.py", "tests/e2e/test_e2e_ladder.py", "tests/e2e/test_e2e_torch.py"]


def test_a_text_checked_does_not_stand_in_for_what_a_script_no_test_names_selects(tmp_path):
    """A script no test names by its globals still asks for what its users select (#563) when a test checks a text of it:
    the text's test is added to that, not instead of it."""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/labels.js": 'const LabelOf = (it) => "Hang torch";\n',
                        "src/nexel_worlds/web/js/menu.js": "const MenuRows = LabelOf;\n",
                        "tests/e2e/test_e2e_menu.py": 'def test_a(g):\n    g.wait("MenuRows")\n',
                        "tests/e2e/test_e2e_torch.py": 'def test_b(g):\n    assert "Hang torch" in g.actions()\n',
                        "tests/e2e/test_e2e_walk.py": "def test_c(g):\n    pass\n"})
    assert A.affected(["src/nexel_worlds/web/js/labels.js"], r)[0] == ["tests/e2e/test_e2e_menu.py", "tests/e2e/test_e2e_torch.py"]
    r = repo(tmp_path, {"src/nexel_worlds/web/js/menu.js": "const MenuRows = 1;\n"})           # (and with no user either: every one)
    assert A.affected(["src/nexel_worlds/web/js/labels.js"], r)[0] == ["tests/e2e/test_e2e_menu.py", "tests/e2e/test_e2e_torch.py", "tests/e2e/test_e2e_walk.py"]


def test_on_the_real_repo_intent_js_asks_for_the_tests_of_its_labels():
    e2e = A.affected(["src/nexel_worlds/web/js/intent.js"], ROOT)[0]
    for t in ("torch", "menu", "climb", "land_blocks", "buildghost"):
        assert f"tests/e2e/test_e2e_{t}.py" in e2e, t
    for f in ("tools/build_stdlib.py", "tools/stdlib_used.txt", "tools/build_pages.py"):
        assert "tests/e2e/test_e2e_demo.py" in A.affected([f], ROOT)[0], f


def test_the_sound_pipeline_asks_for_every_test_that_plays_sound(tmp_path):
    """The sounds made again (tools/build_audio.py, music/**, the CI workflow that builds them): the tests that play
    sound are those audio.js asks for, also when audio.js itself did not change (#47: a sound test did not run)."""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/audio.js": "const bossTrack = {};\nfunction bossMusic(on) {}\n",
                        "tests/e2e/test_e2e_sound.py": 'def test_a(g):\n    g.wait("bossTrack.on")\n',
                        "tests/e2e/test_e2e_walk.py": "def test_b(g):\n    pass\n"})
    for f in ("tools/build_audio.py", "music/adventure.py", "music/sfx_map.json", ".github/workflows/ci.yml"):
        assert A.affected([f], r)[0] == ["tests/e2e/test_e2e_sound.py"], f
    assert A.affected(["README.md"], r)[0] == []


def test_the_demos_build_asks_for_the_demos_tests(tmp_path):
    """#656: the demo's Python library was cut (tools/build_stdlib.py, tools/stdlib_used.txt) and its browser test did
    not run. The demo's build asks for it and for test_bundle.py."""
    r = repo(tmp_path, {"tests/e2e/test_e2e_demo.py": "def test_a(): pass\n", "tests/e2e/test_e2e_walk.py": "def test_b(): pass\n",
                        "tests/test_bundle.py": "def test_c(): pass\n"})
    for f in ("tools/build_pages.py", "tools/build_stdlib.py", "tools/stdlib_used.txt"):
        assert A.affected([f], r)[:2] == (["tests/e2e/test_e2e_demo.py"], ["tests/test_bundle.py"]), f


def test_a_helper_of_the_browser_tests_asks_for_the_tests_that_import_it(tmp_path):
    """#146: #78 changed waits.py, and no browser test ran. A helper asks for the test files that import it, directly or
    through another helper; conftest.py (and what it imports) for every one: pytest gives its fixtures to all."""
    r = repo(tmp_path, {"tests/e2e/waits.py": "def arrive(): pass\n",
                        "tests/e2e/game.py": "from waits import arrive\nclass Game: pass\n",
                        "tests/e2e/home.py": "PLACE = (0, -40)\n",
                        "tests/e2e/pages.py": "class Pages: pass\n",
                        "tests/e2e/conftest.py": "import pytest\nfrom pages import Pages\n",
                        "tests/e2e/test_e2e_a.py": "from game import Game\n\ndef test_a(): pass\n",
                        "tests/e2e/test_e2e_b.py": "import home, os\n\ndef test_b(game): pass\n",
                        "tests/e2e/test_e2e_c.py": "from test_e2e_b import helper\n\ndef test_c(): pass\n",
                        "tests/e2e/test_e2e_d.py": "def test_d(game): pass\n",
                        "tests/e2e/durations.json": "{}\n"})
    every = [f"tests/e2e/test_e2e_{x}.py" for x in "abcd"]
    assert A.affected(["tests/e2e/waits.py"], r) == (["tests/e2e/test_e2e_a.py"], [], False)          # (through game.py)
    assert A.affected(["tests/e2e/home.py"], r)[0] == ["tests/e2e/test_e2e_b.py", "tests/e2e/test_e2e_c.py"]   # (and what imports b)
    assert A.affected(["tests/e2e/conftest.py"], r) == (every, [], False)
    assert A.affected(["tests/e2e/pages.py"], r)[0] == every                                           # (conftest imports it)
    assert A.affected(["tests/e2e/test_e2e_b.py"], r)[0] == ["tests/e2e/test_e2e_b.py", "tests/e2e/test_e2e_c.py"]
    assert A.affected(["tests/e2e/test_e2e_d.py"], r) == (["tests/e2e/test_e2e_d.py"], [], False)
    assert A.affected(["tests/e2e/durations.json"], r) == ([], [], True)                               # (nothing imports it: the quick set)


def test_on_the_real_repo_a_change_to_waits_py_runs_browser_tests():
    e2e, _, _ = A.affected(["tests/e2e/waits.py"], ROOT)
    assert len(e2e) > 20 and "tests/e2e/test_e2e_moving.py" in e2e


def test_a_comment_naming_a_part_is_no_use_of_it(tmp_path):
    """A part (its globals used by one other script) selects what that script selects. A comment naming it ("split out of
    TitleCast") made a second user, and the part ran no test: title_errands.js -> title_cast.js -> title_scene.js."""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/cast.js": "const TitleCast = (() => Errands({}))();\n",
                        "src/nexel_worlds/web/js/errands.js": "// split out of TitleCast\nconst Errands = (K) => ({});\n",
                        "src/nexel_worlds/web/js/scene.js": "const TitleScene = { cast: TitleCast };\n",
                        "tests/e2e/test_e2e_title.py": 'def test_t(g):\n    g.wait("TitleScene.cast")\n'})
    assert A.affected(["src/nexel_worlds/web/js/errands.js"], r)[0] == ["tests/e2e/test_e2e_title.py"]
    assert A.affected(["src/nexel_worlds/web/js/cast.js"], r)[0] == ["tests/e2e/test_e2e_title.py"]


def test_a_change_to_how_you_move_runs_the_movement_suite_whole():
    e2e, _, _ = A.affected(["src/nexel_worlds/web/js/leap.js"])
    assert set(A.MOVE_SET) <= {Path(t).name for t in e2e}, sorted(e2e)


def test_a_script_no_test_names_asks_for_what_its_users_select_and_with_none_for_every_browser_test(tmp_path):
    """(#563: a change to race_list.js, which no test names, ran no browser test at all)"""
    r = repo(tmp_path, {"src/nexel_worlds/web/js/list.js": "const ListOfThem = [];\n",
                        "src/nexel_worlds/web/js/art.js": "const ArtOfThem = () => ListOfThem;\n",
                        "src/nexel_worlds/web/js/sheet.js": "const SheetOfThem = () => ListOfThem.map(ArtOfThem);\n",
                        "src/nexel_worlds/web/js/alone.js": "const NobodyUsesThis = 1;\n",
                        "src/nexel_worlds/web/js/ping.js": "const PingThing = () => PongThing;\n",
                        "src/nexel_worlds/web/js/pong.js": "const PongThing = () => PingThing;\n",
                        "tests/e2e/test_e2e_sheet.py": 'def test_s(g):\n    g.wait("SheetOfThem")\n',
                        "tests/e2e/test_e2e_other.py": 'def test_o(g):\n    g.wait("ready")\n'})
    every, why = ["tests/e2e/test_e2e_other.py", "tests/e2e/test_e2e_sheet.py"], {}
    # used by two scripts, one a part of the other, whose test names neither: that test
    assert A.affected(["src/nexel_worlds/web/js/list.js"], r, why)[0] == ["tests/e2e/test_e2e_sheet.py"], why
    assert "no test names it" in why["tests/e2e/test_e2e_sheet.py"], why
    # used by nothing, named by nothing: every browser test, and it says why
    why = {}
    assert A.affected(["src/nexel_worlds/web/js/alone.js"], r, why)[0] == every, why
    assert all("every one" in w for w in why.values()), why
    # two that use each other, no test for either: every browser test (and the question ends)
    assert A.affected(["src/nexel_worlds/web/js/ping.js"], r)[0] == every
    # a script that is gone (deleted in the change): every browser test
    assert A.affected(["src/nexel_worlds/web/js/gone.js"], r)[0] == every


def test_on_the_real_repo_no_script_of_the_page_is_left_without_a_browser_test():
    """(every file under web/js asks for at least one browser test; race_list.js for the races', through race_art.js)"""
    none = [p.name for p in sorted((ROOT / A.JS).glob("*.js")) if not A.affected([A.JS + p.name], ROOT)[0]]
    assert not none, f"scripts whose change runs no browser test: {none}"
    assert "tests/e2e/test_e2e_races.py" in A.affected([A.JS + "race_list.js"], ROOT)[0]
