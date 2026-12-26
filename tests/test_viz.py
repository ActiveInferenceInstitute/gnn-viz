import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_viz.beliefs import belief_table, trajectory_tables
from gnn_viz.cli import cell, csv_cell, render
from gnn_viz.records import topology_tables, trace_tables

ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.w3.org/2000/svg"}


class HTMLResources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.tables, self.inline_scripts = [], 0, 0
        self.regions, self.table_rows, self.column_scopes = {}, {}, {}
        self._region = self._table = self._cell = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "div" and fields.get("role") == "region":
            self._region = fields.get("aria-label")
            self.regions[self._region] = fields.get("tabindex")
        elif tag == "table":
            self.tables += 1
            self._table = self.table_rows[self._region] = []
            self.column_scopes[self._region] = []
        elif tag == "tr" and self._table is not None:
            self._table.append([])
        elif tag in ("td", "th"):
            self._cell = []
            if tag == "th":
                self.column_scopes[self._region].append(fields.get("scope"))
        elif tag == "script":
            self.inline_scripts += 1
        self.refs.extend(value for key, value in attrs if key in ("src", "href"))

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._table[-1].append("".join(self._cell))
            self._cell = None
        elif tag == "table":
            self._table = None
        elif tag == "div":
            self._region = None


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

    def test_csv_formula_cells_are_neutralized_while_html_and_svg_keep_them(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        template = doc["deliveries"][0]
        ids = ["=1+1", "+sum", "-2", "@cmd"]
        doc["deliveries"] = [
            {
                **template,
                "id": ident,
                "tick": index,
                "source": "beacon.belief",
                "sources": ["beacon.belief"],
            }
            for index, ident in enumerate(ids)
        ]
        source = self.base / "formula.json"
        source.write_text(json.dumps(doc))
        out = self.base / "formula"
        render("trace", source, out)

        with (out / "deliveries.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["Delivery"] for row in rows], ["'" + i for i in ids])
        resources = HTMLResources()
        resources.feed((out / "index.html").read_text())
        table_rows = resources.table_rows["deliveries table"]
        self.assertEqual(table_rows[0][2], "Delivery")
        self.assertEqual([row[2] for row in table_rows[1:]], ids)
        svg = ET.parse(out / "figure.svg")
        recorded = {}
        for mark in svg.findall("s:g[@data-deliveries]", NS):
            title = mark.findtext("s:title", namespaces=NS)
            for ident, _ in json.loads(mark.get("data-deliveries")):
                recorded[ident] = title
        self.assertEqual(set(recorded), set(ids))
        for ident in ids:
            self.assertIn(f'"{ident}"', recorded[ident])

    def test_csv_cell_policy_preserves_numbers_json_and_neutralizes_formulas(self):
        for value in ("=1+1", "+1", "-1", "@cmd", "\t1+1", "\r1+1", "\n1+1"):
            with self.subTest(value=value):
                self.assertEqual(csv_cell(value), "'" + value)
                self.assertEqual(cell(value), value)
        for value in (0, 3, 0.25, ("=1+1", "s.one")):
            with self.subTest(value=value):
                self.assertEqual(csv_cell(value), cell(value))
        self.assertEqual(csv_cell("plain-id"), "plain-id")

    def test_csv_policy_leaves_retained_fixture_cells_unchanged(self):
        tables = []
        tables.extend(
            topology_tables(
                json.loads((ROOT / "examples/thermometers.json").read_bytes())
            )
        )
        tables.extend(
            trace_tables(
                json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
            )
        )
        for name, builder in (
            ("beacon-beliefs", lambda doc: (belief_table(doc),)),
            ("beacon-selected-beliefs", trajectory_tables),
            ("native-pymdp", lambda doc: (belief_table(doc),)),
            ("native-controlled-action-0", trajectory_tables),
            ("native-controlled-action-1", trajectory_tables),
        ):
            doc = json.loads((ROOT / "examples" / f"{name}.json").read_bytes())
            tables.extend(builder(doc))
        for table in tables:
            for row in table.rows:
                for value in row:
                    self.assertEqual(csv_cell(value), cell(value))

    def test_topology_rejects_duplicate_participants_reversed_ports_and_bad_delays(
        self,
    ):
        base = json.loads((ROOT / "examples/thermometers.json").read_bytes())
        cases = []
        duplicate = deepcopy(base)
        duplicate["participants"].append(deepcopy(duplicate["participants"][0]))
        cases.append((duplicate, "duplicate participant"))
        reversed_route = deepcopy(base)
        reversed_route["routes"][0] = {
            "from": "station.belief",
            "to": "outdoor.belief",
        }
        cases.append((reversed_route, "reversed port"))
        undeclared = deepcopy(base)
        undeclared["routes"][0]["to"] = "missing.port"
        cases.append((undeclared, "undeclared"))
        malformed_route = deepcopy(base)
        malformed_route["routes"][0]["from"] = "outdoor"
        cases.append((malformed_route, "invalid port endpoint"))
        malformed_participant = deepcopy(base)
        malformed_participant["participants"][0]["id"] = "bad id"
        cases.append((malformed_participant, "participant"))
        malformed_direction = deepcopy(base)
        malformed_direction["participants"][0]["ports"]["belief"]["direction"] = (
            "sideways"
        )
        cases.append((malformed_direction, "port direction"))
        for delay in (-1, True, "0", 1.5):
            bad_delay = deepcopy(base)
            bad_delay["routes"][0]["delay"] = delay
            cases.append((bad_delay, "delay"))
        for index, (doc, reason) in enumerate(cases):
            with (
                self.subTest(index=index, reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                topology_tables(doc)

    def test_trace_rejects_duplicate_ids_and_malformed_guards(self):
        base = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        cases = []
        duplicate_delivery = deepcopy(base)
        duplicate_delivery["deliveries"].append(
            deepcopy(duplicate_delivery["deliveries"][0])
        )
        cases.append((duplicate_delivery, "duplicate delivery"))
        duplicate_call = deepcopy(base)
        duplicate_call["calls"].append({**duplicate_call["calls"][0], "tick": 5})
        cases.append((duplicate_call, "duplicate call ID"))
        duplicate_event = deepcopy(base)
        duplicate_event["events"].append(
            {**duplicate_event["events"][0], "kind": "other"}
        )
        cases.append((duplicate_event, "duplicate event sequence"))
        malformed_source = deepcopy(base)
        malformed_source["deliveries"][0]["source"] = "experiment"
        cases.append((malformed_source, "invalid port endpoint"))
        omitted_source = deepcopy(base)
        omitted_source["deliveries"][0]["sources"] = ["experiment.lamp"]
        cases.append((omitted_source, "omit the primary source"))
        for field_name, value, reason in (
            ("tick", -1, "tick"),
            ("tick", True, "tick"),
            ("seq", -1, "event sequence"),
            ("seq", True, "event sequence"),
        ):
            doc = deepcopy(base)
            if field_name == "tick":
                doc["deliveries"][0]["tick"] = value
            else:
                doc["events"][0]["seq"] = value
            cases.append((doc, reason))
        for index, (doc, reason) in enumerate(cases):
            with (
                self.subTest(index=index, reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                trace_tables(doc)

    def test_reports_have_no_remote_assets_scripts_or_stylesheets(self):
        cases = (
            ("topology", "thermometers.json"),
            ("trace", "beacon-trace.json"),
            ("beliefs", "beacon-beliefs.json"),
            ("beliefs", "beacon-selected-beliefs.json"),
            ("beliefs", "native-pymdp.json"),
            ("beliefs", "native-controlled-action-1.json"),
        )
        for kind, source_name in cases:
            with self.subTest(kind=kind, source=source_name):
                out = self.base / f"offline-{kind}-{source_name.removesuffix('.json')}"
                render(kind, ROOT / "examples" / source_name, out)
                html = (out / "index.html").read_text()
                svg = (out / "figure.svg").read_text()
                resources = HTMLResources()
                resources.feed(html)
                self.assertEqual(resources.inline_scripts, 0)
                for ref in resources.refs:
                    self.assertFalse(ref.startswith(("http:", "https:", "//")))
                for text in (html, svg):
                    self.assertNotIn("@import", text.lower())
                    self.assertNotIn("<link", text.lower())
                    self.assertNotIn("<script", text.lower())
                    self.assertNotIn("javascript:", text.lower())
                    self.assertNotRegex(text, r"(?i)\son[a-z]+\s*=")
                    without_namespace = text.replace(
                        'xmlns="http://www.w3.org/2000/svg"', ""
                    )
                    self.assertNotRegex(without_namespace, r"(?i)https?://")
                    self.assertNotIn("url(", text.lower())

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

    def assert_trace_correspondence(self, doc, out, svg):
        expected = Counter((r["tick"], r["target"]) for r in doc["deliveries"])
        ticks_at_x = {
            text.get("x"): text.text
            for text in svg.findall("s:text[@text-anchor='middle']", NS)
        }
        ports_at_y = {text.get("y"): text.text for text in svg.findall("s:text", NS)}
        marks = {}
        svg_marks = svg.findall("s:g[@data-tick]", NS)
        for mark in svg_marks:
            tick, target = mark.get("data-tick"), mark.get("data-target")
            count = mark.find("s:text", NS)
            self.assertEqual(
                (ticks_at_x.get(count.get("x")), ports_at_y.get(count.get("y"))),
                (tick, target),
                "SVG trace tick/port labels at mark position",
            )
            marks[int(tick), target] = int(count.text)
        self.assertEqual(expected, marks)
        rows = self.report_table(out, "deliveries")
        self.assertEqual(Counter((int(r["Tick"]), r["Target"]) for r in rows), expected)
        expected_cells = defaultdict(list)
        by_id = {r["id"]: r for r in doc["deliveries"]}
        for row in rows:
            original = by_id[row["Delivery"]]
            cell = original["tick"], original["target"]
            self.assertEqual(
                (int(row["Tick"]), row["Target"]),
                cell,
                f"delivery port/tick correspondence for {row['Delivery']}",
            )
            sources = original.get("sources", [original["source"]])
            self.assertEqual(json.loads(row["Sources"]), sources)
            self.assertEqual(json.loads(row["Parents"]), original["parents"])
            self.assertEqual(json.loads(row["Evidence IDs"]), original["evidence_ids"])
            expected_cells[cell].append([original["id"], sources])
        for mark in svg_marks:
            tick, target = int(mark.get("data-tick")), mark.get("data-target")
            deliveries = expected_cells[tick, target]
            self.assertEqual(json.loads(mark.get("data-deliveries")), deliveries)
            detail = "; ".join(
                f"{json.dumps(ident, ensure_ascii=False)} from {', '.join(sources)}"
                for ident, sources in deliveries
            )
            self.assertEqual(
                mark.findtext("s:title", namespaces=NS),
                f"{target} at tick {tick}: {len(deliveries)} deliveries. {detail}",
                f"SVG trace title delivery/source correspondence at {target}, tick {tick}",
            )

    def test_beacon_marks_and_corresponding_tables_match_export(self):
        doc, out, svg = self.report("trace")
        self.assert_trace_correspondence(doc, out, svg)
        self.assertEqual(
            Counter(r["tick"] for r in doc["deliveries"]), {0: 1, 1: 2, 2: 1}
        )
        self.assertEqual(len(doc["calls"]), 3)
        self.assertEqual(len(doc["events"]), 13)

    def test_trace_correspondence_rejects_deliveries_swapped_between_cells(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        deliveries = [row.copy() for row in doc["deliveries"]]
        beacon, relay = (
            row for row in deliveries if row["target"].endswith(".observation")
        )
        # Both exports agree with one another, and every cell count is unchanged.
        for key in ("tick", "target"):
            beacon[key], relay[key] = relay[key], beacon[key]
        source = self.base / "swapped.json"
        source.write_text(json.dumps({**doc, "deliveries": deliveries}))
        out = self.base / "swapped"
        render("trace", source, out)
        svg = ET.parse(out / "figure.svg")
        with self.assertRaisesRegex(AssertionError, "delivery port/tick correspondence"):
            self.assert_trace_correspondence(doc, out, svg)

    def test_trace_correspondence_rejects_title_only_source_port_change(self):
        doc, out, _ = self.report("trace")
        figure, page = out / "figure.svg", out / "index.html"
        header, delimiter, inline = figure.read_text().partition("?>")
        original = " from beacon.belief</title>"
        self.assertIn(original, inline)
        changed = inline.replace(original, " from relay.belief</title>", 1)
        figure.write_text(header + delimiter + changed)
        page.write_text(page.read_text().replace(inline, changed, 1))
        with self.assertRaisesRegex(AssertionError, "SVG trace title delivery/source"):
            self.assert_trace_correspondence(doc, out, ET.parse(figure))

    def report_table(self, output, name):
        with (output / f"{name}.csv").open(newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
        page = HTMLResources()
        html = (output / "index.html").read_text()
        page.feed(html)
        region = f"{name} table"
        self.assertEqual(page.regions[region], "0")
        self.assertEqual(page.regions["Figure"], "0")
        self.assertEqual(page.column_scopes[region], ["col"] * len(reader.fieldnames))
        self.assertEqual(
            page.table_rows[region],
            [reader.fieldnames, *(list(row.values()) for row in rows)],
        )
        self.assertIn((output / "figure.svg").read_text().split("?>", 1)[1], html)
        return rows

    def assert_belief_correspondence(self, output, samples):
        expected = [
            (
                str(sample["tick"]),
                state,
                str(value),
                sample["source"],
                sample["source_sha256"],
            )
            for sample in samples
            for state, value in zip(
                sample["labels"], sample["probabilities"], strict=True
            )
        ]
        rows = self.report_table(output, "beliefs")
        self.assertEqual(
            [tuple(row.values()) for row in rows],
            expected,
            "belief port/tick correspondence",
        )
        svg = ET.parse(output / "figure.svg")
        plotted = []
        for panel in svg.findall("s:g[@data-source]", NS):
            ticks_at_x = {
                float(text.get("x")): text.text
                for text in panel.findall("s:text[@text-anchor='middle']", NS)
            }
            for mark in panel.findall("s:g[@data-state]", NS):
                circle = mark.find("s:circle", NS)
                if circle is not None:
                    x = float(circle.get("cx"))
                else:
                    # The diamond path begins at the apex, centered on its tick.
                    path = mark.find("s:path", NS)
                    x = float(path.get("d").removeprefix("M").split(maxsplit=1)[0])
                tick = mark.get("data-tick")
                self.assertEqual(
                    ticks_at_x.get(x), tick, "SVG belief tick label at mark position"
                )
                plotted.append(
                    (
                        (
                            tick,
                            mark.get("data-state"),
                            mark.get("data-probability"),
                            panel.get("data-source"),
                            panel.get("data-source-sha256"),
                        ),
                        mark.findtext("s:title", namespaces=NS),
                    )
                )
        self.assertCountEqual(
            [row for row, _ in plotted], expected, "SVG belief port/tick correspondence"
        )
        self.assertCountEqual(
            plotted,
            [
                (
                    (tick, state, probability, source, digest),
                    f"{source}, {state}, tick {tick}: {probability}",
                )
                for tick, state, probability, source, digest in expected
            ],
            "SVG belief title correspondence",
        )
        return svg

    def test_matched_beacon_reports_distinguish_publications_from_arrivals(self):
        trace, trace_out, trace_svg = self.report("trace")
        doc = json.loads((ROOT / "examples/beacon-beliefs.json").read_bytes())
        lineage = doc["provenance"]
        self.assertEqual(lineage["run_id"], trace["run_id"])
        for key in ("journal_sha256", "workflow_sha256"):
            self.assertEqual(lineage[key], f"sha256:{trace[key]}")

        original = doc["samples"]
        calls = self.report_table(trace_out, "calls")
        self.assertEqual(
            {(sample["tick"], sample["source"].split(".")[0]) for sample in original},
            {
                (int(call["Tick"]), call["Participant"])
                for call in calls
                if call["State"] == "done"
            },
        )
        # Only the first two outputs traveled across the beacon's one-tick routes.
        # The final beacon belief is disclosed at tick 2 despite not being delivered.
        arrivals = {
            (int(mark.get("data-tick")), source)
            for mark in trace_svg.findall(".//s:g[@data-tick]", NS)
            if mark.get("data-target") in ("relay.prior", "beacon.prior")
            for _, sources in json.loads(mark.get("data-deliveries"))
            for source in sources
        }
        self.assertEqual(
            arrivals,
            {(sample["tick"] + 1, sample["source"]) for sample in original[:-1]},
        )
        last = original[-1]
        self.assertFalse(
            any(port == last["source"] and tick >= last["tick"] for tick, port in arrivals)
        )

        source = self.base / "beliefs.json"
        samples = original[1:]
        source.write_text(json.dumps({**doc, "samples": samples}))
        output = self.base / "beliefs"
        render("beliefs", source, output)
        svg = self.assert_belief_correspondence(output, samples)
        self.assertFalse(svg.findall(".//s:g[@data-tick='0']", NS))
        for sample in samples:
            panel = svg.find(f".//s:g[@data-source='{sample['source']}']", NS)
            self.assertEqual(panel.find("s:text", NS).text, sample["source"])
            marker = panel.find("s:g[@data-state='ringing']", NS)
            self.assertEqual(marker.find("s:text", NS).text, "0.889")

        # Change only the graphics, not the tables or the marks' data attributes.
        figure, page = output / "figure.svg", output / "index.html"
        header, delimiter, inline = figure.read_text().partition("?>")
        html = page.read_text()
        for pattern, replacement in (
            (r'(text-anchor="middle"[^>]*>)1</text>', r"\g<1>10</text>"),
            (r'(<circle cx=")[^"]+', r"\g<1>0"),
        ):
            with self.subTest(svg_change=pattern):
                changed = re.sub(pattern, replacement, inline, count=1)
                figure.write_text(header + delimiter + changed)
                page.write_text(html.replace(inline, changed, 1))
                with self.assertRaisesRegex(AssertionError, "SVG belief tick label"):
                    self.assert_belief_correspondence(output, samples)

        # Valid documents on their own: these errors must fail comparison rather
        # than being caught merely by syntax, sorting, or participant validation.
        for key, value in (("source", "relay.other"), ("tick", 0)):
            with self.subTest(key=key):
                changed = [{**samples[0], key: value}, samples[1]]
                source.write_text(json.dumps({**doc, "samples": changed}))
                output = self.base / key
                render("beliefs", source, output)
                with self.assertRaisesRegex(
                    AssertionError, "belief port/tick correspondence"
                ):
                    self.assert_belief_correspondence(output, samples)

    def test_matched_v2_reports_keep_coincident_publishers_and_omit_missing_sample(self):
        # A synthetic pair, not an edit to the retained beacon run.
        beacon, relay = "beacon.belief", "relay.belief"
        published = [(0, beacon), (0, relay), (2, beacon), (2, relay)]
        undisclosed = published[-1]
        probabilities = [0.123456, 0.876544]
        lineage = {
            "run_id": "synthetic-coincident",
            "journal_sha256": "sha256:" + "a" * 64,
            "workflow_sha256": "sha256:" + "b" * 64,
        }
        trace = {
            "schema": "gnn-run-trace/v1",
            "run_id": lineage["run_id"],
            "journal_sha256": lineage["journal_sha256"].removeprefix("sha256:"),
            "workflow_sha256": lineage["workflow_sha256"].removeprefix("sha256:"),
            "state": "done",
            "deliveries": [
                {
                    "id": f"delivery-{tick}-{port}",
                    "tick": tick,
                    "source": port,
                    "sources": [port],
                    "target": f"sink.{port.split('.')[0]}",
                    "parents": [],
                    "evidence_ids": [],
                }
                for tick, port in published
            ],
            "calls": [],
            "events": [],
        }
        samples = [
            {
                "tick": tick,
                "source": port,
                "source_sha256": "sha256:" + ("c" if port == beacon else "d") * 64,
                "labels": ["quiet", "ringing"],
                "probabilities": probabilities,
            }
            for tick, port in published[:-1]
        ]
        beliefs = {
            "schema": "gnn-belief-series/v2",
            "ports": [beacon, relay],
            "provenance": lineage,
            "samples": samples,
        }
        for kind, doc in (("trace", trace), ("beliefs", beliefs)):
            source = self.base / f"{kind}.json"
            source.write_text(json.dumps(doc))
            render(kind, source, self.base / kind)

        trace_out = self.base / "trace"
        trace_svg = ET.parse(trace_out / "figure.svg")
        self.assert_trace_correspondence(trace, trace_out, trace_svg)
        arrivals = {
            (int(mark.get("data-tick")), port)
            for mark in trace_svg.findall("s:g[@data-deliveries]", NS)
            for _, sources in json.loads(mark.get("data-deliveries"))
            for port in sources
        }
        self.assertEqual(
            arrivals - {(sample["tick"], sample["source"]) for sample in samples},
            {undisclosed},
        )
        for name in ("figure.svg", "deliveries.csv", "index.html"):
            text = (trace_out / name).read_text()
            self.assertNotIn("data-probability", text)
            for value in probabilities:
                self.assertNotIn(str(value), text)

        output = self.base / "beliefs"
        svg = self.assert_belief_correspondence(output, samples)
        for port, shape in ((beacon, "circle"), (relay, "path")):
            panel = svg.find(f"s:g[@data-source='{port}']", NS)
            self.assertEqual(panel.find("s:text", NS).text, port)
            mark = panel.find("s:g[@data-state='ringing'][@data-tick='0']", NS)
            self.assertIsNotNone(mark.find(f"s:{shape}", NS))
            self.assertEqual(mark.find("s:text", NS).text, "0.877")
        self.assertFalse(svg.findall(".//s:polyline", NS))

        figure, page = output / "figure.svg", output / "index.html"
        header, delimiter, inline = figure.read_text().partition("?>")
        html = page.read_text()
        original = f"<title>{relay}, ringing, tick 0: {probabilities[1]}</title>"
        self.assertIn(original, inline)
        for replacement in (
            original.replace(relay, beacon),
            original.replace("tick 0", "tick 2"),
        ):
            with self.subTest(title=replacement):
                changed = inline.replace(original, replacement, 1)
                figure.write_text(header + delimiter + changed)
                page.write_text(html.replace(inline, changed, 1))
                with self.assertRaisesRegex(AssertionError, "SVG belief title"):
                    self.assert_belief_correspondence(output, samples)

    def test_native_belief_source_escapes_do_not_alias_model_ids(self):
        doc = json.loads((ROOT / "examples/native-pymdp.json").read_bytes())
        source = self.base / "native.json"
        for index, (identifier, displayed) in enumerate(
            (
                ("two_state\vbistable", r"two_state\u000bbistable"),
                (r"two_state\u000bbistable", r"two_state\\u000bbistable"),
            )
        ):
            with self.subTest(identifier=identifier):
                doc["model_id"] = identifier
                source.write_text(json.dumps(doc))
                out = self.base / f"native-{index}"
                render("beliefs", source, out)

                panel = ET.parse(out / "figure.svg").find("s:g[@data-source]", NS)
                self.assertEqual(panel.get("data-source"), displayed)
                self.assertEqual(panel.findtext("s:title", namespaces=NS), displayed)
                self.assertEqual(panel.findtext("s:text", namespaces=NS), displayed)
                self.assertEqual(
                    [
                        mark.findtext("s:title", namespaces=NS)
                        for mark in panel.findall("s:g[@data-state]", NS)
                    ],
                    [
                        f"{displayed}, state[{i}], sample 0: {probability}"
                        for i, probability in enumerate(doc["posterior"])
                    ],
                )
                self.assertEqual(
                    [row["Source"] for row in self.report_table(out, "beliefs")],
                    [identifier] * len(doc["posterior"]),
                )

    def test_trace_title_distinguishes_ids_containing_entry_separators(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        delivery = doc["deliveries"][0]
        for index, (entries, detail) in enumerate(
            (
                (
                    (("a", "s.one"), ("b from s.two; c", "s.three")),
                    '"a" from s.one; "b from s.two; c" from s.three',
                ),
                (
                    (("a from s.one; b", "s.two"), ("c", "s.three")),
                    '"a from s.one; b" from s.two; "c" from s.three',
                ),
            )
        ):
            with self.subTest(entries=entries):
                doc["deliveries"] = [
                    {**delivery, "id": ident, "source": port, "sources": [port]}
                    for ident, port in entries
                ]
                source = self.base / "separators.json"
                source.write_text(json.dumps(doc))
                out = self.base / f"separators-{index}"
                render("trace", source, out)
                svg = ET.parse(out / "figure.svg")
                self.assert_trace_correspondence(doc, out, svg)
                mark = svg.find("s:g[@data-deliveries]", NS)
                self.assertEqual(
                    mark.findtext("s:title", namespaces=NS),
                    f"{delivery['target']} at tick {delivery['tick']}: 2 deliveries. "
                    f"{detail}",
                )

    def test_trace_title_escapes_do_not_alias_delivery_ids(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        delivery = doc["deliveries"][0]
        ids = [
            r"\u200b\u202e\udb40\udc61",
            'delivery "<&>" é \v\ufffe',
            r'delivery "<&>" é \u000b\ufffe',
            "\u200b\u202e\U000e0061",
        ]
        doc["deliveries"] = [{**delivery, "id": ident} for ident in ids]
        source = self.base / "escaped.json"
        source.write_text(json.dumps(doc))
        out = self.base / "escaped"
        render("trace", source, out)
        mark = ET.parse(out / "figure.svg").find("s:g[@data-deliveries]", NS)
        sources = ", ".join(delivery["sources"])
        self.assertEqual(
            mark.findtext("s:title", namespaces=NS),
            f"{delivery['target']} at tick {delivery['tick']}: 4 deliveries. "
            rf'"\\u200b\\u202e\\udb40\\udc61" from {sources}; '
            rf'"delivery \"<&>\" é \u000b\ufffe" from {sources}; '
            rf'"delivery \"<&>\" é \\u000b\\ufffe" from {sources}; '
            rf'"\u200b\u202e\udb40\udc61" from {sources}',
        )
        self.assertEqual(
            json.loads(mark.get("data-deliveries")),
            [[ident, delivery["sources"]] for ident in ids],
        )
        self.assertEqual(
            [row["Delivery"] for row in self.report_table(out, "deliveries")], ids
        )

    def test_sparse_ticks_multiple_sources_and_escaped_text(self):
        doc = json.loads((ROOT / "examples/beacon-trace.json").read_bytes())
        doc["run_id"] = '<script>"sensitive"</script>'
        doc["deliveries"] = doc["deliveries"][:1]
        row = doc["deliveries"][0]
        row["sources"].append("extra.output")
        doc["deliveries"].append({**row, "id": "other", "tick": 1000000})
        doc["deliveries"].append({**row, "id": "third"})
        doc["payload"] = "unpublished-RAW-value"
        row["probabilities"] = [0.1234567891234]
        doc["calls"][0]["posterior"] = row["probabilities"]
        doc["events"][0]["data"]["probabilities"] = row["probabilities"]
        source = self.base / "source.json"
        source.write_text(json.dumps(doc))
        out = self.base / "tr"
        manifest = render("trace", source, out)
        for filename in manifest["files"]:
            text = (out / filename).read_text()
            self.assertNotIn("0.1234567891234", text)
            self.assertNotIn("data-probability", text)
        page = (out / "index.html").read_text()
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn(doc["payload"], page)
        self.assertNotIn("<script>", page)
        svg = ET.parse(out / "figure.svg")
        self.assert_trace_correspondence(doc, out, svg)
        marks = svg.findall(".//s:g[@data-tick]", NS)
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

    def test_deeply_nested_json_exits_as_validation_error(self):
        source = self.base / "deep.json"
        source.write_text('{"schema":' + "[" * 5000 + "]" * 5000 + "}")
        out = self.base / "deep"
        call = subprocess.run(
            [sys.executable, "-m", "gnn_viz", "trace", source, "--out", out],
            check=False,
            capture_output=True,
        )
        self.assertEqual(call.returncode, 2)
        self.assertFalse(out.exists())
        self.assertFalse(call.stdout)
        self.assertTrue(call.stderr)

    def test_manuscript_figures_and_manifests_match_pinned_fixture(self):
        subprocess.run(
            [sys.executable, ROOT / "scripts/refresh_figures.py"], check=True
        )


class InterpreterGuard(unittest.TestCase):
    def test_run_sh_rejects_unsupported_python_when_optimized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "run.sh"
            script.write_bytes((ROOT / "run.sh").read_bytes())
            (root / "tests").mkdir()
            (root / "sitecustomize.py").write_text(
                "import sys\nsys.version_info = (3, 13, 0)\n"
            )
            env = {
                **os.environ,
                "PYTHON": sys.executable,
                "PYTHONOPTIMIZE": "1",
                "PYTHONPATH": str(root),
            }
            call = subprocess.run(
                ["sh", script],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertNotEqual(call.returncode, 0)
            self.assertIn("select Python 3.14 or 3.15 through PYTHON", call.stderr)
