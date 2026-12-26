"""Tier-2 eval: long-tail requests outside the 37 built-in tasks.

A case passes if the expected tool is among the (up to) 3 options the user is shown.
Prints the hit rate; fails only below the floor.
"""
import unittest

from nlcmd import model
from nlcmd.__main__ import _tier2, NONE_CONFIDENCE
from nlcmd import lookup

CASES = [
    ("convert video.mp4 to gif", "ffmpeg"), ("download youtube video", "yt-dlp|youtube-dl"),
    ("clone a git repository", "git"), ("show git log graph", "git-log"),
    ("create a python virtual environment", "venv"), ("list usb devices", "lsusb"),
    ("check battery status", "acpi|upower"), ("change my password", "passwd"),
    ("add a new user", "useradd|adduser"), ("resize image photo.jpg", "magick|convert|mogrify"),
    ("show last 50 lines of app.log", "tail"), ("generate ssh key", "ssh-keygen"),
    ("list pci devices", "lspci"), ("show kernel messages", "dmesg"),
    ("schedule a cron job", "crontab"), ("show file differences between a.txt and b.txt", "diff"),
    ("calculate sha256 of file.iso", "sha256sum"), ("encrypt a file with gpg", "gpg"),
    ("show system logs", "journalctl"), ("pretty print json file", "jq"),
    ("count words in essay.txt", "wc"), ("set screen resolution", "xrandr"),
    ("enable the firewall", "ufw"), ("show directory tree", "tree"),
    ("list open files", "lsof"), ("show dns records for example.com", "dig|nslookup|host"),
]
FLOOR = 0.6


def options(text):
    found = [r for r in lookup.search(text, k=6)
             if r[0] >= lookup.MIN_SCORE and r[1] >= lookup.MIN_COVERAGE]
    names = []
    for r in found:
        if r[2] not in names:
            names.append(r[2])
    return names[:3]


class TestTier2(unittest.TestCase):
    def test_hit_rate(self):
        ok, misses = 0, []
        for text, want in CASES:
            got = options(text)
            if any(n in want.split("|") for n in got):
                ok += 1
            else:
                misses.append(f"  {text!r}: want {want}, got {got}")
        rate = ok / len(CASES)
        print(f"\ntier-2 hit rate (tool in top 3): {ok}/{len(CASES)} = {rate:.0%}")
        if misses:
            print("misses:\n" + "\n".join(misses))
        self.assertGreaterEqual(rate, FLOOR)


if __name__ == "__main__":
    unittest.main()
