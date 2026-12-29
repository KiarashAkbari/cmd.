import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from nlcmd import saved
from nlcmd.__main__ import main, suggest


class TestSaved(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = [mock.patch.object(saved, "DIR", self.d),
                  mock.patch.object(saved, "PATH", os.path.join(self.d, "saved.tsv")),
                  mock.patch.object(saved, "LAST", os.path.join(self.d, "last.tsv"))]
        for p in self.p:
            p.start()
        with open(saved.LAST, "w") as f:
            f.write("whats my ip\tip -brief address\n")

    def tearDown(self):
        for p in self.p:
            p.stop()

    def run_main(self, *argv):
        err, out = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(out):
            main(list(argv))
        return err.getvalue(), out.getvalue()

    def test_save_auto_name_and_run(self):
        err, out = self.run_main("--save", "ip -brief address", "save")
        self.assertIn("Saved as 'ip'", err)
        self.assertTrue(out.startswith("info"))
        self.assertEqual(suggest("ip")[1], "ip -brief address")
        self.assertEqual(suggest("whats my ip")[1], "ip -brief address")   # same words -> saved version
        self.assertEqual(suggest("run ip")[1], "ip -brief address")

    def test_save_manual_command_with_name(self):
        err, _ = self.run_main("--save", "echo hi", "save", "as", "Greet")
        self.assertIn("Saved as 'greet'", err)
        self.assertEqual(saved.load()[0], ("greet", "", "echo hi"))

    def test_duplicate_and_reserved(self):
        self.run_main("--save", "echo hi", "save", "greet")
        self.assertIn("Already saved", self.run_main("--save", "echo hi", "save", "x")[0])
        self.assertIn("cmd.'s own words", self.run_main("--save", "echo yo", "save", "help")[0])

    def test_saved_unsave_rename(self):
        self.run_main("--save", "echo hi", "save", "greet")
        self.assertIn("greet", self.run_main("saved")[0])
        self.assertIn("Renamed", self.run_main("rename", "greet", "hello")[0])
        self.assertIn("Removed", self.run_main("unsave", "hello")[0])
        self.assertIn("No saved commands", self.run_main("saved")[0])

    def test_rename_files_still_works(self):
        self.assertEqual(self.run_main("rename", "a.txt", "to", "b.txt")[1].split("\x1f")[1], "mv a.txt b.txt")

    def test_saved_dangerous_still_checked(self):
        self.run_main("--save", "rm -rf ~/tmpstuff", "save", "clean")
        self.assertEqual(suggest("clean")[0], "dangerous")


class TestHelp(unittest.TestCase):
    def test_help_phrases(self):
        for t in ["help", "?", "what can you do", "what can u do?", "how do i use this", "what can i ask",
                  "examples", "how does it work", "what is cmd", "show me examples"]:
            err, out = io.StringIO(), io.StringIO()
            with redirect_stderr(err), redirect_stdout(out):
                main(t.split())
            self.assertIn("Things you can ask", err.getvalue(), t)
            self.assertTrue(out.getvalue().startswith("info"), t)

    def test_not_help(self):
        self.assertNotEqual(suggest("help me install firefox")[1], "")
        self.assertEqual(suggest("help me install firefox")[1], "sudo apt install firefox")
