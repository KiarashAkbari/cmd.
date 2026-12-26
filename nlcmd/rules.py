"""Tier-1 stub: a few hand-written intents.

This is a placeholder so the whole pipeline works end to end.
Step 2 replaces it with the trained tiny classifier + slot extraction.
"""
import re
import shlex

# Places people name in plain English -> real paths.
_PLACES = {
    "home": "~", "my home": "~", "home folder": "~",
    "downloads": "~/Downloads", "documents": "~/Documents", "desktop": "~/Desktop",
    "here": ".", "this folder": ".", "current folder": ".",
    "everywhere": "/", "whole system": "/", "root": "/",
}

_PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.\-]*$")


def _path(place: str) -> str:
    place = place.strip().lower().rstrip(".")
    m = re.fullmatch(r"(?:drive|disk|partition)\s+([a-z])", place)
    if m:  # Windows-style "drive D" -> typical Linux mount point
        return f"/mnt/{m.group(1)}"
    if place in _PLACES:
        return _PLACES[place]
    return place if place.startswith(("/", "~", ".")) else shlex.quote(place)


def _pkgs(text: str):
    names = [w for w in re.split(r"[\s,]+|\band\b", text.lower()) if w]
    return names if names and all(_PKG_RE.match(n) for n in names) else None


def match(text: str):
    """Return (command, confidence, note) or None."""
    t = text.strip()

    m = re.fullmatch(r"(?:please\s+)?(?:install|get|add)\s+(.+)", t, re.I)
    if m and (p := _pkgs(m.group(1))):
        return f"sudo apt install {' '.join(p)}", 0.9, "install package"

    m = re.fullmatch(r"(?:please\s+)?(?:uninstall|remove|delete)\s+(?:the\s+)?(?:package\s+)?(.+)", t, re.I)
    if m and (p := _pkgs(m.group(1))):
        return f"sudo apt remove {' '.join(p)}", 0.8, "remove package"

    m = re.fullmatch(r"(?:please\s+)?(?:find|search for|locate|where is)\s+(?:the\s+)?(?:file\s+)?(\S+)"
                     r"(?:\s+(?:in|under|inside|on)\s+(.+))?", t, re.I)
    if m:
        name, where = m.group(1), m.group(2) or "home"
        return f"find {_path(where)} -iname {shlex.quote(name)} 2>/dev/null", 0.85, "find file"

    return None
