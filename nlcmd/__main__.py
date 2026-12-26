"""Engine entry point.

Usage:  python3 -m nlcmd install firefox
        python3 -m nlcmd --explain install firefox     (shows the model's top guesses)
Output (one line, fields separated by \\x1f, for the bash wrapper):
    <level> <command> <reason>
Exit code 0 = suggestion found, 2 = not understood.
"""
import sys

from . import model, safety
from .intents import INTENTS

MIN_CONFIDENCE = 0.5
SEP = "\x1f"  # unit separator: safe even when a field is empty


def suggest(text: str, explain=False):
    """Return (level, command, reason) or ('unknown', '', message)."""
    ranked = model.predict(text)
    if explain:
        for name, p in ranked[:3]:
            print(f"  {name:16s} {p:.2f}", file=sys.stderr)
    intent, conf = ranked[0]
    if intent == "none" or conf < MIN_CONFIDENCE:
        # Tier 2 (offline tldr lookup) and tier 3 (optional LLM) plug in here.
        return "unknown", "", "I'm not sure how to do that yet."
    command = INTENTS[intent][0](text)
    if not command:
        return "unknown", "", f"Looks like '{intent.replace('_', ' ')}', but I couldn't tell which file, folder or name. Try being more specific."
    level, reasons = safety.check(command)
    return level, command, "; ".join(reasons)


def main(argv):
    explain = bool(argv) and argv[0] == "--explain"
    if explain:
        argv = argv[1:]
    text = " ".join(argv).strip()
    if not text:
        print("usage: cmd <what you want to do>", file=sys.stderr)
        return 1
    result = suggest(text, explain)
    print(SEP.join(result))
    return 2 if result[0] == "unknown" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
