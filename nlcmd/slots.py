"""Slot extraction: pull the concrete values (file, folder, package...) out of a request.

The classifier decides WHAT to do; these helpers find WITH WHAT.
Every value that reaches a command is validated or shell-quoted here.
"""
import re
import shlex

PLACES = {
    "home": "~", "my home": "~", "home folder": "~", "home directory": "~", "my files": "~",
    "downloads": "~/Downloads", "download": "~/Downloads", "my downloads": "~/Downloads",
    "documents": "~/Documents", "my documents": "~/Documents", "docs": "~/Documents",
    "desktop": "~/Desktop", "my desktop": "~/Desktop",
    "pictures": "~/Pictures", "photos": "~/Pictures", "music": "~/Music", "videos": "~/Videos",
    "here": ".", "this folder": ".", "current folder": ".", "this directory": ".",
    "current directory": ".", "this dir": ".",
    "everywhere": "/", "whole system": "/", "entire system": "/", "root": "/", "the system": "/",
    "tmp": "/tmp", "temp": "/tmp",
}
_STOP = set("""a an the please can could you would will i me my to for of on in into at with
and or it this that some all how do does is are what show tell give list get let lets let's
now quickly just want need using via package packages app apps application program software
tool latest new version""".split())

_PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.\-]{0,62}$")
_FILE_RE = re.compile(r"(?<![\w/])(?:[~./\w\-]*/)?[\w\-]+\.[A-Za-z0-9]{1,8}(?:\.[A-Za-z0-9]{1,4})?(?![\w])")
_URL_RE = re.compile(r"https?://[^\s'\"]+")
_HOST_RE = re.compile(r"\b(?:[a-z0-9\-]+\.)+[a-z]{2,}\b|\b\d{1,3}(?:\.\d{1,3}){3}\b", re.I)
_PREP = r"(?:in|under|inside|on|from|at|within)"


def q(value: str) -> str:
    """Shell-quote a value unless it is a known-safe path like ~/Downloads."""
    if re.fullmatch(r"~(/[\w.\-]+)*|\.|/|(/[\w.\-]+)+", value):
        return value
    return shlex.quote(value)


def place_to_path(place: str) -> str:
    p = place.strip().strip("'\"").rstrip(".?!").strip()
    low = re.sub(r"\s+(folder|directory|dir)$", "", p.lower()).strip()
    low = re.sub(r"^(the|my)\s+", "", low) if low not in PLACES else low
    m = re.fullmatch(r"(?:drive|disk|partition)\s+([a-z])(?::)?", low)
    if m:  # Windows habit: "drive D" -> /mnt/d
        return f"/mnt/{m.group(1)}"
    if low in PLACES:
        return PLACES[low]
    if "my " + low in PLACES:
        return PLACES["my " + low]
    return p


def quoted(text):
    return [a or b for a, b in re.findall(r"\"([^\"]+)\"|'([^']+)'", text)]


def files(text):
    found = quoted(text) + [m.group(0) for m in _FILE_RE.finditer(text)]
    out = []
    for f in found:
        if f not in out and not _URL_RE.match(f):
            out.append(f)
    return out


_NOT_PLACES = {"them", "it", "there", "this machine", "my computer", "the computer", "my system",
               "my pc", "my laptop", "the terminal", "terminal", "apt", "this computer"}


def known_place(text):
    """Find a named place anywhere in the text ('how big is my downloads folder')."""
    low = text.lower()
    for key in sorted(PLACES, key=len, reverse=True):
        if key not in ("root", "here") and re.search(rf"\b{re.escape(key)}\b", low):
            return PLACES[key]
    m = re.search(r"(?<![\w])(~|/)[\w./\-]*", text)
    return m.group(0) if m else None


def path_after_prep(text, default=None):
    m = re.search(rf"\b{_PREP}\s+(?:the\s+|my\s+)?(.+?)\s*$", text, re.I)
    if not m or m.group(1).lower().strip(" ?.!") in _NOT_PLACES:
        return known_place(text) or default
    place = m.group(1)
    # drop trailing filler like "please"
    place = re.sub(r"\s+(please|now|for me)$", "", place, flags=re.I)
    return place_to_path(place)


def number(text):
    m = re.search(r"\b(\d+)\b", text)
    return m.group(1) if m else None


def url(text):
    m = _URL_RE.search(text)
    return m.group(0) if m else None


def host(text):
    m = _HOST_RE.search(text)
    return m.group(0) if m else None


def words_after(text, triggers):
    """Content words after the first trigger verb, e.g. 'install git and curl' -> [git, curl]."""
    m = re.search(rf"\b(?:{triggers})\b(.*)$", text, re.I)
    rest = m.group(1) if m else text
    rest = re.split(rf"\b{_PREP}\b", rest, maxsplit=1, flags=re.I)[0]
    toks = re.split(r"[\s,]+", rest.lower())
    return [t.strip(".?!") for t in toks if t and t.strip(".?!") not in _STOP]


def packages(text, triggers):
    names = words_after(text, triggers)
    return names if names and all(_PKG_RE.match(n) for n in names) else None


def name(text, triggers):
    w = words_after(text, triggers)
    w = [x for x in w if x not in ("process", "service", "daemon", "status", "named", "called")]
    return w[0] if w and re.fullmatch(r"[\w.\-@]+", w[0]) else None


def search_text(text):
    qs = quoted(text)
    if qs:
        return qs[0]
    m = re.search(r"\b(?:word|text|string|phrase|for)\s+(\S+)", text, re.I)
    return m.group(1).strip("'\"") if m else None


def src_dst(text):
    """'copy a.txt to downloads' -> ('a.txt', '~/Downloads')."""
    m = re.search(r"\b(?:copy|move|mv|cp|duplicate|transfer|rename)\s+(?:the\s+)?(?:file\s+|folder\s+)?(.+?)\s+(?:to|into|as)\s+(?:the\s+|my\s+)?(.+?)\s*$",
                  text, re.I)
    if not m:
        return None
    src = m.group(1).strip("'\"")
    return place_to_path(src), place_to_path(m.group(2))
