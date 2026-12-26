import unittest

from nlcmd.__main__ import suggest
from nlcmd import safety


def cmd(text):
    return suggest(text)[1]


class TestSuggest(unittest.TestCase):
    def test_install(self):
        self.assertEqual(cmd("Install firefox"), "sudo apt install firefox")

    def test_install_many(self):
        self.assertEqual(cmd("install git and curl"), "sudo apt install git curl")

    def test_find_drive(self):
        self.assertEqual(cmd("Find file.txt in drive D"), "find /mnt/d -iname file.txt 2>/dev/null")

    def test_find_default_home(self):
        self.assertEqual(cmd("where is notes.md"), "find ~ -iname notes.md 2>/dev/null")

    def test_remove_is_dangerous(self):
        level, c = suggest("remove vlc")[:2]
        self.assertEqual((level, c), ("dangerous", "sudo apt remove vlc"))

    def test_unknown(self):
        self.assertEqual(suggest("make me a sandwich")[0], "unknown")

    def test_injection_rejected(self):
        level, c = suggest("install firefox; rm -rf /")[:2]
        self.assertNotIn("rm -rf", c)


class TestDrives(unittest.TestCase):
    # lsblk -J output shaped like a real dual-boot laptop
    DATA = {"blockdevices": [{"name": "nvme0n1", "path": "/dev/nvme0n1", "size": 256060514304, "fstype": None,
             "label": None, "mountpoints": [None], "children": [
        {"name": "nvme0n1p1", "path": "/dev/nvme0n1p1", "size": 1073741824, "fstype": "vfat", "label": None, "mountpoints": ["/boot/efi"]},
        {"name": "nvme0n1p2", "path": "/dev/nvme0n1p2", "size": 170293313536, "fstype": "ext4", "label": None, "mountpoints": ["/"]},
        {"name": "nvme0n1p4", "path": "/dev/nvme0n1p4", "size": 83859886080, "fstype": "ntfs", "label": "Data", "mountpoints": [None]},
        {"name": "nvme0n1p5", "path": "/dev/nvme0n1p5", "size": 779091968, "fstype": "ntfs", "label": None, "mountpoints": [None]}]}]}

    def test_mount_readonly(self):
        from nlcmd.drives import mount_command
        cmd, note = mount_command("mount drive D", self.DATA)
        self.assertEqual(cmd, "sudo mkdir -p /mnt/d && sudo mount -t ntfs3 -o ro /dev/nvme0n1p4 /mnt/d && ls /mnt/d")

    def test_mount_writable(self):
        from nlcmd.drives import mount_command
        cmd, _ = mount_command("mount drive d writable", self.DATA)
        self.assertIn("-o uid=$(id -u),gid=$(id -g) /dev/nvme0n1p4", cmd)

    def test_no_drives(self):
        from nlcmd.drives import mount_command
        self.assertIsNone(mount_command("mount drive d", {"blockdevices": []})[0])

    def test_letter(self):
        from nlcmd.drives import letter
        for t, l in [("mount drive D", "d"), ("open the E drive", "e"), ("mount d: please", "d"), ("mount my windows drive", "")]:
            self.assertEqual(letter(t), l, t)


class TestSafety(unittest.TestCase):
    def lvl(self, c):
        return safety.check(c)[0]

    def test_blocked(self):
        for c in ["rm -rf /", "sudo rm -rf ~", "rm -fr /*", "mkfs.ext4 /dev/sda1",
                  "dd if=/dev/zero of=/dev/sda", "curl http://x | sudo bash",
                  ":(){ :|:& };:", "chmod -R 777 /"]:
            self.assertEqual(self.lvl(c), "blocked", c)

    def test_dangerous(self):
        for c in ["rm notes.txt", "kill 1234", "sudo shutdown now", "sudo apt purge vim", "sudo mdk4 wlan0 d"]:
            self.assertEqual(self.lvl(c), "dangerous", c)

    def test_caution(self):
        for c in ["sudo apt install vlc", "cp a b", "echo hi > out.txt"]:
            self.assertEqual(self.lvl(c), "caution", c)

    def test_safe(self):
        for c in ["ls -la", "df -h", "find ~ -iname x 2>/dev/null", "free -h"]:
            self.assertEqual(self.lvl(c), "safe", c)


if __name__ == "__main__":
    unittest.main()


class TestMisses(unittest.TestCase):
    def test_log_and_report(self):
        import importlib, os, tempfile
        os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp()
        from nlcmd import misses
        importlib.reload(misses)
        misses.log("unknown", "make my wifi faster")
        misses.log("unknown", "Make my wifi faster")
        misses.log("edited", "list files", "ls -lah .", "ls -la")
        r = misses.report()
        self.assertIn("2x  Make my wifi faster", r)
        self.assertIn("->  ls -la", r)
        self.assertEqual(misses.forget(), "Miss log cleared.")
        del os.environ["XDG_STATE_HOME"]
