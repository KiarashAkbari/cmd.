"""Real-world eval: hand-written requests NOT taken from the training phrases.

Prints accuracy; fails only if it drops below the floor, so it tracks quality over time.
"""
import unittest

from nlcmd.__main__ import suggest

CASES = [
    ("could you put vlc on my computer", "sudo apt install vlc"),
    ("I need gimp", "sudo apt install gimp"),
    ("install htop please", "sudo apt install htop"),
    ("uninstall steam", "sudo apt remove steam"),
    ("get rid of vim", "sudo apt remove vim"),
    ("update my packages", "sudo apt update && sudo apt upgrade"),
    ("where's resume.pdf", "find ~ -iname resume.pdf 2>/dev/null"),
    ("find budget.xlsx in documents", "find ~/Documents -iname budget.xlsx 2>/dev/null"),
    ("search for photo.png on drive e", "find /mnt/e -iname photo.png 2>/dev/null"),
    ("which files have the word secret in them", "grep -rni secret . 2>/dev/null"),
    ("how much free space is on my disk", "df -h"),
    ("how big is my downloads folder", "du -sh ~/Downloads"),
    ("how much memory is free", "free -h"),
    ("what processor is in this machine", "lscpu"),
    ("what's hogging my cpu", "ps aux --sort=-%cpu | head -n 15"),
    ("kill firefox", "pkill firefox"),
    ("kill process 4321", "kill 4321"),
    ("show me what's in /etc", "ls -lah /etc"),
    ("what directory am i in", "pwd"),
    ("make a folder named backup", "mkdir -p backup"),
    ("unzip photos.zip", "unzip photos.zip"),
    ("extract linux.tar.gz", "tar -xf linux.tar.gz"),
    ("copy notes.txt to desktop", "cp -r notes.txt ~/Desktop"),
    ("move song.mp3 to music", "mv song.mp3 ~/Music"),
    ("delete old.log", "rm old.log"),
    ("make run.sh executable", "chmod +x run.sh"),
    ("show me the contents of todo.txt", "cat todo.txt"),
    ("is ssh running", "systemctl status ssh"),
    ("restart nginx", "sudo systemctl restart nginx"),
    ("what's my ip address", "ip -brief address"),
    ("what is on port 8080", "sudo ss -tulpn | grep ':8080\\b'"),
    ("ping google.com", "ping -c 4 google.com"),
    ("download https://example.com/a.zip", "wget https://example.com/a.zip"),
    ("which version of ubuntu is this", ("lsb_release -a", "lsb_release -d")),
    ("restart the computer", "sudo reboot"),
    ("turn off my laptop", "sudo shutdown now"),
    ("what drives are plugged in", "lsblk -e7 -o NAME,SIZE,TYPE,FSTYPE,LABEL,MOUNTPOINTS"),
    ("show me errors in the system log", "journalctl -p err -b --no-pager | tail -n 50"),
    ("compare old.txt and new.txt", "diff -u old.txt new.txt"),
    ("open https://example.com", "xdg-open https://example.com"),
    ("open report.pdf", "xdg-open report.pdf"),
    ("what's the weather today", None),
    ("write me a song", None),
]
FLOOR = 0.85


class TestEval(unittest.TestCase):
    def test_accuracy(self):
        ok, misses = 0, []
        for text, want in CASES:
            level, got = suggest(text)[:2]
            got = None if level == "unknown" else got
            if got == want or (isinstance(want, tuple) and got in want):
                ok += 1
            else:
                misses.append(f"  {text!r}\n    want: {want}\n    got:  {got}")
        acc = ok / len(CASES)
        print(f"\nreal-world accuracy: {ok}/{len(CASES)} = {acc:.0%}")
        if misses:
            print("misses:\n" + "\n".join(misses))
        self.assertGreaterEqual(acc, FLOOR)


if __name__ == "__main__":
    unittest.main()
