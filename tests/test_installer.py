#!/usr/bin/env python3
"""Tests of the macOS package scripts (postinstall, fdp-uninstall) in a scratch
volume: no root, nothing outside a temporary directory is touched.

    python3 tests/test_installer.py        # also run by ctest on macOS
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "packaging" / "macos"
APP_LINK = "/Applications/FDP Browser.app/Contents/Helpers/"
FILES = ["bin/fdp-ls", "share/fdp/fdp.yaml", "share/man/man1/fdp-ls.1", "share/zsh/site-functions/_fdp"]


@unittest.skipUnless(sys.platform == "darwin", "macOS package scripts")
class Installer(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.vol = self.tmp / "volume"
        self.local = self.vol / "usr/local"
        self.local.mkdir(parents=True)
        self.victim = self.vol / "valuable.txt"
        self.victim.write_text("keep me")

    def tearDown(self):
        self._tmp.cleanup()

    def install(self, ok=True):
        support = self.vol / "Library/Application Support/FDP Browser"
        stage = support / "usr-local"
        for f in FILES:
            p = stage / f
            p.parent.mkdir(parents=True, exist_ok=True)
            if f.startswith("bin/"):
                p.symlink_to(APP_LINK + p.name)
            else:
                p.write_text("payload " + f)
        r = subprocess.run(["bash", str(PKG / "scripts-cli/postinstall"), "unused", str(support), str(self.vol)],
                           capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def uninstall(self, *args):
        text = (PKG / "fdp-uninstall").read_text()
        self.assertIn('\nVOL=""\n', text)
        script = self.tmp / "fdp-uninstall"
        script.write_text(text.replace('\nVOL=""\n', '\nVOL="%s"\n' % self.vol).replace("@FILES@", "\n".join(FILES)))
        return subprocess.run(["bash", str(script), *args], capture_output=True, text=True)

    def test_install_and_uninstall(self):
        (self.local / "bin").mkdir()
        (self.local / "bin/other").write_text("not ours")
        self.install()
        self.assertEqual(os.readlink(self.local / "bin/fdp-ls"), APP_LINK + "fdp-ls")
        self.assertEqual((self.local / "share/fdp/fdp.yaml").read_text(), "payload share/fdp/fdp.yaml")
        self.install()                                         # upgrade over itself
        r = self.uninstall("--keep-app")
        self.assertEqual(r.returncode, 0, r.stderr)
        for f in FILES:
            self.assertFalse(os.path.lexists(self.local / f), f)
        self.assertTrue((self.local / "bin/other").exists())

    def test_forged_manifest_is_ignored(self):
        share = self.local / "share/fdp"
        share.mkdir(parents=True)
        forged = "app=%s\n%s/../../valuable.txt\n%s\n" % (self.vol / "precious", self.local, self.local / "bin/other")
        (self.vol / "precious").mkdir()
        (self.local / "bin").mkdir()
        (self.local / "bin/other").write_text("not ours")
        (share / "install-manifest.txt").write_text(forged)
        self.install()
        self.assertTrue(self.victim.exists())
        self.assertTrue((self.local / "bin/other").exists())
        self.assertFalse((share / "install-manifest.txt").exists())   # of an older version: removed
        (share / "install-manifest.txt").write_text(forged)
        r = self.uninstall("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("precious", r.stdout)
        self.assertNotIn("valuable", r.stdout)

    def test_directory_links_are_not_followed(self):
        outside = self.vol / "outside"
        outside.mkdir()
        (outside / "fdp-ls").write_text("keep me")
        (self.local / "bin").symlink_to(outside)
        r = self.install()
        self.assertIn("bin", r.stderr)
        self.assertEqual((outside / "fdp-ls").read_text(), "keep me")
        self.assertTrue((self.local / "share/fdp/fdp.yaml").exists())   # the rest is installed
        self.assertEqual(self.uninstall("--keep-app").returncode, 0)
        self.assertEqual((outside / "fdp-ls").read_text(), "keep me")

    def test_planted_file_links_are_replaced(self):
        for f in ("share/fdp/fdp.yaml", "share/man/man1/fdp-ls.1"):
            (self.local / f).parent.mkdir(parents=True)
        (self.local / "share/fdp/fdp.yaml").symlink_to(self.victim)
        d = self.vol / "somedir"
        d.mkdir()
        (self.local / "share/man/man1/fdp-ls.1").symlink_to(d)
        self.install()
        self.assertEqual(self.victim.read_text(), "keep me")
        self.assertFalse((self.local / "share/fdp/fdp.yaml").is_symlink())
        self.assertFalse((self.local / "share/man/man1/fdp-ls.1").is_symlink())
        self.assertEqual(list(d.iterdir()), [])

    def test_uninstall_keeps_tools_installed_by_hand(self):
        (self.local / "bin").mkdir()
        (self.local / "bin/fdp-ls").write_text("built from source")
        self.assertEqual(self.uninstall("--keep-app").returncode, 0)
        self.assertEqual((self.local / "bin/fdp-ls").read_text(), "built from source")


if __name__ == "__main__":
    unittest.main()
