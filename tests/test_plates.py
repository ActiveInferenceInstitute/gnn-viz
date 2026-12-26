"""Recover the plotted coordinates from the paper figures and retained sources."""

import collections
import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.compare_controlled import comparison
from scripts.plates import cover, plates, samples, timeline

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PAPER = ROOT / "docs/manuscript"


def fixture(name):
    return json.loads((EXAMPLES / f"{name}.json").read_bytes())


class PrintFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pair = comparison(
            *(EXAMPLES / f"native-controlled-action-{i}.json" for i in range(2))
        )
        cls.csv = pair["controlled-pair.csv"]
        cls.art = plates(EXAMPLES, cls.csv)

    def marks(self, name, key):
        return ET.fromstring(self.art[f"figures/{name}.svg"]).findall(
            f".//*[@data-{key}]"
        )

    def test_retained_bytes_and_front_matter_order(self):
        config = (PAPER / "config.yaml").read_text()
        order = [line.split()[-1] for line in config.splitlines() if "- image:" in line]
        self.assertEqual(order, list(self.art))
        self.assertEqual(len(set(self.art.values())), 5)
        for path, data in self.art.items():
            self.assertEqual((PAPER / path).read_bytes(), data)

    def test_reject_missing_or_changed_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            example = Path(folder) / "thermometers.json"
            with self.assertRaises(FileNotFoundError):
                plates(Path(folder), self.csv)
            source = fixture("thermometers")
            source["routes"][1].pop("transform")
            example.write_text(json.dumps(source))
            with self.assertRaisesRegex(
                ValueError, "changed print fixture thermometers"
            ):
                plates(Path(folder), self.csv)

    def test_route_label_coordinates(self):
        doc = fixture("thermometers")
        axes = {
            part["id"] + ".belief": part["ports"]["belief"]["labels"]
            for part in doc["participants"]
        }
        lanes = self.marks("routes", "state")
        self.assertEqual(len(lanes), 4)
        for i, route in enumerate(doc["routes"]):
            for j, mark in enumerate(lanes[2 * i : 2 * i + 2]):
                self.assertEqual(mark.get("data-from"), route["from"])
                self.assertEqual(mark.get("data-to"), route["to"])
                label = axes[route["from"]][j]
                self.assertEqual(mark.get("data-state"), label)
                target = axes[route["to"]].index(label)
                tokens = mark.get("d").split()
                self.assertEqual(int(tokens[2]), 364 + 235 * i + 60 * j)
                self.assertEqual(int(tokens[-1]), 364 + 235 * i + 60 * target)

    def test_port_tick_cells_and_cover(self):
        deliveries = fixture("beacon-trace")["deliveries"]
        counts = collections.Counter((d["target"], d["tick"]) for d in deliveries)
        dots = self.marks("cover", "delivery")
        self.assertEqual(
            [int(m.get("data-delivery")) for m in dots],
            sorted(d["tick"] for d in deliveries),
        )
        cells = self.marks("deliveries", "count")
        self.assertEqual(len(cells), 12)
        for mark in cells:
            tick = int(mark.get("data-tick"))
            self.assertEqual(int(mark.get("cx")), 433 + 163 * tick)
            self.assertEqual(
                int(mark.get("data-count")), counts[mark.get("data-port"), tick]
            )

    def test_publisher_and_trial_widths_match_recorded_data(self):
        selected = fixture("beacon-selected-beliefs")
        trace = fixture("beacon-trace")
        for field in ("journal_sha256", "workflow_sha256"):
            self.assertNotEqual(
                selected["provenance"][field].removeprefix("sha256:"), trace[field]
            )
        bars = self.marks("publishers", "probability")
        self.assertEqual(len(bars), 6)
        for m in bars:
            sample = selected["samples"][int(m.get("data-tick"))]
            self.assertEqual(m.get("data-publisher"), sample["source"])
            p = sample["probabilities"][sample["labels"].index(m.get("data-label"))]
            self.assertEqual(float(m.get("width")), 810 * p)
        for m, row in zip(
            self.marks("contrast", "action"),
            csv.DictReader(self.csv.decode().splitlines()),
            strict=True,
        ):
            a, step = int(row["Trial action"]), int(row["Step"])
            p = fixture(f"native-controlled-action-{a}")["posteriors"][step][1]
            self.assertEqual(p, float(row["Probability"]))
            self.assertEqual(m.get("data-action"), str(a))
            self.assertEqual(m.get("data-step"), str(step))
            self.assertEqual(float(m.get("width")), 600 * p)


