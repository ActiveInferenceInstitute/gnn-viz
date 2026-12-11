import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_viz.cli import render
from gnn_viz.records import topology_tables, trace_tables

ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.w3.org/2000/svg"}


class HTMLResources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.tables, self.inline_scripts = [], 0, 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables += 1
        if tag == "script":
            self.inline_scripts += 1
        self.refs.extend(value for key, value in attrs if key in ("src", "href"))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def report(self, kind):
        source = (
            ROOT
            / "examples"
            / ("beacon-trace.json" if kind == "trace" else "thermometers.json")
        )
        output = self.base / kind
        result = subprocess.run(
            [sys.executable, "-m", "gnn_viz", kind, source, "--out", output],
            check=True,
            capture_output=True,
        )
        manifest = json.loads(result.stdout)
        self.assertEqual(manifest, json.loads((output / "manifest.json").read_bytes()))
        self.assertEqual(
            hashlib.sha256(source.read_bytes()).hexdigest(), manifest["input_sha256"]
        )
        for filename, digest in manifest["files"].items():
            self.assertEqual(
                hashlib.sha256((output / filename).read_bytes()).hexdigest(), digest
            )
        resources = HTMLResources()
        resources.feed((output / "index.html").read_text())
        self.assertEqual(resources.tables, len(manifest["rows"]))
        self.assertEqual(resources.inline_scripts, 0)
        self.assertTrue(all((output / item).is_file() for item in resources.refs))
        return json.loads(source.read_bytes()), output, ET.parse(output / "figure.svg")

    def test_topology_lanes_csv_and_manifest_match_ordered_routes(self):
        doc, out, svg = self.report("topology")
        with (out / "routes.csv").open(newline="") as source:
            csv_routes = list(csv.DictReader(source))
        lanes = svg.findall(".//s:g[@data-route]", NS)
        for i, (route, csv_row, lane) in enumerate(
            zip(doc["routes"], csv_routes, lanes, strict=True)
        ):
            self.assertEqual(int(csv_row["Route"]), i)
            self.assertEqual(int(lane.attrib["data-route"]), i)
            self.assertEqual(
                [t.text for t in lane.findall("s:text", NS)][:2],
                [csv_row["Source"], csv_row["Target"]],
            )
            self.assertEqual(
                [csv_row["Source"], csv_row["Target"]], [route["from"], route["to"]]
            )
        doc["participants"].append({"id": "offline", "ports": {}})
        self.assertIn(("offline", 0), topology_tables(doc)[1].rows)
        doc["routes"][0]["to"] = "missing.port"
        with self.assertRaisesRegex(ValueError, "undeclared"):
            topology_tables(doc)

    def test_beacon_marks_and_corresponding_tables_match_export(self):
        doc, out, svg = self.report("trace")
        expected = Counter((r["tick"], r["target"]) for r in doc["deliveries"])
        self.assertEqual(
            Counter(r["tick"] for r in doc["deliveries"]), {0: 1, 1: 2, 2: 1}
        )
        marks = {
            (int(e.attrib["data-tick"]), e.attrib["data-target"]): int(
                e.find("s:text", NS).text
            )
            for e in svg.findall(".//s:g[@data-tick]", NS)
        }
        self.assertEqual(expected, marks)
        with (out / "deliveries.csv").open(newline="") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(Counter((int(r["Tick"]), r["Target"]) for r in rows), expected)
        by_id = {r["id"]: r for r in doc["deliveries"]}
        for r in rows:
            original = by_id[r["Delivery"]]
            for header, key in [
                ("Sources", "sources"),
                ("Parents", "parents"),
                ("Evidence IDs", "evidence_ids"),
            ]:
                self.assertEqual(json.loads(r[header]), original[key])
        self.assertEqual(len(doc["calls"]), 3)
        self.assertEqual(len(doc["events"]), 13)

    def test_sparse_ticks_multiple_sources_and_escaped_text(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        doc["run_id"] = '<script>"sensitive"</script>'
        doc["deliveries"] = doc["deliveries"][:1]
        row = doc["deliveries"][0]
        row["sources"].append("extra.output")
        doc["deliveries"].append({**row, "id": "other", "tick": 1000000})
        doc["deliveries"].append({**row, "id": "third"})
        doc["payload"] = "unpublished-RAW-value"
        source = self.base / "source.json"
        source.write_text(json.dumps(doc))
        out = self.base / "tr"
        render("trace", source, out)
        page = (out / "index.html").read_text()
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn(doc["payload"], page)
        self.assertNotIn("<script>", page)
        marks = ET.parse(out / "figure.svg").findall(".//s:g[@data-tick]", NS)
        self.assertEqual(
            {m.attrib["data-tick"]: m.find("s:text", NS).text for m in marks},
            {"0": "2", "1000000": "1"},
        )
        self.assertLess((out / "figure.svg").stat().st_size, 10000)
        self.assertIn("extra.output", (out / "deliveries.csv").read_text())
        doc["deliveries"].append(row)
        with self.assertRaisesRegex(ValueError, "duplicate delivery"):
            trace_tables(doc)

    def test_empty_trace_creates_usable_manifest_and_no_overwrites(self):
        doc = {
            "schema": "gnn-run-trace/v1",
            "run_id": "early",
            "state": "running",
            "events": [],
            "deliveries": [],
            "calls": [],
        }
        source = self.base / "input.json"
        source.write_text(json.dumps(doc))
        manifest = render("trace", source, self.base / "empty")
        self.assertEqual(manifest["rows"], {"deliveries": 0, "calls": 0, "events": 0})
        self.assertIn(
            "No deliveries recorded", (self.base / "empty" / "figure.svg").read_text()
        )
        with self.assertRaisesRegex(ValueError, "already exists"):
            render("trace", source, self.base / "empty")
        self.assertEqual(render("trace", source, self.base / "again"), manifest)

    def test_invalid_input_leaves_no_partial_report(self):
        source = self.base / "broken.json"
        for raw in [
            '{"schema":1,"schema":2}',
            '{"schema":NaN}',
            '{"schema":1e999}',
            "[]",
            '{"schema":"wrong"}',
        ]:
            source.write_text(raw)
            call = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gnn_viz",
                    "trace",
                    source,
                    "--out",
                    self.base / "missing",
                ],
                check=False,
                capture_output=True,
            )
            self.assertEqual(call.returncode, 2)
            self.assertFalse((self.base / "missing").exists())
            self.assertFalse(call.stdout)
            self.assertTrue(call.stderr)

    def test_manuscript_figures_and_manifests_match_pinned_fixture(self):
        subprocess.run(
            [sys.executable, ROOT / "scripts/refresh_figures.py"], check=True
        )
