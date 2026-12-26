"""Engine entry point.

Usage:  python3 -m nlcmd install firefox
        python3 -m nlcmd --explain install firefox     (shows what each tier thinks)

Output: one line for the shell wrapper, fields separated by \\x1f:
    level  command  reason  note  on_empty
  level     safe | caution | dangerous | blocked | unknown
  note      extra line to show first (where the suggestion came from, a warning)
  on_empty  message to print if the command produces no output (searches)
Exit code 0 = suggestion found, 2 = not understood.
"""
import os
import re
import shlex
import sys

from . import lookup, misses, model, safety
from . import slots as S
from .intents import INTENTS

MIN_CONFIDENCE = 0.5     # tier 1 must be at least this sure
SURE = 0.85              # above this, tier 1 wins outright
NONE_CONFIDENCE = 0.85   # tier 1 this sure it's out of scope -> don't even try tier 2
STRONG_COVERAGE = 0.75   # a tier-2 match covering this much of the request beats an unsure tier 1
SEP = "\x1f"

SEARCHES = {"find_file": "Nothing found.", "find_text": "No matches.",
            "check_port": "Nothing is using that port.", "search_pkg": "No packages found."}
PATH_INTENTS = {"find_file", "find_text", "big_files", "folder_size", "list_files", "copy", "move"}
FILE_INTENTS = {"diff_files", "show_file", "tail_file", "count_lines", "extract", "delete_file",
                "make_executable", "copy", "move"}


def _err(*a):
    print(*a, file=sys.stderr)


def _missing_path_note(command):
    """Warn when a folder in the command doesn't exist (e.g. /mnt/d on a machine without it)."""
    try:
        parts = shlex.split(command)
    except ValueError:
        return ""
    for p in parts[1:]:
        if p.startswith(("/", "~")) and not p.startswith("/dev/"):
            if re.match(r"/mnt/[a-z]$", p) and os.path.isdir(p) and not os.path.ismount(p):
                return f"{p} exists but nothing is mounted there. Mount it first:  cmd mount drive {p[-1]}"
            if not os.path.exists(os.path.expanduser(p)):
                hint = ""
                if re.match(r"/mnt/[a-z]$", p):
                    hint = " Drives are usually mounted under /media/$USER; run lsblk -o NAME,SIZE,MOUNTPOINT to see them."
                return f"{p} doesn't exist on this machine.{hint}"
    return ""


def _missing_file_note(text):
    """Warn when a file the request names isn't here (relative to the current folder)."""
    missing = [f for f in S.files(text) if not os.path.exists(os.path.expanduser(f))]
    if not missing:
        return ""
    names = " and ".join(missing[:2])
    return (f"{names} {'is' if len(missing) == 1 else 'are'} not in this folder "
            f"({os.getcwd()}). Use the full path, or cd there first.")


def _tier1(text, explain):
    ranked = model.predict(text)
    if explain:
        _err("tier 1:", ", ".join(f"{n} {p:.2f}" for n, p in ranked[:3]))
    return ranked[0]


def _ask_choice(options):
    """Let the user pick among tier-2 options. Reads from the terminal, not stdin."""
    _err("Not one of my built-in tasks. Closest examples from tldr:")
    for i, (_, _, name, desc, cmd) in enumerate(options, 1):
        _err(f"  {i}) {desc}\n     {cmd}")
    try:
        with open("/dev/tty") as tty:
            sys.stderr.write(f"Pick 1-{len(options)} (Enter = 1, q = cancel): ")
            sys.stderr.flush()
            ans = tty.readline().strip().lower()
    except OSError:
        return options[0]
    if ans in ("q", "n", "no"):
        return None
    if ans.isdigit() and 1 <= int(ans) <= len(options):
        return options[int(ans) - 1]
    return options[0]


def _tier2_options(text):
    found = [r for r in lookup.search(text, k=6)
             if r[0] >= lookup.MIN_SCORE and r[1] >= lookup.MIN_COVERAGE]
    seen, options = set(), []
    for r in found:
        if r[4] not in seen:
            seen.add(r[4]); options.append(r)
    return options[:3]


def _tier2(text, options, interactive):
    clear_winner = len(options) == 1 or options[0][0] >= 1.8 * options[1][0]
    if clear_winner or not interactive:
        pick = options[0]
    else:
        pick = _ask_choice(options)
    if pick is None:
        return "cancel"
    files = S.files(text)
    paths = [p for p in [S.path_after_prep(text, None)] if p]
    urls = [u for u in [S.url(text)] if u]
    cmd = lookup.adapt(pick[4], files, paths, urls)
    note = f"From tldr ({pick[2]}): {pick[3]}"
    if lookup.has_placeholders(cmd):
        note += "  Replace the {{...}} parts before pressing Enter."
    return cmd, note