class WiderTickRange(unittest.TestCase):
    """A reviewed fixture may carry more ticks than the retained case study."""

    def table(self, rows):
        return collections.namedtuple("Table", "rows")(rows)

    def test_cover_indexes_the_palette_by_position(self):
        rows = [(0, "a"), (1, "b"), (2, "a"), (3, "b")]
        svg = cover(self.table(rows))
        ticks = {mark.get("data-delivery") for mark in svg.findall(".//*[@data-delivery]")}
        self.assertEqual(ticks, {"0", "1", "2", "3"})

    def test_timeline_iterates_the_observed_ticks(self):
        deliveries = self.table([(0, "outdoor", 1), (1, "indoor", 2), (3, "outdoor", 4)])
        empty = self.table([])
        svg = timeline(deliveries, empty, empty)
        labels = [
            node.text
            for node in svg.iter()
            if node.text and node.text.startswith("Tick ")
        ]
        self.assertEqual(labels, ["Tick 0", "Tick 1", "Tick 3"])
        marks = svg.findall(".//*[@data-tick]")
        self.assertEqual(len(marks), 3 * 2)
        self.assertEqual(
            collections.Counter(mark.get("data-port") for mark in marks),
            {"outdoor": 3, "indoor": 3},
        )
        self.assertEqual(len({mark.get("cy") for mark in marks}), 2)

    def test_repeated_port_shares_one_timeline_row(self):
        deliveries = self.table(
            [(tick, "outdoor", tick) for tick in (100, 250, 400)]
        )
        empty = self.table([])
        svg = timeline(deliveries, empty, empty)
        labels = [
            node.text
            for node in svg.iter()
            if node.text and node.text.startswith("Tick ")
        ]
        self.assertEqual(labels, ["Tick 100", "Tick 250", "Tick 400"])
        marks = svg.findall(".//*[@data-tick]")
        self.assertEqual(len(marks), 3)
        self.assertEqual({mark.get("data-port") for mark in marks}, {"outdoor"})
        self.assertEqual({mark.get("cy") for mark in marks}, {"388"})
        self.assertEqual(
            {mark.get("cx") for mark in marks}, {"433", "596", "759"}
        )

    def test_samples_fit_high_noncontiguous_ticks_within_viewbox(self):
        ticks = (90, 240, 430)
        doc = {
            "schema": "gnn-belief-series/v2",
            "ports": ["beacon.belief"],
            "provenance": {
                "run_id": "beacon-run",
                "journal_sha256": "sha256:" + "a" * 64,
                "workflow_sha256": "sha256:" + "b" * 64,
            },
            "samples": [
                {
                    "tick": tick,
                    "source": "beacon.belief",
                    "source_sha256": "sha256:" + "c" * 64,
                    "labels": ["quiet", "ringing"],
                    "probabilities": probabilities,
                }
                for tick, probabilities in zip(
                    ticks,
                    ([0.2, 0.8], [0.5, 0.5], [0.8, 0.2]),
                    strict=True,
                )
            ],
        }
        svg = samples(doc)
        bars = svg.findall(".//*[@data-probability]")
        self.assertEqual(len(bars), 6)
        self.assertEqual(
            [mark.get("data-tick") for mark in bars[::2]],
            [str(tick) for tick in ticks],
        )
        for mark in bars:
            top = float(mark.get("y"))
            self.assertGreaterEqual(top, 0)
            self.assertLessEqual(top + float(mark.get("height")), 960)
        texts = [node.text for node in svg.iter() if node.text]
        for tick in ticks:
            self.assertIn(f"Tick {tick}    beacon.belief", texts)
