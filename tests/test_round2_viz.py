"""Regression tests for round-2 ingestion, layout and schema boundaries."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_viz.beliefs import belief_table
from gnn_viz.cli import render
from gnn_viz.records import read_document

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "src/gnn_viz/schemas/belief-series.schema.json"


def schema_string_valid(definition, value):
    if not isinstance(value, str):
        return False
    if len(value) < definition.get("minLength", 0):
        return False
    if "maxLength" in definition and len(value) > definition["maxLength"]:
        return False
    pattern = definition.get("pattern")
    return pattern is None or re.search(pattern, value) is not None


class SurrogateValidation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_read_document_rejects_surrogate_and_accepts_unicode(self):
        bad = self.base / "surrogate.json"
        bad.write_bytes(b'{"schema": "gnn-belief-series/v1", "labels": ["\\ud800"]}')
        with self.assertRaisesRegex(ValueError, "unpaired Unicode surrogate"):
            read_document(bad)

        doc = {
            "schema": "gnn-belief-series/v1",
            "labels": ["café", "状態", "emoji \U0001f600"],
        }
        good = self.base / "unicode.json"
        good.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        raw, loaded = read_document(good)
        self.assertEqual(raw, good.read_bytes())
        self.assertEqual(loaded, doc)

    def test_cli_rejects_surrogate_payload_without_traceback(self):
        source = self.base / "surrogate.json"
        source.write_bytes(b'{"schema": "gnn-belief-series/v1", "labels": ["\\ud800"]}')
        out = self.base / "out"
        call = subprocess.run(
            [sys.executable, "-m", "gnn_viz", "beliefs", source, "--out", out],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(call.returncode, 2)
        self.assertEqual(call.stdout, "")
        self.assertIn("unpaired Unicode surrogate", call.stderr)
        self.assertNotIn("Traceback", call.stderr)
        self.assertFalse(out.exists())

    def test_valid_unicode_renders_utf8_outputs(self):
        doc = json.loads((ROOT / "examples/beacon-beliefs.json").read_bytes())
        labels = ["café", "状態"]
        doc["labels"] = labels
        for sample in doc["samples"]:
            sample["labels"] = labels
        source = self.base / "unicode.json"
        source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        out = self.base / "unicode"
        render("beliefs", source, out)
        for name in ("beliefs.csv", "index.html", "figure.svg"):
            text = (out / name).read_text()
            self.assertIn("café", text)
            self.assertIn("状態", text)


class WideFigureLayout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_wide_topology_and_trace_preserve_pixel_width(self):
        topology = json.loads((ROOT / "examples/thermometers.json").read_bytes())
        topology["participants"].extend(
            [
                {
                    "id": "extremely_long_source_participant",
                    "ports": {"belief": {"direction": "out"}},
                },
                {
                    "id": "extremely_long_target_participant",
                    "ports": {"belief": {"direction": "in"}},
                },
            ]
        )
        topology["routes"].append(
            {
                "from": "extremely_long_source_participant.belief",
                "to": "extremely_long_target_participant.belief",
            }
        )
        source = self.base / "topology.json"
        source.write_text(json.dumps(topology))
        for kind, path in (
            ("topology", source),
            ("trace", ROOT / "examples/beacon-trace.json"),
        ):
            with self.subTest(kind=kind):
                out = self.base / kind
                render(kind, path, out)
                svg = ET.parse(out / "figure.svg").getroot()
                width = svg.get("viewBox").split()[2]
                self.assertGreater(float(width), 576)
                self.assertEqual(svg.get("style"), f"--figure-width:{width}px")
                html = (out / "index.html").read_text()
                self.assertIn(
                    'svg[style*="--figure-width"]{min-width:var(--figure-width)}',
                    html,
                )
                self.assertIn(
                    'svg[data-layout="trajectory"]{min-width:var(--trajectory-width)}',
                    html,
                )
                self.assertIn(f'style="--figure-width:{width}px"', html)


class BeliefSchemaNewline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA.read_bytes())
        cls.v1 = json.loads((ROOT / "examples/beacon-beliefs.json").read_bytes())

    def test_schema_rejects_trailing_newline_source_and_digest(self):
        sample = self.schema["properties"]["samples"]["items"]["properties"]
        source_def = sample["source"]
        digest_def = self.schema["$defs"]["digest"]
        digest = "sha256:" + "a" * 64
        self.assertEqual((digest_def["minLength"], digest_def["maxLength"]), (71, 71))
        self.assertTrue(schema_string_valid(source_def, "beacon.belief"))
        self.assertTrue(schema_string_valid(digest_def, digest))
        self.assertFalse(schema_string_valid(source_def, "beacon.belief\n"))
        self.assertFalse(schema_string_valid(digest_def, digest + "\n"))
        self.assertFalse(schema_string_valid(digest_def, digest + " "))
        self.assertFalse(schema_string_valid(digest_def, digest[:-1]))

    def test_belief_table_agrees_with_schema_on_trailing_newlines(self):
        belief_table(self.v1)
        for field, value, message in (
            ("source", "beacon.belief\n", "invalid port endpoint"),
            (
                "source_sha256",
                "sha256:" + "a" * 64 + "\n",
                "expected sha256",
            ),
        ):
            doc = deepcopy(self.v1)
            doc["samples"][0][field] = value
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(ValueError, message),
            ):
                belief_table(doc)