def suggest(text, explain=False, interactive=False):
    """Return (level, command, reason, note, on_empty)."""
    intent, conf = _tier1(text, explain)
    command, note, on_empty = None, "", ""

    options = []
    if conf < SURE and not (intent == "none" and conf >= NONE_CONFIDENCE):
        options = _tier2_options(text)
        if explain:
            for r in options:
                _err(f"tier 2: {r[0]:.1f} cov={r[1]:.2f} [{r[2]}] {r[4]}")
    use_tier1 = intent != "none" and (conf >= SURE or (conf >= MIN_CONFIDENCE and not
                (options and options[0][1] >= STRONG_COVERAGE)))

    if use_tier1:
        if intent == "mount_drive":
            from .drives import mount_command
            command, note = mount_command(text)
            if not command:
                return "unknown", "", note, "", ""
        else:
            command = INTENTS[intent][0](text)
        if not command:
            return ("unknown", "", f"Looks like '{intent.replace('_', ' ')}', but I couldn't tell which "
                    "file, folder or name. Try being more specific.", "", "")
        if intent in PATH_INTENTS:
            note = _missing_path_note(command)
            if intent == "find_file" and note.startswith("/mnt/"):
                note = note.split(" Drives are")[0] + " Mount it first:  cmd mount drive " + command.split()[1][-1]
        if intent == "open_app" and command.startswith("nohup "):
            import shutil
            exe = command.split()[1]
            if not shutil.which(exe):
                if "chrome" in exe:
                    note = ("Chrome isn't installed, and Ubuntu's apt doesn't carry it. Get the .deb from "
                            "google.com/chrome, or use Chromium:  cmd install chromium")
                else:
                    note = f"{exe} isn't installed. Try:  cmd install {exe}"
        if not note and intent in FILE_INTENTS:
            note = _missing_file_note(text)
        on_empty = SEARCHES.get(intent, "")
    elif options:
        t2 = _tier2(text, options, interactive)
        if t2 == "cancel":
            return "unknown", "", "Cancelled.", "", ""
        command, note = t2
    # Tier 3 (optional local LLM) plugs in here.

    if not command:
        return "unknown", "", "I'm not sure how to do that yet.", "", ""
    level, reasons = safety.check(command)
    if lookup.has_placeholders(command):
        reasons.append("has {{...}} blanks to fill in")
        if level == "safe":
            level = "caution"
    return level, command, "; ".join(reasons), note, on_empty


HELP = """cmd. - plain English in, Linux command out (offline)

usage:
  cmd <what you want to do>      e.g.  cmd install firefox
  cmd --explain <request>        show what each tier thinks, run nothing
  cmd --misses                   requests I couldn't handle (kept only on this machine)
  cmd --forget                   clear that list
  cmd --help | --version | --uninstall

The command lands on an editable line: Enter runs it, Ctrl+C cancels.
Dangerous commands need you to type 'yes'; blocked ones never run.
Tip: quote requests with an apostrophe:  cmd "what's my ip"
"""


def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        sys.stderr.write(HELP)
        return 1
    if argv and argv[0] in ("-V", "--version"):
        from . import __version__
        _err(f"cmd. {__version__}")
        return 1
    if argv and argv[0] == "--misses":
        _err(misses.report()); return 1
    if argv and argv[0] == "--forget":
        _err(misses.forget()); return 1
    if argv and argv[0] == "--log-edit":         # wrapper: request, suggested, final
        misses.log("edited", *argv[1:4]); return 0
    if argv and argv[0] == "--check":          # used by the shell wrapper after you edit
        level, reasons = safety.check(" ".join(argv[1:]))
        print(SEP.join([level, "; ".join(reasons)]))
        return 0
    explain = bool(argv) and argv[0] == "--explain"
    if explain:
        argv = argv[1:]
    text = " ".join(argv).strip()
    if not text:
        _err("usage: cmd <what you want to do>")
        return 1
    result = suggest(text, explain, interactive=not explain)
    if explain:
        level, command, reason, note, _ = result
        _err(f"result: [{level}] {command or '(none)'}" + (f"  ({reason})" if reason else ""))
        if note:
            _err(f"note:   {note}")
        return 1                                # wrapper prints nothing, runs nothing
    level, command, reason, note, _ = result
    if level == "unknown":              # includes cancelled tldr menus: those options missed too
        misses.log("unknown", text)
    elif note.startswith("From tldr"):
        misses.log("tldr", text, command)
    print(SEP.join(x.replace(SEP, " ").replace("\n", " ") for x in result))
    return 2 if result[0] == "unknown" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
