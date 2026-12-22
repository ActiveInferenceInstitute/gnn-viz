"""Reject independent source and publication failures even on an offline page."""

import unittest

from scripts.verify_edition import GUIDES, check_html, check_pair


class Edition(unittest.TestCase):
    def setUp(self):
        self.commit = "8" * 40
        self.output = b'<p id="method">Text</p><a href="#method">Methods</a><img src="data:image/svg+xml;base64,YQ==" alt="one">'
        self.pair = {
            "mode": "paired",
            "tracked": {
                "mode": "tracked",
                "commit": self.commit,
                "pages": sorted(GUIDES),
                "checked": 10,
                "missing": [],
                "disallowed": [],
            },
            "staged": {
                "mode": "staged",
                "commit": self.commit,
                "pages": ["index.html"],
                "checked": 0,
                "missing": [],
                "disallowed": [],
                "sha256": {"index.html": "4" * 64},
            },
        }

    def test_local_image_bytes_and_ids(self):
        self.assertEqual(check_html(self.output, [b"a"]), 1)
        for before, after in (
            (b"#method", b"#absent"),
            (b"YQ==", b"Yg=="),
            (b"one", b""),
            (b"data:", b"https:"),
            (b"#method", b"other.pdf"),
        ):
            with self.subTest(before=before), self.assertRaises(ValueError):
                check_html(self.output.replace(before, after), [b"a"])
        with self.assertRaises(ValueError):
            check_html(self.output + self.output, [b"a", b"a"])

    def test_two_resolution_modes(self):
        check_pair(self.pair, self.commit, "4" * 64)
        for side in ("tracked", "staged"):
            row = self.pair[side]
            for k, v in (("missing", ["lost"]), ("commit", "2" * 40), ("pages", [])):
                previous = row[k]
                row[k] = v
                with self.subTest(side=side, k=k), self.assertRaises(ValueError):
                    check_pair(self.pair, self.commit, "4" * 64)
                row[k] = previous
        with self.assertRaises(ValueError):
            check_pair(self.pair, self.commit, "9" * 64)

    def test_link_report_without_the_verdict_keys_is_a_value_error(self):
        """A truncated report must fail the tool's contract, not raise KeyError."""
        for side in ("tracked", "staged"):
            row = self.pair[side]
            for key in ("missing", "disallowed", "pages", "mode"):
                previous = row.pop(key)
                with self.subTest(side=side, key=key), self.assertRaises(ValueError):
                    check_pair(self.pair, self.commit, "4" * 64)
                row[key] = previous
        pair = dict(self.pair)
        del pair["mode"]
        with self.assertRaises(ValueError):
            check_pair(pair, self.commit, "4" * 64)
