"""Independent information-radius check and table-to-graphic parity."""

import csv
import io
import json
import math
import unittest
from xml.etree import ElementTree as ET

from scripts.erasure import information, joint
from scripts.information_bounds import artifacts, bounds, extremizer


class InformationBounds(unittest.TestCase):
    def test_information_radius(self):
        # A separate KL certificate bounds every mixture of the three readings.
        q, w, capacity = extremizer()
        probabilities = [float(row[1] / sum(row)) for row in joint(1)]
        distances = [
            p * math.log(p / q) + (1 - p) * math.log((1 - p) / (1 - q))
            for p in probabilities
        ]
        self.assertAlmostEqual(w * probabilities[0] + (1 - w) * probabilities[2], q)
        self.assertAlmostEqual(distances[0], distances[2])
        self.assertLess(distances[1], distances[0])
        self.assertAlmostEqual(max(distances), capacity)
        self.assertAlmostEqual(capacity, 0.282406593535824)

    def test_attainment_and_feasibility(self):
        _, w, _ = extremizer()
        source = joint(1)
        for percent in range(49):
            e = percent / 100
            low, high = bounds(e)
            for mixture, target in (((w, 0, 1 - w), low), ((0, 0, 1), high)):
                keep = [1 - e * x / float(sum(row)) for x, row in zip(mixture, source, strict=True)]
                self.assertTrue(all(0 <= k <= 1 for k in keep))
                kept = [tuple(k * p for p in row) for k, row in zip(keep, source, strict=True)]
                erased = tuple(
                    sum(row[s] * (1 - k) for row, k in zip(source, keep, strict=True))
                    for s in range(2)
                )
                self.assertAlmostEqual(sum(erased), e)
                self.assertAlmostEqual(information([*kept, erased]), target)
        for e in [-0.01, 0.480001, math.inf, math.nan]:
            with self.assertRaises(ValueError):
                bounds(e)

    def test_csv_and_svg(self):
        files = artifacts()
        rows = list(csv.DictReader(io.StringIO(files["bounds.csv"].decode())))
        self.assertEqual(len(rows), 49)
        fig = ET.fromstring(files["figures/bounds.svg"])
        for field in ("minimum", "maximum", "reliable"):
            line = fig.find(f".//*[@id='{field}']")
            marks = line.attrib["points"].split()
            self.assertEqual(len(marks), 49)
            for i, (row, xy) in enumerate(zip(rows, marks, strict=True)):
                e = i / 100
                self.assertAlmostEqual(float(row["loss"]), e)
                lo, hi = bounds(e)
                expected = {
                    "minimum": lo,
                    "maximum": hi,
                    "reliable": information(joint(0)),
                }
                self.assertAlmostEqual(float(row[field]), expected[field], places=11)
                x, y = map(float, xy.split(","))
                self.assertEqual(x, 76 + i * 12)
                self.assertAlmostEqual(
                    y, 360 - 1700 * (expected[field] - 0.06), places=3
                )
        data = json.loads(files["bounds-manifest.json"])
        e = data["first_tie"]
        self.assertAlmostEqual(bounds(e)[0], information(joint(0)))
        self.assertGreater(bounds(e - 0.001)[0], information(joint(0)))
        self.assertLess(bounds(e + 0.001)[0], information(joint(0)))
