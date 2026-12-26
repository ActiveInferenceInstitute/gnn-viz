"""Reject independent source and publication failures even on an offline page."""

import base64
import hashlib
import json
import re
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from scripts.verify_edition import GUIDES, check_html, check_pair, verify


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
            keys = ["missing", "disallowed", "pages", "mode", "commit", "checked"]
            if side == "staged":
                keys.append("sha256")
            for key in keys:
                previous = row.pop(key)
                with (
                    self.subTest(side=side, key=key),
                    self.assertRaises(ValueError),
                ):
                    check_pair(self.pair, self.commit, "4" * 64)
                row[key] = previous
        previous = self.pair["staged"]["sha256"].pop("index.html")
        with self.assertRaises(ValueError):
            check_pair(self.pair, self.commit, "4" * 64)
        self.pair["staged"]["sha256"]["index.html"] = previous
        for key in ("mode", "tracked", "staged"):
            pair = deepcopy(self.pair)
            del pair[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_pair(pair, self.commit, "4" * 64)
        for side, replacement in (("tracked", []), ("staged", None)):
            pair = deepcopy(self.pair)
            pair[side] = replacement
            with self.subTest(side=side), self.assertRaises(ValueError):
                check_pair(pair, self.commit, "4" * 64)


class VerifyEdition(unittest.TestCase):
    COMMIT = "a" * 40

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.edition = Path(self.tmp.name) / "paper"
        self.edition.mkdir()
        self.front_images = (
            ("figures/cover.svg", b"<svg>cover</svg>"),
            ("figures/routes.svg", b"<svg>routes</svg>"),
            ("figures/deliveries.svg", b"<svg>deliveries</svg>"),
            ("figures/publishers.svg", b"<svg>publishers</svg>"),
            ("figures/contrast.svg", b"<svg>contrast</svg>"),
        )
        self.body_name = "figures/body.svg"
        self.body_bytes = b"<svg>body</svg>"
        self.section_name = "02_methods.md"
        self.section_text = b"![Body figure](figures/body.svg)\n"
        self.blobs = {
            **{
                f"docs/manuscript/{name}": data
                for name, data in self.front_images
            },
            f"docs/manuscript/{self.body_name}": self.body_bytes,
            f"docs/manuscript/{self.section_name}": self.section_text,
        }
        self.html_bytes = self.make_html(
            [name for name, _ in self.front_images] + [self.body_name]
        )
        self.pdf_bytes = b"%PDF-1.4\n"
        self.publish()

    def make_html(self, names):
        images = "".join(
            f'<img src="data:image/svg+xml;base64,'
            f'{base64.b64encode(self.blobs["docs/manuscript/" + name]).decode()}" '
            f'alt="{name}">'
            for name in names
        )
        return (
            '<!doctype html><html><body><p id="method">Text</p>'
            '<a href="#method">Methods</a>'
            + images
            + "</body></html>"
        ).encode()

    def build(self, html=None):
        html = self.html_bytes if html is None else html
        outputs = {
            "index.html": hashlib.sha256(html).hexdigest(),
            "paper.pdf": hashlib.sha256(self.pdf_bytes).hexdigest(),
        }
        manifest = {
            "format": "illustrated-research-paper-v1",
            "outputs": outputs,
            "inputs": {
                name: hashlib.sha256(data).hexdigest()
                for name, data in self.blobs.items()
            },
            "front_matter": [
                {"image": name} for name, _ in self.front_images
            ],
            "sections": [self.section_name],
            "figures": [self.body_name],
        }
        pair = {
            "mode": "paired",
            "tracked": {
                "mode": "tracked",
                "commit": self.COMMIT,
                "pages": sorted(GUIDES),
                "checked": 3,
                "missing": [],
                "disallowed": [],
            },
            "staged": {
                "mode": "staged",
                "commit": self.COMMIT,
                "pages": ["index.html"],
                "checked": 0,
                "missing": [],
                "disallowed": [],
                "sha256": {"index.html": outputs["index.html"]},
            },
        }
        return html, manifest, pair

    def publish(self, html=None):
        html, manifest, pair = self.build(html)
        self.html_bytes = html
        self.manifest = manifest
        self.pair = pair
        (self.edition / "index.html").write_bytes(html)
        (self.edition / "paper.pdf").write_bytes(self.pdf_bytes)
        (self.edition / "manifest.json").write_text(json.dumps(manifest))

    def reader(self, blobs=None):
        blobs = self.blobs if blobs is None else blobs

        def read(*args):
            if args == ("rev-parse", "HEAD"):
                return (self.COMMIT + "\n").encode()
            prefix = self.COMMIT + ":"
            if (
                len(args) == 3
                and args[:2] == ("cat-file", "blob")
                and args[2].startswith(prefix)
                and args[2][len(prefix) :] in blobs
            ):
                return blobs[args[2][len(prefix) :]]
            raise LookupError(args)

        return read

    def test_verify_accepts_matching_edition_and_reports_summary(self):
        result = verify(self.edition, self.pair, git_reader=self.reader())
        self.assertEqual(result["commit"], self.COMMIT)
        self.assertEqual(result["inputs"], len(self.blobs))
        self.assertEqual(result["images"], len(self.front_images) + 1)
        self.assertEqual(result["fragments"], 1)
        self.assertEqual(result["outputs"], self.manifest["outputs"])
        self.assertEqual(result["guide_references"], 3)
        self.assertEqual(result["rendered_local_paths"], 0)

    def test_verify_rejects_stale_outputs(self):
        for name, data in (
            ("index.html", b"changed"),
            ("paper.pdf", b"%PDF-changed"),
        ):
            original = (self.edition / name).read_bytes()
            (self.edition / name).write_bytes(data)
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValueError, f"stale output {name}"),
            ):
                verify(self.edition, self.pair, git_reader=self.reader())
            (self.edition / name).write_bytes(original)

    def test_verify_rejects_wrong_embedded_image_bytes(self):
        cover = base64.b64encode(
            self.blobs["docs/manuscript/figures/cover.svg"]
        )
        altered = self.html_bytes.replace(
            cover, base64.b64encode(b"<svg>tampered</svg>"), 1
        )
        self.assertNotEqual(altered, self.html_bytes)
        self.publish(altered)
        with self.assertRaisesRegex(ValueError, "embedded bytes or figure order"):
            verify(self.edition, self.pair, git_reader=self.reader())

    def test_verify_rejects_reordered_embedded_images(self):
        matches = list(re.finditer(rb"<img [^>]+>", self.html_bytes))
        self.assertEqual(len(matches), len(self.front_images) + 1)
        first, second = matches[0], matches[1]
        altered = (
            self.html_bytes[: first.start()]
            + second.group()
            + self.html_bytes[first.end() : second.start()]
            + first.group()
            + self.html_bytes[second.end() :]
        )
        self.assertNotEqual(altered, self.html_bytes)
        self.publish(altered)
        with self.assertRaisesRegex(ValueError, "embedded bytes or figure order"):
            verify(self.edition, self.pair, git_reader=self.reader())

    def test_verify_rejects_changed_git_inputs(self):
        changed = dict(self.blobs)
        key = f"docs/manuscript/{self.section_name}"
        changed[key] = self.section_text + b"\n"
        with self.assertRaisesRegex(ValueError, "input differs from Git"):
            verify(self.edition, self.pair, git_reader=self.reader(changed))

    def test_verify_rejects_truncated_manifest_as_value_error(self):
        for key in (
            "format",
            "outputs",
            "inputs",
            "front_matter",
            "sections",
            "figures",
        ):
            broken = deepcopy(self.manifest)
            del broken[key]
            (self.edition / "manifest.json").write_text(json.dumps(broken))
            with (
                self.subTest(key=key),
                self.assertRaises(ValueError),
            ):
                verify(self.edition, self.pair, git_reader=self.reader())
        for name in ("index.html", "paper.pdf"):
            broken = deepcopy(self.manifest)
            del broken["outputs"][name]
            (self.edition / "manifest.json").write_text(json.dumps(broken))
            with (
                self.subTest(output=name),
                self.assertRaisesRegex(ValueError, "missing edition output"),
            ):
                verify(self.edition, self.pair, git_reader=self.reader())
        broken = deepcopy(self.manifest)
        del broken["front_matter"][0]["image"]
        (self.edition / "manifest.json").write_text(json.dumps(broken))
        with self.assertRaises(ValueError):
            verify(self.edition, self.pair, git_reader=self.reader())
        broken = deepcopy(self.manifest)
        del broken["inputs"][f"docs/manuscript/{self.section_name}"]
        (self.edition / "manifest.json").write_text(json.dumps(broken))
        with self.assertRaises(ValueError):
            verify(self.edition, self.pair, git_reader=self.reader())
        for key, value in (
            ("outputs", []),
            ("inputs", []),
            ("front_matter", {}),
            ("sections", self.section_name),
            ("figures", self.body_name),
        ):
            broken = deepcopy(self.manifest)
            broken[key] = value
            (self.edition / "manifest.json").write_text(json.dumps(broken))
            with (
                self.subTest(malformed=key),
                self.assertRaises(ValueError),
            ):
                verify(self.edition, self.pair, git_reader=self.reader())
        (self.edition / "manifest.json").write_text("{")
        with self.assertRaises(ValueError):
            verify(self.edition, self.pair, git_reader=self.reader())
