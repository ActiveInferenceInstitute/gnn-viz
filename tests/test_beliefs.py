import csv
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_viz.beliefs import belief_table, trajectory_tables
from gnn_viz.cli import render

ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.w3.org/2000/svg"}


class Beliefs(unittest.TestCase):
    def test_beacon_and_native_cli_table_figure_report_exact_sources(self):
        for name, count in (("beacon-beliefs", 6), ("native-pymdp", 2)):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                source = ROOT / "examples" / (name + ".json")
                doc = json.loads(source.read_text())
                dest = Path(tmp) / "report"
                subprocess.run(
                    [sys.executable, "-m", "gnn_viz", "beliefs", source, "--out", dest],
                    capture_output=True,
                    check=True,
                )
                with (dest / "beliefs.csv").open(newline="") as stream:
                    rows = list(csv.DictReader(stream))
                self.assertEqual(len(rows), count)
                marks = ET.parse(dest / "figure.svg").findall(".//s:g[@data-state]", NS)
                plotted = {
                    (int(m.attrib["data-tick"]), m.attrib["data-state"]): float(
                        m.attrib["data-probability"]
                    )
                    for m in marks
                }
                if name == "beacon-beliefs":
                    expected = {
                        (s["tick"], k): v
                        for s in doc["samples"]
                        for k, v in zip(s["labels"], s["probabilities"], strict=True)
                    }
                    self.assertEqual(plotted, expected)
                    self.assertEqual(
                        [plotted[i, "ringing"] for i in (0, 1, 2)], [0.8, 8 / 9, 8 / 9]
                    )
                    self.assertEqual(
                        [
                            (int(row["Tick"]), row["State"], float(row["Probability"]))
                            for row in rows
                        ],
                        [(i, k, v) for (i, k), v in expected.items()],
                    )
                else:
                    self.assertEqual(
                        plotted,
                        {(0, f"state[{i}]"): v for i, v in enumerate(doc["posterior"])},
                    )
                    self.assertEqual(
                        [float(row["Probability"]) for row in rows], doc["posterior"]
                    )
                    self.assertTrue(all(row["Sample"] == "0" for row in rows))
                self.assertTrue(
                    all(row["Model SHA-256"].startswith("sha256:") for row in rows)
                )

    def test_coincident_states_keep_distinct_svg_labels_and_identifiers(self):
        doc = json.loads((ROOT / "examples/beacon-beliefs.json").read_text())
        states = ["x\v", r"x\u000b"]
        displayed = [r"x\u000b", r"x\\u000b"]
        sample = doc["samples"][0]
        doc["labels"] = states
        doc["samples"] = [
            {**sample, "tick": tick, "labels": states, "probabilities": [0.5, 0.5]}
            for tick in (0, 1)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            source.write_text(json.dumps(doc))
            report = Path(tmp) / "report"
            render("beliefs", source, report)

            rows = read_csv(report / "beliefs.csv")
            self.assertEqual(
                [(r["Tick"], r["State"], r["Probability"]) for r in rows],
                [(tick, state, "0.5") for tick in ("0", "1") for state in states],
            )
            panel = ET.parse(report / "figure.svg").find("s:g[@data-source]", NS)
            labels = [text.text for text in panel.findall("s:text", NS)]
            for state in displayed:
                self.assertIn(state, labels)
            self.assertCountEqual(
                [line.get("data-state") for line in panel.findall("s:polyline", NS)],
                displayed,
            )
            self.assertCountEqual(
                [
                    (
                        mark.get("data-tick"),
                        mark.get("data-state"),
                        mark.get("data-probability"),
                        mark.findtext("s:title", namespaces=NS),
                    )
                    for mark in panel.findall("s:g[@data-state]", NS)
                ],
                [
                    (tick, state, "0.5", f"{sample['source']}, {state}, tick {tick}: 0.5")
                    for tick in ("0", "1")
                    for state in displayed
                ],
            )

    def test_bidi_zero_width_and_c1_labels_cannot_hide_or_reorder(self):
        doc = json.loads((ROOT / "examples/beacon-beliefs.json").read_text())
        sample = doc["samples"][0]
        states = ["ring\u202eing", "quiet\u200b", "c1\u0085"]
        displayed = [r"ring\u202eing", r"quiet\u200b", r"c1\u0085"]
        probabilities = [0.5, 0.3, 0.2]
        doc["labels"] = states
        doc["samples"] = [
            {**sample, "tick": tick, "labels": states, "probabilities": probabilities}
            for tick in (0, 1)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            source.write_text(json.dumps(doc))
            report = Path(tmp) / "report"
            render("beliefs", source, report)

            rows = read_csv(report / "beliefs.csv")
            self.assertEqual(
                [row["State"] for row in rows],
                [state for _ in (0, 1) for state in states],
            )
            svg_text = (report / "figure.svg").read_text()
            for hidden in ("\u202e", "\u200b", "\u0085"):
                self.assertNotIn(hidden, svg_text)
            panel = ET.parse(report / "figure.svg").find("s:g[@data-source]", NS)
            labels = [text.text for text in panel.findall("s:text", NS)]
            self.assertCountEqual(
                [value for value in labels if value in displayed], displayed
            )
            self.assertCountEqual(
                [line.get("data-state") for line in panel.findall("s:polyline", NS)],
                displayed,
            )
            self.assertCountEqual(
                [
                    (
                        mark.get("data-tick"),
                        mark.get("data-state"),
                        mark.findtext("s:title", namespaces=NS),
                    )
                    for mark in panel.findall("s:g[@data-state]", NS)
                ],
                [
                    (
                        str(tick),
                        state,
                        f"{sample['source']}, {state}, tick {tick}: {probability}",
                    )
                    for tick in (0, 1)
                    for state, probability in zip(
                        displayed, probabilities, strict=True
                    )
                ],
            )

        native = json.loads((ROOT / "examples/native-pymdp.json").read_text())
        native["model_id"] = "model\u202e\u200b\u0085"
        displayed_source = r"model\u202e\u200b\u0085"
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "native.json"
            source.write_text(json.dumps(native))
            report = Path(tmp) / "report"
            render("beliefs", source, report)

            panel = ET.parse(report / "figure.svg").find("s:g[@data-source]", NS)
            self.assertEqual(panel.get("data-source"), displayed_source)
            self.assertEqual(
                panel.findtext("s:title", namespaces=NS), displayed_source
            )
            self.assertEqual(panel.find("s:text", NS).text, displayed_source)
            self.assertNotIn("\u202e", (report / "figure.svg").read_text())
            self.assertEqual(
                [row["Source"] for row in read_csv(report / "beliefs.csv")],
                [native["model_id"]] * len(native["posterior"]),
            )

    def test_disallows_reordered_coordinates_invalid_mass_or_unsorted_time(self):
        old = json.loads((ROOT / "examples/beacon-beliefs.json").read_text())
        for key, value, reason in (
            ("labels", ["ringing", "quiet"], "order"),
            ("probabilities", [0.3, 0.4], "sum"),
            ("probabilities", [1.3, -0.3], "probab"),
            ("probabilities", [True, 0], "probab"),
            ("probabilities", [1], "vector"),
            ("tick", 0, "increasing"),
            ("source_sha256", "bad", "sha256"),
        ):
            with (
                self.subTest(key=key, value=value),
                self.assertRaisesRegex(ValueError, reason),
            ):
                doc = deepcopy(old)
                doc["samples"][1][key] = value
                belief_table(doc)
        doc = deepcopy(old)
        doc["samples"][2]["source_sha256"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "identity"):
            belief_table(doc)
        with self.assertRaisesRegex(ValueError, "expected"):
            belief_table(json.loads((ROOT / "examples/beacon-trace.json").read_text()))

    def test_refuses_unqualified_or_tampered_execution_receipts(self):
        old = json.loads((ROOT / "examples/native-pymdp.json").read_text())
        for edit, reason in [
            ({"status": "refused"}, "passed"),
            ({"posterior": [0.2, 0.8]}, "analytic"),
            ({"output_sha256": "sha256:" + "0" * 64}, "digest"),
            ({"runtime": {"changed": "one"}}, "digest"),
        ]:
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, reason):
                belief_table({**old, **edit})

    def test_native_receipt_uses_disclosed_observation_index(self):
        doc = json.loads((ROOT / "examples/native-pymdp.json").read_text())
        self.assertEqual(doc["observation"], 0)
        doc["observation"] = 3
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "native.json"
            source.write_text(json.dumps(doc))
            report = Path(tmp) / "report"
            render("beliefs", source, report)

            rows = read_csv(report / "beliefs.csv")
            self.assertEqual({row["Sample"] for row in rows}, {"3"})
            svg = ET.parse(report / "figure.svg")
            marks = svg.findall(".//s:g[@data-state]", NS)
            self.assertEqual({mark.attrib.get("data-tick") for mark in marks}, {"3"})
            for mark in marks:
                self.assertIn("sample 3", mark.findtext("s:title", namespaces=NS))
            html = (report / "index.html").read_text()
            self.assertIn("<td>3</td>", html)

    def test_native_receipt_requires_nonnegative_observation(self):
        original = json.loads((ROOT / "examples/native-pymdp.json").read_text())
        for label, present, value in (
            ("missing", False, None),
            ("negative", True, -1),
            ("boolean", True, True),
            ("fraction", True, 1.5),
            ("text", True, "0"),
        ):
            doc = deepcopy(original)
            if present:
                doc["observation"] = value
            else:
                doc.pop("observation")
            with (
                self.subTest(case=label),
                self.assertRaisesRegex(ValueError, "observation"),
            ):
                belief_table(doc)
        for label, present, value in (
            ("missing", False, None),
            ("negative", True, -1),
            ("boolean", True, True),
        ):
            doc = deepcopy(original)
            if present:
                doc["observation"] = value
            else:
                doc.pop("observation")
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "native.json"
                source.write_text(json.dumps(doc))
                out = Path(tmp) / "report"
                call = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "gnn_viz",
                        "beliefs",
                        source,
                        "--out",
                        out,
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(call.returncode, 2, label)
                self.assertIn("observation", call.stderr)
                self.assertFalse(out.exists())
                self.assertFalse(call.stdout)


def simultaneous_series():
    old = json.loads((ROOT / "examples/beacon-beliefs.json").read_text())
    beacon, relay, later = old["samples"]
    return {
        "schema": "gnn-belief-series/v2",
        "ports": ["beacon.belief", "relay.belief"],
        "provenance": old["provenance"],
        "samples": [
            {**beacon, "observation": 0},
            {
                **relay,
                "tick": 0,
                "labels": ["dim", "bright"],
                "probabilities": beacon["probabilities"],
                "action": 0,
            },
            later,
            {**later, "tick": 3, "probabilities": [0.4, 0.6]},
        ],
    }


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


class Trajectories(unittest.TestCase):
    def test_simultaneous_publishers_match_source_rows_and_separate_panels(self):
        doc = simultaneous_series()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            source.write_text(json.dumps(doc))
            report = Path(tmp) / "report"
            manifest = render("beliefs", source, report)
            self.assertEqual(manifest["rows"], {"beliefs": 8, "inputs": 4})
            expected = {
                (item["source"], item["tick"], state): value
                for item in doc["samples"]
                for state, value in zip(
                    item["labels"], item["probabilities"], strict=True
                )
            }
            beliefs = read_csv(report / "beliefs.csv")
            self.assertEqual(
                {
                    (row["Source"], int(row["Tick"]), row["State"]): float(
                        row["Probability"]
                    )
                    for row in beliefs
                },
                expected,
            )
            figure = ET.parse(report / "figure.svg")
            self.assertEqual(
                figure.getroot().get("aria-label"), figure.find("s:title", NS).text
            )
            self.assertEqual(
                figure.getroot().get("aria-description"), figure.find("s:desc", NS).text
            )
            panels = figure.findall(".//s:g[@data-source]", NS)
            self.assertEqual([p.attrib["data-source"] for p in panels], doc["ports"])
            self.assertEqual(
                {
                    (
                        panel.attrib["data-source"],
                        int(mark.attrib["data-tick"]),
                        mark.attrib["data-state"],
                    ): float(mark.attrib["data-probability"])
                    for panel in panels
                    for mark in panel.findall("s:g[@data-state]", NS)
                },
                expected,
            )
            for panel, state, shape in zip(
                panels, ("ringing", "bright"), ("circle", "path"), strict=True
            ):
                self.assertEqual(panel.find("s:text", NS).text, panel.get("data-source"))
                mark = panel.find(f"s:g[@data-state='{state}'][@data-tick='0']", NS)
                self.assertEqual(mark.get("data-probability"), "0.8")
                self.assertIsNotNone(mark.find(f"s:{shape}", NS))
                self.assertEqual(mark.find("s:text", NS).text, "0.800")
            self.assertFalse(figure.findall(".//s:g[@data-tick='1']", NS))
            self.assertFalse(panels[1].findall("s:g[@data-tick='2']", NS))
            self.assertFalse(panels[1].findall("s:polyline", NS))
            lines = panels[0].findall("s:polyline", NS)
            self.assertCountEqual(
                [line.get("data-state") for line in lines], ("quiet", "ringing")
            )
            for line in lines:
                state = line.get("data-state")
                circles = [
                    panels[0].find(
                        f"s:g[@data-state='{state}'][@data-tick='{tick}']/s:circle", NS
                    )
                    for tick in (2, 3)
                ]
                self.assertEqual(
                    line.get("points").split(),
                    [
                        f"{float(circle.get('cx')):.4f},{float(circle.get('cy')):.4f}"
                        for circle in circles
                    ],
                )
            inputs = read_csv(report / "inputs.csv")
            self.assertEqual(
                [
                    (r["Source"], r["Tick"], r["Observation index"], r["Action index"])
                    for r in inputs
                ],
                [
                    ("beacon.belief", "0", "0", "Not recorded"),
                    ("relay.belief", "0", "Not recorded", "0"),
                    ("beacon.belief", "2", "Not recorded", "Not recorded"),
                    ("beacon.belief", "3", "Not recorded", "Not recorded"),
                ],
            )
            self.assertEqual(
                [
                    (
                        panel.attrib["data-source"],
                        mark.attrib["data-input"],
                        mark.attrib["data-index"],
                    )
                    for panel in panels
                    for mark in panel.findall("s:g[@data-input][@data-tick='0']", NS)
                ],
                [
                    ("beacon.belief", "observation", "0"),
                    ("beacon.belief", "action", "Not recorded"),
                    ("relay.belief", "observation", "Not recorded"),
                    ("relay.belief", "action", "0"),
                ],
            )
            html = (report / "index.html").read_text()
            self.assertIn(doc["provenance"]["journal_sha256"], html)
            self.assertIn('<a href="inputs.csv">', html)

    def test_disclosure_rejects_extra_fields_and_unstable_bindings(self):
        original = simultaneous_series()
        for sample, changes, diagnostic in (
            (0, {"source": "another.port"}, "disclosed"),
            (0, {"payload": "raw"}, "unexpected"),
            (0, {"observation": False}, "nonnegative"),
            (1, {"action": -1}, "nonnegative"),
            (1, {"probabilities": [0, 0]}, "sum"),
            (2, {"tick": 0}, "sorted"),
            (2, {"source_sha256": "sha256:" + "0" * 64}, "identity"),
            (2, {"labels": ["ringing", "quiet"]}, "coordinates"),
        ):
            with (
                self.subTest(changes=changes),
                self.assertRaisesRegex(ValueError, diagnostic),
            ):
                doc = deepcopy(original)
                doc["samples"][sample].update(changes)
                trajectory_tables(doc)
        for ports, diagnostic in (
            (["beacon.belief", "beacon.belief"], "unique"),
            (["another.port", *original["ports"]], "requires a sample"),
        ):
            with (
                self.subTest(ports=ports),
                self.assertRaisesRegex(ValueError, diagnostic),
            ):
                trajectory_tables({**original, "ports": ports})

    def test_coordinated_series_uses_the_producers_probability_budget(self):
        from gnn_viz.beliefs import coordinated_samples, vector

        doc = json.loads((ROOT / "examples/beacon-selected-beliefs.json").read_bytes())
        for row in ([1, 0], [0.5, 0.5000000005]):
            doc["samples"][0]["probabilities"] = row
            self.assertTrue(coordinated_samples(doc))
        for invalid in ([0.5, 0.500000005], [0.5, 0.499999995], [1.0000000005, 0]):
            doc["samples"][0]["probabilities"] = invalid
            with self.subTest(row=invalid), self.assertRaises(ValueError):
                trajectory_tables(doc)
        # Preserve the historical tolerance of independent native and v1 data.
        self.assertEqual(vector([0.5, 0.500000005], 2), [0.5, 0.500000005])

    def test_native_receipts_keep_transition_actions_aligned_with_following_step(self):
        finals = []
        with tempfile.TemporaryDirectory() as tmp:
            for action in (0, 1):
                source = ROOT / "examples" / f"native-controlled-action-{action}.json"
                doc = json.loads(source.read_bytes())
                report = Path(tmp) / str(action)
                render("beliefs", source, report)
                table = read_csv(report / "beliefs.csv")
                self.assertEqual(
                    [float(row["Probability"]) for row in table],
                    [value for posterior in doc["posteriors"] for value in posterior],
                )
                inputs = read_csv(report / "inputs.csv")
                self.assertTrue(all(row["Source"] == doc["model_id"] for row in inputs))
                self.assertEqual(
                    [
                        (row["Step"], row["Observation index"], row["Action index"])
                        for row in inputs
                    ],
                    [("0", "0", "No transition"), ("1", "2", str(action))],
                )
                svg = ET.parse(report / "figure.svg")
                marks = svg.findall(".//s:g[@data-input='action']", NS)
                self.assertEqual(
                    [m.attrib["data-index"] for m in marks],
                    ["No transition", str(action)],
                )
                finals.append(doc["posteriors"][1][1])
        self.assertAlmostEqual(finals[0], 0.717948717948718)
        self.assertAlmostEqual(finals[1], 0.923611111111111)

    def test_controlled_receipt_rejects_modified_digest_target_and_shape(self):
        old = json.loads(
            (ROOT / "examples/native-controlled-action-0.json").read_text()
        )
        for edit, reason in (
            ({"observations": [0]}, "one posterior"),
            ({"actions": [-1]}, "nonnegative"),
            ({"expected_posteriors": [[0.2, 0.8], [0.3, 0.7]]}, "analytic"),
            ({"posteriors": [[0.2, 0.8], [0.3, 0.7]]}, "digest"),
            ({"runtime": {"platform": "different"}}, "digest"),
            ({"catalog_sha256": "invalid"}, "sha256"),
            ({"status": "rejected"}, "passed"),
        ):
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, reason):
                trajectory_tables({**old, **edit})

    def test_controlled_receipt_requires_model_identity(self):
        original = json.loads(
            (ROOT / "examples/native-controlled-action-1.json").read_text()
        )
        for label, present, value in (
            ("missing", False, None),
            ("empty", True, ""),
            ("nonstring", True, 7),
        ):
            doc = deepcopy(original)
            if present:
                doc["model_id"] = value
            else:
                doc.pop("model_id")
            with (
                self.subTest(case=label),
                self.assertRaisesRegex(ValueError, "model_id"),
            ):
                trajectory_tables(doc)
        for label, present, value in (
            ("missing", False, None),
            ("empty", True, ""),
        ):
            doc = deepcopy(original)
            if present:
                doc["model_id"] = value
            else:
                doc.pop("model_id")
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "controlled.json"
                source.write_text(json.dumps(doc))
                out = Path(tmp) / "report"
                call = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "gnn_viz",
                        "beliefs",
                        source,
                        "--out",
                        out,
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(call.returncode, 2, label)
                self.assertIn("model_id", call.stderr)
                self.assertFalse(out.exists())
                self.assertFalse(call.stdout)
