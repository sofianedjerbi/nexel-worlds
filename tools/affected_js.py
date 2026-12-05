"""What a script of the page gives the tests to name (tools/affected.py): the globals it makes and the texts it writes."""

import re

TOP = re.compile(r"^(?:const|let|var)\s+([A-Za-z_$][\w$]*)|^(?:async\s+)?function\*?\s+([A-Za-z_$][\w$]*)|^class\s+([A-Za-z_$][\w$]*)"
                 r"|^window\.([A-Za-z_$][\w$]*)\s*=|^(?:const|let|var)\s+\{([^}]*)\}\s*=", re.M)
JS_NOTE = re.compile(r"//.*$|/\*[\s\S]*?\*/", re.M)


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


LITERAL = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')     # (a template: its head, up to its first ${)
TOKEN = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/|" + LITERAL.pattern)
TEXT = re.compile(r"[A-Z][a-z]+(?: [\w'.,!?-]+)+|[A-Z][a-z]+(?: [\w'.,!?-]+)* ")   # two words or more, or a head followed by more ("Place ")


def texts_of(text: str) -> set[str]:
    """The texts a script writes for the player: its strings that start with a capital word and have two words or more, or
    end with a space (a head: "Place " + label, `Place ${label}`); not a word alone ("Jump"), not a name ("HdLook")."""
    out = set()
    for m in TOKEN.finditer(text):                                    # (a comment and a string read in one pass: "a//b" is no comment)
        if m.lastindex is None:
            continue
        s = next(g for g in m.groups() if g is not None).split("${")[0]
        if TEXT.fullmatch(s):
            out.add(s)
    return out


def checks(text: str, texts) -> list[str]:
    """The texts of a script a test's strings start with ("Hang torch", 'Place dirt' for the head "Place ")."""
    return [t for t in texts if t in text and re.search(r"(?<=[\"'])" + re.escape(t), text)]


def mentions(text: str, names) -> list[str]:
    return [n for n in names if n in text and re.search(r"(?<![\w$])" + re.escape(n) + r"(?![\w$])", text)]   # (in it at all, first: the quick look)


def code_js(text: str) -> str:
    """A script without its comments: the names it uses, not those its comments say."""
    return JS_NOTE.sub("", text)
