"""Local log of requests cmd. couldn't handle well, so they can become new built-ins.

Stored only on this machine: ~/.local/state/nlcmd/misses.tsv (max 1000 lines).
Turn off with:  export NLCMD_NO_LOG=1      Clear with:  cmd --forget
Kinds: unknown (no answer), tldr (fell back to lookup), edited (you changed the command).
"""
import collections
import os
import time

DIR = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "nlcmd")
PATH = os.path.join(DIR, "misses.tsv")
MAX_LINES = 1000


def enabled():
    return not os.environ.get("NLCMD_NO_LOG")


def _clean(s):
    return (s or "").replace("\t", " ").replace("\n", " ").strip()


def log(kind, request, suggested="", final=""):
    if not enabled():
        return
    try:
        os.makedirs(DIR, exist_ok=True)
        with open(PATH, "a", encoding="utf-8") as f:
            f.write("\t".join([time.strftime("%Y-%m-%d %H:%M"), kind, _clean(request),
                               _clean(suggested), _clean(final)]) + "\n")
        with open(PATH, encoding="utf-8") as f:
            lines = f.readlines()
        if len(lines) > MAX_LINES:
            with open(PATH, "w", encoding="utf-8") as f:
                f.writelines(lines[-MAX_LINES:])
    except OSError:
        pass  # logging must never break the tool


def report():
    """Human-readable summary, most frequent first."""
    if not os.path.exists(PATH):
        return "No misses logged yet." + ("" if enabled() else " (logging is off: NLCMD_NO_LOG is set)")
    rows = [l.rstrip("\n").split("\t") for l in open(PATH, encoding="utf-8") if l.strip()]
    rows = [r + [""] * (5 - len(r)) for r in rows]
    out = [f"{len(rows)} logged requests ({PATH})", ""]
    for kind, title in (("unknown", "Not understood"), ("tldr", "Fell back to tldr lookup"),
                        ("edited", "You edited the suggestion")):
        group = [r for r in rows if r[1] == kind]
        if not group:
            continue
        counts = collections.Counter(r[2].lower() for r in group)
        last = {r[2].lower(): r for r in group}
        out.append(f"{title} ({len(group)}):")
        for req, n in counts.most_common(15):
            r = last[req]
            extra = f"  ->  {r[4]}" if kind == "edited" else (f"  ->  {r[3]}" if kind == "tldr" else "")
            out.append(f"  {n:3d}x  {r[2]}{extra}")
        out.append("")
    out.append("Common ones can become built-ins: add them to nlcmd/intents.py and run train.py.")
    return "\n".join(out)


def forget():
    try:
        os.remove(PATH)
        return "Miss log cleared."
    except FileNotFoundError:
        return "Nothing to clear."
