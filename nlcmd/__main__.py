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

from . import ai, lookup, misses, model, safety, saved
from . import slots as S
from .intents import INTENTS

MIN_CONFIDENCE = 0.5     # tier 1 must be at least this sure
SURE = 0.85              # above this, tier 1 wins outright
NONE_CONFIDENCE = 0.85   # tier 1 this sure it's out of scope -> don't even try tier 2
STRONG_COVERAGE = 0.75   # a tier-2 match covering this much of the request beats an unsure tier 1
SEP = "\x1f"

SEARCHES = {"find_file": "Nothing found.", "find_text": "No matches.",
            "recent_files": "No files in that time window.", "history_search": "Not in your history.",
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


_EXPLAIN = re.compile(r"^(?:explain|what does|what do|meaning of)\s+(.+?)(?:\s+(?:do|does|mean))?\s*\??$", re.I)


def _explain(text):
    """'explain tar -xzf a.tgz' -> print what it does. Returns True if handled."""
    m = _EXPLAIN.match(text.strip())
    if not m:
        return False
    target = m.group(1).strip().strip("`'\"")
    cfg = ai.active()
    if cfg:
        try:
            _err(ai.explain(target, cfg))
            level, reasons = safety.check(target)
            if level in ("dangerous", "blocked"):
                _err(f"cmd. safety check ({level}): {'; '.join(reasons)}")
            _err(f"(explained by {cfg['provider']} · {cfg['model']})")
            return True
        except ai.AIError as e:
            _err(f"AI unavailable ({e}); explaining offline.")
    found = lookup.explain(target)
    if not found:
        return False
    name, summary, examples = found
    level, reasons = safety.check(target)
    _err(f"{name}: {summary}")
    if examples:
        _err("Closest examples:")
        for desc, cmd in examples:
            _err(f"  - {desc}\n      {cmd}")
    m = re.search(r"\bchmod\s+(?:-R\s+)?([0-7]{3})\b", target)
    if m:
        names = {"7": "read, write, run", "6": "read, write", "5": "read, run", "4": "read only",
                 "3": "write, run", "2": "write only", "1": "run only", "0": "nothing"}
        o, g, x = m.group(1)
        _err(f"{m.group(1)} means: owner can {names[o]}; group can {names[g]}; everyone else can {names[x]}.")
    if level in ("dangerous", "blocked"):
        _err(f"Warning ({level}): {'; '.join(reasons)}")
    _err("(source: tldr-pages, CC BY 4.0)")
    return True


def _not_installed_note(command):
    """'brightnessctl isn't installed. Try: cmd install brightnessctl'."""
    import shutil
    from .everyday import PACKAGE_OF
    if "$(" in command.split("|")[0] and not command.startswith("upower"):
        return ""
    words = [w for w in command.replace("&&", " ").replace(";", " ").split()]
    while words and words[0] in ("sudo", "nohup", "env", "time"):
        words = words[1:]
    if not words:
        return ""
    exe = words[0]
    if exe in ("fc", "cd", "echo", "paste") or shutil.which(exe):
        return ""
    if "chrome" in exe:
        return ("Chrome isn't installed, and Ubuntu's apt doesn't carry it. Get the .deb from "
                "google.com/chrome, or use Chromium:  cmd install chromium")
    pkg = PACKAGE_OF.get(exe, exe)
    return f"{exe} isn't installed. Try:  cmd install {pkg}"


def _local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "<your-ip>"


def _tier1(text, explain):
    ranked = model.predict(text)
    if explain:
        _err("tier 1:", ", ".join(f"{n} {p:.2f}" for n, p in ranked[:3]))
    (top, p1), (second, p2) = ranked[0], ranked[1]
    if top != "none" and second != "none" and p1 + p2 >= 0.9:
        return top, max(p1, SURE)    # torn between two built-ins: still a built-in, not tldr
    return top, p1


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


_VOCAB = {}


def _unseen_words(intent, text, command):
    """Content words the intent never saw in training and the command didn't use.

    'list usb devices' -> list_disks never saw 'usb'... so maybe it's really lsusb.
    """
    if intent not in _VOCAB:
        vocab = set()
        for ph in INTENTS[intent][1]:
            vocab |= set(lookup.tokens(re.sub(r"\{\w+\}", " ", ph)))
        _VOCAB[intent] = vocab
    used = set(lookup.tokens(command)) | set(re.findall(r"[\w.\-]+", command.lower()))
    return [w for w in lookup.tokens(text) if w not in _VOCAB[intent] and w not in used and not w.isdigit()]


def _finish(command, note, on_empty=""):
    level, reasons = safety.check(command)
    if lookup.has_placeholders(command):
        reasons.append("has {{...}} blanks to fill in")
        if level == "safe":
            level = "caution"
    return level, command, "; ".join(reasons), note, on_empty


def suggest(text, explain=False, interactive=False, use_ai=True):
    """Return (level, command, reason, note, on_empty)."""
    hit = saved.match(text)
    if hit:
        level, reasons = safety.check(hit[1])
        return level, hit[1], "; ".join(reasons), f"Your saved command '{hit[0]}'", ""
    cfg = ai.active() if use_ai else None
    fallback = ""
    if cfg:                                   # tier 0: your own AI model answers everything
        try:
            command, note = ai.suggest(text, cfg)
            if explain:
                _err(f"tier 0 (AI): {command or '(no command)'}")
            if not command:
                return "unknown", "", note, "", ""
            return _finish(command, note)
        except ai.AIError as e:
            fallback = f"AI unavailable ({e}); used the offline engine. "
            if explain:
                _err(f"tier 0 (AI) failed: {e}")
    result = _offline(text, explain, interactive)
    if fallback and result[0] != "unknown":
        result = result[:3] + ((fallback + result[3]).strip(),) + result[4:]
    elif fallback:
        result = result[:2] + (fallback + result[2],) + result[3:]
    return result


def _offline(text, explain=False, interactive=False):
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

    if use_tier1 and intent in INTENTS and intent != "mount_drive":
        probe = INTENTS[intent][0](text)
        unseen = [w for w in _unseen_words(intent, text, probe or "") if lookup.doc_freq(w) < 500]
        if unseen:
            if not options:
                options = _tier2_options(text)
            if explain:
                _err(f"words tier 1 never trained on: {unseen}")
            if options and options[0][1] >= STRONG_COVERAGE and any(
                    u in options[0][2] or u in lookup.tokens(options[0][3] + " " + options[0][4]) for u in unseen):
                use_tier1 = False             # tldr knows the word the built-in doesn't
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
        if intent not in ("install_pkg", "remove_pkg", "search_pkg", "app_version", "install_deb"):
            note = note or _not_installed_note(command)
        if intent == "why_slow":
            from .everyday import slow_hints
            note = slow_hints()
        if intent == "share_folder":
            note = (f"Open http://{_local_ip()}:8000 on your phone (same Wi-Fi). Anyone on this network "
                    "can see these files while it runs; Ctrl+C stops it.")
        if not note and intent in FILE_INTENTS:
            note = _missing_file_note(text)
        on_empty = SEARCHES.get(intent, "")
    elif options and not (intent == "none" and conf >= 0.5 and options[0][1] < STRONG_COVERAGE):
        t2 = _tier2(text, options, interactive)
        if t2 == "cancel":
            return "unknown", "", "Cancelled.", "", ""
        command, note = t2
    if not command:
        hint = "" if ai.load() else " Connect an AI model for anything:  cmd key add"
        return "unknown", "", "I'm not sure how to do that yet." + hint, "", ""
    return _finish(command, note, on_empty)


HELP_TOP = """cmd. - plain English in, Linux command out. Works offline; nothing runs until you press Enter.

Things you can ask (just type them after cmd):
  Apps        install firefox, remove vlc, update everything, open vscode, what version of python
  Files       find notes.txt, find "todo" in my code, biggest files in downloads, zip my photos folder
  Disk        how much space is left, free up space, what's using my disk
  Speed       my laptop is slow, what's using my cpu, kill chrome
  Network     whats my ip, is google down, is port 8080 open, download https://...
  Wi-Fi       show wifi networks, show wifi password, restart wifi, turn bluetooth off
  Drives      mount drive D, unmount drive D, list my disks
  Sound etc.  volume 50, brightness 70, take a screenshot, battery status, no sound
  System      system logs, fix broken packages, shut down in 30 minutes, change my password
  Anything else: I search ~31,000 examples from tldr-pages, or ask your AI model if you added one.

Handy:
  cmd explain <command>      what a command does, in plain English
  cmd save [name]            save the last command you ran
  cmd saved                  list your saved commands; run one with  cmd <name>
  cmd unsave <name>          remove one  (cmd rename <old> <new> to rename)
  cmd key add                connect your own AI (OpenAI, Claude, Gemini, OpenRouter, Ollama...)
  cmd key | cmd key test     see or test it;  cmd ai off / on  pauses it;  cmd key remove
  cmd --offline <request>    skip the AI once
  cmd --explain <request>    show what I'd do and why, run nothing
  cmd --misses               what I couldn't handle (kept only on this machine; cmd --forget clears it)
  cmd --version | --uninstall

On the editable line: Enter runs, Ctrl+C cancels, Up/Down browse history, Tab completes,
Right arrow takes the grey suggestion (zsh). Dangerous commands need 'yes'; blocked ones never run.
Tip: quote requests with an apostrophe:  cmd "what's my ip"
"""


def help_text():
    rows = saved.load()
    if not rows:
        return HELP_TOP
    names = ", ".join(r[0] for r in rows[:12]) + (" ..." if len(rows) > 12 else "")
    return HELP_TOP + f"\nYour saved commands: {names}\n"


HELP = HELP_TOP

_HELP_RE = re.compile(
    r"^(?:\?+|help|halp|usage|examples?|features|commands|"
    r"(?:show |give )?(?:me )?(?:some )?(?:help|examples|usage)(?: me)?|"
    r"how (?:do|can|should) i (?:use|work) (?:this|you|it|cmd\.?)(?: tool)?|"
    r"how does (?:this|it|cmd\.?) work|"
    r"what (?:can|could|do|does|will|should) (?:you|u|i|cmd\.?|this|it)(?: tool)? (?:do|ask|type)(?: for me)?|"
    r"what are you|who are you|what is (?:this|cmd\.?)|what can i (?:ask|do|type)(?: you| here)?|"
    r"what do you know|list (?:your |all )?(?:features|commands|tasks|skills))[\s?!.]*$", re.I)
_SAVE_RE = re.compile(r"^(?:save|keep|fav|favorite|favourite|bookmark)(?: (?:this|it|that|last|last one|the last one))?"
                      r"(?: (?:as|named|called))?(?: ([\w.\-]+))?$", re.I)
_SAVED_RE = re.compile(r"^(?:saved|my saved|list saved|show saved|(?:show |list )?(?:my )?saved commands|"
                       r"favorites|favourites|favs|bookmarks|my commands)[\s?]*$", re.I)
_UNSAVE_RE = re.compile(r"^(?:unsave|delete saved|remove saved|unfav|unbookmark) ([\w.\-]+)$", re.I)
_KEY_RE = re.compile(r"^(?:key|keys|ai|api key|api|model)(?: (add|set|setup|connect|new|change|status|show|"
                     r"test|check|remove|delete|rm|forget|off|pause|disable|on|resume|enable|models|list|"
                     r"model|use)(?: (.+))?)?$", re.I)
_CONNECT_RE = re.compile(r"^(?:connect|add|set ?up|use) (?:an? |my )?(?:ai|api key|key|model|llm)"
                         r"(?: (\w+))?$", re.I)
_RENAME_RE = re.compile(r"^rename ([\w.\-]+) (?:to |as )?([\w.\-]+)$", re.I)


def _info(message):
    _err(message)
    print(SEP.join(["info", "", "", "", ""]))
    return 0


def _control(text, history_line=None):
    """help / save / saved / unsave / rename. Returns an exit code, or None if not one of these."""
    t = text.strip()
    m = _CONNECT_RE.match(t)
    if m:
        return _info(ai.setup((m.group(1) or "").lower() or None))
    m = _KEY_RE.match(t)
    if m:
        verb, arg = (m.group(1) or "status").lower(), (m.group(2) or "").strip()
        if verb in ("add", "set", "setup", "connect", "new", "change"):
            return _info(ai.setup(arg.lower() or None))
        if verb in ("test", "check"):
            return _info(ai.test())
        if verb in ("remove", "delete", "rm", "forget"):
            return _info(ai.remove())
        if verb in ("off", "pause", "disable"):
            return _info(ai.toggle(False))
        if verb in ("on", "resume", "enable"):
            return _info(ai.toggle(True))
        if verb in ("models", "list"):
            return _info(ai.models())
        if verb in ("model", "use"):
            return _info(ai.set_model(arg) if arg else ai.models())
        return _info(ai.status())
    if _HELP_RE.match(t):
        return _info(help_text().rstrip("\n"))
    m = _SAVE_RE.match(t)
    if m:
        command = history_line if history_line is not None else saved.last()[1]
        return _info(saved.save(m.group(1), command))
    if _SAVED_RE.match(t):
        return _info(saved.listing())
    m = _UNSAVE_RE.match(t)
    if m:
        return _info(saved.unsave(m.group(1)))
    m = _RENAME_RE.match(t)
    if m and any(r[0] == m.group(1).lower() for r in saved.load()):
        return _info(saved.rename(m.group(1).lower(), m.group(2)))
    return None


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        sys.stderr.write(help_text())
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
    history_line = None
    if argv and argv[0] == "--save":             # wrapper: --save <last shell command> <request words...>
        history_line, argv = (argv[1] if len(argv) > 1 else ""), argv[2:]
    use_ai = True
    if argv and argv[0] in ("--offline", "-o"):
        use_ai, argv = False, argv[1:]
        ai.OFFLINE = True
    explain = bool(argv) and argv[0] == "--explain"
    if explain:
        argv = argv[1:]
    text = " ".join(argv).strip()
    if not text:
        _err("usage: cmd <what you want to do>")
        return 1
    if not explain:
        code = _control(text, history_line)
        if code is not None:
            return code
    if _explain(text):
        print(SEP.join(["info", "", "", "", ""]))
        return 0
    result = suggest(text, explain, interactive=not explain, use_ai=use_ai)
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
