import csv
import hashlib
import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.compare_controlled import comparison

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [ROOT / "examples" / f"native-controlled-action-{i}.json" for i in (0, 1)]
SVG = "{http://www.w3.org/2000/svg}"


class ControlledPair(unittest.TestCase):
    def test_retained_receipts_table_marks_and_difference(self):
        artifacts = comparison(*SOURCES)
        paper = ROOT / "docs/manuscript"
        for name, content in artifacts.items():
            self.assertEqual(content, (paper / name).read_bytes())
        manifest = json.loads(artifacts.pop("controlled-pair-manifest.json"))
        for name, content in artifacts.items():
            self.assertEqual(
                manifest["files"][name], hashlib.sha256(content).hexdigest()
            )
        rows = list(
            csv.DictReader(artifacts["controlled-pair.csv"].decode().splitlines())
        )
        figure = ET.fromstring(artifacts["figures/controlled-pair.svg"])
        marks = figure.findall(f".//{SVG}g[@data-probability]")
        self.assertEqual((len(rows), len(marks)), (4, 4))
        references = [Fraction(28, 39), Fraction(133, 144)]
        for action, source in enumerate(SOURCES):
            raw = source.read_bytes()
            doc = json.loads(raw)
            self.assertEqual(
                manifest["inputs"][source.name], hashlib.sha256(raw).hexdigest()
            )
            for step, posterior in enumerate(doc["posteriors"]):
                row = rows[2 * action + step]
                mark = marks[2 * action + step]
                reference = references[action] if step else Fraction(1, 3)
                self.assertEqual(row["Trial action"], str(action))
                self.assertEqual(row["Step"], str(step))
                self.assertEqual(row["Observation"], str(doc["observations"][step]))
                self.assertEqual(row["State"], doc["state_labels"][1])
                self.assertEqual(float(row["Probability"]), posterior[1])
                self.assertEqual(Fraction(row["Reference"]), reference)
                self.assertEqual(float(mark.get("data-probability")), posterior[1])
                self.assertEqual(mark.get("data-action"), str(action))
                self.assertEqual(mark.get("data-step"), str(step))
                self.assertIn(str(reference), list(mark.itertext()))
                circle = mark.find(f"{SVG}circle")
                self.assertEqual(
                    float(circle.get("cx")), 110 + action * 378 + step * 170
                )
                y = float(circle.get("cy"))
                self.assertAlmostEqual((286 - y) / 152, posterior[1])
        difference = references[1] - references[0]
        self.assertEqual(difference, Fraction(385, 1872))
        self.assertEqual(manifest["reference_difference"], str(difference))
        self.assertAlmostEqual(manifest["recorded_difference"], float(difference))
        self.assertIn(str(difference), "".join(figure.itertext()))

    def test_unmatched_or_invalid_trials_fail_before_rendering(self):
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / SOURCES[1].name
            with self.assertRaises(FileNotFoundError):
                comparison(SOURCES[0], candidate)
            candidate.write_text('{"actions":[1],"actions":[0]}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                comparison(SOURCES[0], candidate)
            candidate.write_bytes(SOURCES[1].read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "changed retained receipt"):
                comparison(SOURCES[0], candidate)
            errors = {
                "actions": "transition action",
                "state_labels": "state order",
                "posteriors": "initial posterior",
                "output_sha256": "output digest",
            }
            for field, replacement in (
                ("catalog_sha256", None),
                ("catalog_sha256", "sha256:" + "1" * 64),
                ("source_sha256", "sha256:" + "2" * 64),
                ("record_sha256", "sha256:" + "3" * 64),
                ("model_id", "other"),
                ("core_revision", "a" * 40),
                ("worker_sha256", "sha256:" + "4" * 64),
                ("executor_version", "changed"),
                ("backend", "other"),
                ("observations", [1, 2]),
                ("actions", [0]),
                ("state_labels", ["state[1]", "state[0]"]),
                ("runtime", {"platform": "other"}),
                (
                    "posteriors",
                    [[0.6666666666666666, 0.3333333333333333], [11 / 144, 133 / 144]],
                ),
                ("output_sha256", "sha256:" + "4" * 64),
            ):
                expected = errors.get(field, field)
                with (
                    self.subTest(field=field),
                    self.assertRaisesRegex(ValueError, expected),
                ):
                    doc = json.loads(SOURCES[1].read_bytes())
                    if replacement is None:
                        del doc[field]
                    else:
                        doc[field] = replacement
                    if field in ("runtime", "posteriors"):
                        payload = {key: doc[key] for key in ("posteriors", "runtime")}
                        encoded = json.dumps(
                            payload, sort_keys=True, separators=(",", ":")
                        )
                        doc["output_sha256"] = (
                            "sha256:" + hashlib.sha256(encoded.encode()).hexdigest()
                        )
                    candidate.write_text(json.dumps(doc))
                    comparison(SOURCES[0], candidate)
