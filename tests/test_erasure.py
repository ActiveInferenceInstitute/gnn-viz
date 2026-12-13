"""Exact report masses, independent information identity and CSV/figure parity."""

import csv
import hashlib
import io
import json
import math
import unittest
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.erasure import artifacts, experiment, joint

PAPER = Path(__file__).resolve().parents[1] / "docs/manuscript"


class ErasureTests(unittest.TestCase):
    def test_filter_and_censoring(self):
        for action, target in enumerate((F(28, 39), F(133, 144))):
            row = joint(action)[2]
            self.assertEqual(row[1] / sum(row), target)
        for i in range(49):
            e = F(i, 100)
            for rule in ("independent", "selective"):
                outcome = experiment(1, e, rule)
                self.assertEqual(sum(map(sum, outcome)), 1)
                self.assertEqual(sum(outcome[3]), e)
                for state in (0, 1):
                    self.assertEqual(
                        sum(row[state] for row in outcome),
                        [F(11, 30), F(19, 30)][state],
                    )
                if e:
                    self.assertEqual(
                        outcome[3][1] / e,
                        F(19, 30) if rule == "independent" else F(133, 144),
                    )

    def test_invalid_domain(self):
        for args in [
            (1, F(49, 100), "selective"),
            (0, F(27, 100), "selective"),
            (0, -1, "independent"),
            (2, 0, "selective"),
            (1, 0, "maybe"),
            (1, 2, "independent"),
        ]:
            with self.assertRaises(ValueError):
                experiment(*args)

    def test_information_and_data_marks(self):
        data = artifacts()
        for name, raw in data.items():
            self.assertEqual(raw, (PAPER / name).read_bytes())
        m = json.loads(data["erasure-manifest.json"])
        for key, value in m["files"].items():
            self.assertEqual(hashlib.sha256(data[key]).hexdigest(), value)
        for i in (0, 1):
            source = json.loads(
                (
                    PAPER.parents[1] / "examples" / f"native-controlled-action-{i}.json"
                ).read_text()
            )
            self.assertEqual(source["source_sha256"], "sha256:" + m["model_sha256"])
        table = list(csv.DictReader(io.StringIO(data["erasure.csv"].decode())))
        self.assertEqual(len(table), 49)
        svg = ET.fromstring(data["figures/erasure.svg"])
        manifest = json.loads(data["erasure-manifest.json"])
        self.assertAlmostEqual(
            manifest["switch"],
            1 - float(table[0]["fixed"]) / float(table[0]["independent"]),
        )
        for name in ("fixed", "independent", "selective"):
            curve = svg.find(f".//*[@id='{name}']")
            points = curve.attrib["points"].split()
            self.assertEqual(len(points), len(table))
            for i, (entry, xy) in enumerate(zip(table, points, strict=True)):
                e = F(entry["erasure"])
                self.assertEqual(e, F(i, 100))
                counts = (
                    experiment(0, 0, "independent")
                    if name == "fixed"
                    else experiment(1, e, name)
                )
                prior = [sum(row[s] for row in counts) for s in (0, 1)]
                # Conditional relative entropy, independent of the entropy-difference calculation.
                gain = sum(
                    float(m) * math.log(float(m / (sum(row) * prior[s])))
                    for row in counts
                    for s, m in enumerate(row)
                    if m
                )
                self.assertAlmostEqual(gain, float(entry[name]), places=11)
                x, y = map(float, xy.split(","))
                self.assertAlmostEqual(x, 85 + 11 * i, places=3)
                self.assertAlmostEqual(y, 360 - 1900 * (gain - 0.1), places=3)
            self.assertIn("aria-label", curve.attrib)
        self.assertGreater(float(table[25]["selective"]), float(table[25]["fixed"]))
        self.assertLess(float(table[25]["independent"]), float(table[25]["fixed"]))
