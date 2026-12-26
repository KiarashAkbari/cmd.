"""Everyday built-ins: hand-written beginner requests (not the training phrases)."""
import unittest

from nlcmd.__main__ import suggest

CASES = [
    ("my hard drive is almost full", "free_space", "sudo apt autoremove"),
    ("why is my laptop so laggy", "why_slow", "ps -eo comm=,pcpu=,rss="),
    ("apt says broken packages", "fix_broken", "dpkg --configure -a"),
    ("could not get lock /var/lib/dpkg/lock-frontend", "apt_lock", "lsof"),
    ("internet not working", "restart_wifi", "NetworkManager"),
    ("my speakers have no sound", "restart_sound", "pipewire"),
    ("list wifi networks near me", "wifi_list", "nmcli device wifi list"),
    ("connect to wifi HomeNet", "wifi_connect", "connect HomeNet"),
    ("what's the wifi password", "wifi_password", "show-password"),
    ("turn wifi off", "wifi_toggle", "nmcli radio wifi off"),
    ("switch bluetooth on", "bluetooth", "rfkill unblock bluetooth"),
    ("turn the volume down", "volume", "-10%"),
    ("set volume to 40", "volume", "40%"),
    ("mute my laptop", "volume", "toggle"),
    ("make screen darker", "brightness", "10%-"),
    ("take a screenshot of an area", "screenshot", "gnome-screenshot -a"),
    ("is my battery charging", "battery", "upower"),
    ("is my cpu too hot", "temperature", ""),
    ("do i have internet right now", "online_check", "ping -c 2"),
    ("what's my public ip address", "public_ip", "ifconfig.me"),
    ("is github.com down", "site_down", "https://github.com"),
    ("what did i download today", "recent_files", "~/Downloads"),
    ("empty my trash", "empty_trash", "gio trash --empty"),
    ("install discord.deb", "install_deb", "sudo apt install ./discord.deb"),
    ("what was that docker command i ran", "history_search", "grep -i -- docker"),
    ("permission denied on notes.txt", "fix_permissions", "chown -R $USER:$USER notes.txt"),
    ("share this folder with my phone", "share_folder", "http.server"),
    ("don't let my laptop sleep", "keep_awake", "systemd-inhibit"),
    ("shut down in 30 minutes", "shutdown_later", "shutdown +30"),
    ("what version of python do i have", "app_version", "python3 --version"),
    ("i want to change my password", "change_password", "passwd"),
    ("create a user called sara", "add_user", "sudo adduser sara"),
    ("make me an ssh key", "ssh_keygen", "ssh-keygen -t ed25519"),
]
FLOOR = 0.85


class TestEveryday(unittest.TestCase):
    def test_accuracy(self):
        ok, misses = 0, []
        for text, _, want in CASES:
            level, got = suggest(text)[:2]
            if level != "unknown" and want in got:
                ok += 1
            else:
                misses.append(f"  {text!r}\n    want: ...{want}...\n    got:  {got or level}")
        acc = ok / len(CASES)
        print(f"\neveryday accuracy: {ok}/{len(CASES)} = {acc:.0%}")
        if misses:
            print("misses:\n" + "\n".join(misses))
        self.assertGreaterEqual(acc, FLOOR)

    def test_risky_ones_need_confirmation(self):
        self.assertEqual(suggest("permission denied on notes.txt")[0], "dangerous")
        self.assertEqual(suggest("turn wifi off")[0], "safe")   # reversible, no root


if __name__ == "__main__":
    unittest.main()
