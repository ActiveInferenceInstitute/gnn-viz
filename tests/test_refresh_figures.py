"""Stage manuscript artifact writes so a failed refresh never leaves a partial set."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.refresh_figures import write_artifacts


class RefreshWrites(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.paper = Path(self.tmp.name) / "paper"
        (self.paper / "figures").mkdir(parents=True)
        self.artifacts = {
            "figures/one.svg": b"new one",
            "two.json": b"new two",
        }
        (self.paper / "figures/one.svg").write_bytes(b"old one")
        (self.paper / "two.json").write_bytes(b"old two")

    def assert_original(self):
        self.assertEqual((self.paper / "figures/one.svg").read_bytes(), b"old one")
        self.assertEqual((self.paper / "two.json").read_bytes(), b"old two")
        self.assertEqual(
            {path.name for path in self.paper.iterdir()},
            {"figures", "two.json"},
        )

    def test_write_artifacts_replaces_every_target_without_leftovers(self):
        write_artifacts(self.paper, self.artifacts)
        for name, data in self.artifacts.items():
            self.assertEqual((self.paper / name).read_bytes(), data)
        self.assertEqual(
            {path.name for path in self.paper.iterdir()},
            {"figures", "two.json"},
        )

    def test_staging_failure_leaves_targets_unchanged(self):
        original = Path.write_bytes
        calls = 0

        def failing(path, data):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated staging failure")
            return original(path, data)

        with mock.patch.object(Path, "write_bytes", failing):
            with self.assertRaisesRegex(OSError, "staging failure"):
                write_artifacts(self.paper, self.artifacts)
        self.assert_original()

    def test_replace_failure_rolls_back_replaced_targets(self):
        original = os.replace
        calls = 0

        def failing(source, target):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated replace failure")
            return original(source, target)

        with mock.patch("scripts.refresh_figures.os.replace", failing):
            with self.assertRaisesRegex(OSError, "replace failure"):
                write_artifacts(self.paper, self.artifacts)
        self.assert_original()
