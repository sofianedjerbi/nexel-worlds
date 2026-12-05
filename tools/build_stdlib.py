"""Python's own library for the demo, only what the game opens: 2.5 MB on the line down to about 0.8.

Pyodide fetches python_stdlib.zip whole before Python starts: 614 files, of which the game's server uses about 200.
`tools/stdlib_used.txt` is what a played session of the demo had loaded (`perf_load.py demo --join --walk 10
--modules tools/stdlib_used.txt`, on a build with DEMO_STDLIB=full: the worker's `{t: "modules"}`): only its modules
are kept, with the packages they are in, and of the old letter codes the few any program may ask for by name
(KEEP_CODES: a codec is looked up when used, not imported; not idna, which needs stringprep). A module the game imports and the list lacks fails
tests/test_bundle.py (every import of every game module the demo loads, those inside a function too, is checked).

    python tools/build_stdlib.py full.zip out.zip        (tools/build_pages.py does it, from the copy it keeps in .cache/)

The whole file is fetched once from the address js/local_worker.js names and kept in .cache/pyodide/. Where it cannot
be had (no line), the build goes without: the demo then takes Pyodide's own, as before.
"""

import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USED = ROOT / "tools" / "stdlib_used.txt"
KEEP_CODES = {"__init__", "aliases", "utf_8", "utf_8_sig", "ascii", "latin_1", "utf_16", "utf_16_le", "utf_16_be", "utf_32", "utf_32_le", "utf_32_be", "cp437",
              "cp1252", "iso8859_1", "punycode", "raw_unicode_escape", "unicode_escape", "hex_codec", "base64_codec", "zlib_codec", "charmap", "undefined"}


def used() -> set[str]:
    """The modules a played session loaded, and every package above one ("a.b.c": "a.b" and "a")."""
    out = set()
    for m in USED.read_text().split():
        parts = m.split(".")
        out.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
    return out


def kept(name: str, keep: set[str]) -> bool:
    """A file of the library is kept when it is a used module, or a package's folder holding one (its files the
    package's own: `__init__.py`, the folder's entry). Anything else (other modules, READMEs, tests) goes."""
    top, _, rest = name.partition("/")
    if top == "encodings" and rest.endswith(".py"):
        return rest[:-3] in KEEP_CODES
    path = name.rstrip("/")
    if path.endswith(".py"):
        path = path[:-3]
    elif not name.endswith("/"):
        return False
    module = path.replace("/", ".").removesuffix(".__init__")
    return module in keep


def trim(full: Path, out: Path) -> tuple[int, int]:
    """Write `out` from `full` with only what the game uses; how many files stayed, of how many."""
    keep = used()
    with zipfile.ZipFile(full) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
        names = [i for i in src.infolist() if kept(i.filename, keep)]
        for i in names:
            info = zipfile.ZipInfo(i.filename, (1980, 1, 1, 0, 0, 0))            # (no dates: the same bytes for the same files)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, i.external_attr
            dst.writestr(info, src.read(i), compresslevel=9)
        return len(names), len(src.infolist())


def full() -> Path | None:
    """Pyodide's whole python_stdlib.zip, of the version the demo's worker names: kept in .cache/, fetched once."""
    address = re.search(r'const PYODIDE = "(https://[^"]+)"', (ROOT / "src" / "nexel_worlds" / "web" / "js" / "local_worker.js").read_text()).group(1)
    f = ROOT / ".cache" / "pyodide" / re.sub(r"\W+", "_", address) / "python_stdlib.zip"
    if not f.exists():
        try:
            body = urllib.request.urlopen(address + "python_stdlib.zip", timeout=20).read()
            zipfile.ZipFile(__import__("io").BytesIO(body)).testzip()
        except Exception as e:  # noqa: BLE001 - no line, or not a zip: the build goes without
            print(f"no smaller python_stdlib ({e}): the demo takes Pyodide's own")
            return None
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
    return f


if __name__ == "__main__":
    print("kept %d of %d files" % trim(Path(sys.argv[1]), Path(sys.argv[2])), Path(sys.argv[2]).stat().st_size, "bytes")
