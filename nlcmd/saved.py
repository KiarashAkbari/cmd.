"""Your saved commands: cmd save, cmd saved, cmd <name>, cmd unsave <name>.

Stored only on this machine: ~/.local/state/nlcmd/saved.tsv   (name, request, command)
The shell wrapper writes the last command it ran to last.tsv (request, command), so
`cmd save` right after running something saves it with the words you used.
"""
import os
import re

from .misses import DIR

PATH = os.path.join(DIR, "saved.tsv")
LAST = os.path.join(DIR, "last.tsv")
STOP = {"a", "an", "the", "my", "me", "i", "to", "of", "in", "on", "for", "is", "are", "and", "how",
        "do", "can", "you", "please", "what", "whats", "show", "it", "this", "that", "with", "all"}
RESERVED = {"save", "saved", "unsave", "help", "explain", "rename", "list", "key", "keys", "ai", "model", "api"}


def _clean(s):
    return (s or "").replace("\t", " ").replace("\n", " ").strip()


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def load():
    """[(name, request, command)] in the order saved."""
    try:
        with open(PATH, encoding="utf-8") as f:
            rows = [l.rstrip("\n").split("\t") for l in f if l.strip()]
    except OSError:
        return []
    return [tuple((r + ["", ""])[:3]) for r in rows if r and r[0]]


def _write(rows):
    os.makedirs(DIR, exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write("\t".join(_clean(x) for x in r) + "\n")
    os.replace(tmp, PATH)


def last():
    """(request, command) of the last command cmd. ran, or ('', '')."""
    try:
        with open(LAST, encoding="utf-8") as f:
            parts = f.readline().rstrip("\n").split("\t")
        return (parts + ["", ""])[0], (parts + ["", ""])[1]
    except OSError:
        return "", ""


def slug(text):
    words = [w for w in norm(text).split() if w not in STOP]
    return "-".join(words[:3])[:24].strip("-")


def _unique(name, rows, skip=None):
    taken = {r[0] for r in rows if r[0] != skip}
    base, n = name, 2
    while name in taken or name in RESERVED:
        name = f"{base}-{n}"; n += 1
    return name


def save(name, command):
    """Save `command` (the last thing you ran). Returns a message."""
    command = _clean(command)
    req, last_cmd = last()
    if not command:
        return "Nothing to save yet. Run a command first, then:  cmd save   (or  cmd save <name>)"
    request = req if last_cmd == command else ""
    rows = load()
    for r in rows:
        if r[2] == command:
            return f"Already saved as '{r[0]}'. Run it with:  cmd {r[0]}"
    if name:
        name = slug(name) or name.lower()
        if name in RESERVED:
            return f"'{name}' is one of cmd.'s own words. Pick another name."
        if any(r[0] == name for r in rows):
            return f"'{name}' is taken. Pick another name, or remove it first:  cmd unsave {name}"
    else:
        name = _unique(slug(request) or slug(command.split("|")[0].replace("sudo ", "")) or "cmd", rows)
    rows.append((name, request, command))
    _write(rows)
    return f"Saved as '{name}':  {command}\nRun it any time with:  cmd {name}"


def unsave(name):
    rows = load()
    keep = [r for r in rows if r[0] != name.strip().lower()]
    if len(keep) == len(rows):
        return f"No saved command called '{name}'. See them with:  cmd saved"
    _write(keep)
    return f"Removed '{name}'."


def rename(old, new):
    rows = load()
    new = slug(new) or new.lower()
    if not any(r[0] == old for r in rows):
        return f"No saved command called '{old}'."
    if new in RESERVED or any(r[0] == new for r in rows):
        return f"'{new}' is taken. Pick another name."
    _write([(new if r[0] == old else r[0], r[1], r[2]) for r in rows])
    return f"Renamed '{old}' to '{new}'."


def listing():
    rows = load()
    if not rows:
        return ("No saved commands yet. Run something with cmd, then type  cmd save  "
                "(or  cmd save <name>)  to keep it.")
    w = max(len(r[0]) for r in rows)
    out = [f"Your saved commands ({len(rows)}):"]
    for name, req, command in rows:
        out.append(f"  {name:<{w}}  {command}" + (f"\n  {'':<{w}}  ({req})" if req else ""))
    out.append("Run one:  cmd <name>     Remove:  cmd unsave <name>     Rename:  cmd rename <old> <new>")
    return "\n".join(out)


def match(text):
    """A saved command for this request: by its name, or the same words you saved it with."""
    t = norm(text)
    if t.startswith("run "):
        t = t[4:]
    if not t:
        return None
    rows = load()
    for name, req, command in rows:
        if t == name or t == name.replace("-", " "):
            return name, command
    for name, req, command in rows:
        if req and norm(req) == t:
            return name, command
    return None
