"""Engine entry point.

Usage:  python3 -m nlcmd install firefox
Output (one line, fields separated by \x1f, for the bash wrapper):
    <level> <command> <reason>
Exit code 0 = suggestion found, 2 = not understood.
"""
import sys

from . import rules, safety

MIN_CONFIDENCE = 0.6
SEP = "\x1f"  # unit separator: safe even when a field is empty


def suggest(text: str):
    hit = rules.match(text)
    # Tier 2 (tldr lookup) and tier 3 (optional LLM) plug in here later.
    if not hit or hit[1] < MIN_CONFIDENCE:
        return None
    command = hit[0]
    level, reasons = safety.check(command)
    return level, command, "; ".join(reasons)


def main(argv):
    text = " ".join(argv).strip()
    if not text:
        print("usage: cmd <what you want to do>", file=sys.stderr)
        return 1
    result = suggest(text)
    if result is None:
        print(SEP.join(["unknown", "", "I'm not sure how to do that yet."]))
        return 2
    print(SEP.join(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
