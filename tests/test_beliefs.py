import csv
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_viz.beliefs import belief_table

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
