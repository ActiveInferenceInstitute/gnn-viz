"""Reproduce the manuscript's paired comparison from two retained Execute receipts."""

import hashlib
import json
from fractions import Fraction

from gnn_viz import __version__
from gnn_viz.beliefs import CONTROLLED, controlled_samples
from gnn_viz.cli import csv_bytes
from gnn_viz.figures import INK, MUTED, TEAL, canvas, element, label, serialize
from gnn_viz.records import Table, expect, read_document

# Analytic targets for the controlled_observation fixture, independent of
# the rounded PyMDP outputs. See examples/README.md for producer provenance.
INITIAL = Fraction(1, 3)
FINAL = (Fraction(28, 39), Fraction(133, 144))
GAP = FINAL[1] - FINAL[0]
DIGESTS = (
    "aa642b684b3b99805bc6f9c01ff9ffb3e7dc7fbb7dbc05b97f8532a8d55ee180",
    "dc87668b1c214cd787f86d899d33cc0470a6ff78747b8506d610d2d67abd429b",
)


def comparison(zero, one):
    """Return all three paper artifacts, or fail before writing any of them."""
    rows, inputs = [], {}
    for action, path in enumerate((zero, one)):
        raw, doc = read_document(path)
        expect(doc.get("schema") == CONTROLLED, "expected a controlled v2 receipt")
        samples = controlled_samples(doc)
        expect(doc["actions"] == [action], f"expected transition action {action}")
        expect(doc["observations"] == [0, 2], "expected observations 0 and 2")
        expect(
            doc["state_labels"] == ["state[0]", "state[1]"], "unexpected state order"
        )
        if not action:
            first = doc
        for field in (
            "model_id",
            "source_sha256",
            "record_sha256",
            "catalog_sha256",
            "backend",
            "executor_version",
            "worker_sha256",
            "core_revision",
            "runtime",
        ):
            expect(field in doc and doc[field] == first[field], f"unmatched {field}")
        expect(
            doc["posteriors"][0] == first["posteriors"][0],
            "unmatched initial posterior",
        )
        for step, _, _, labels, values, observation, _ in samples:
            target = FINAL[action] if step else INITIAL
            expect(
                doc["expected_posteriors"][step][1] == float(target), "wrong reference"
            )
            rows.append((action, step, observation, labels[1], values[1], target))
        digest = hashlib.sha256(raw).hexdigest()
        expect(
            digest == DIGESTS[action], f"changed retained receipt for action {action}"
        )
        inputs[f"native-controlled-action-{action}.json"] = digest

    table = Table(
        "controlled-pair",
        ("Trial action", "Step", "Observation", "State", "Probability", "Reference"),
        tuple(rows),
    )
    files = {
        "controlled-pair.csv": csv_bytes(table).replace(b"\r\n", b"\n"),
        "figures/controlled-pair.svg": serialize(pair_figure(table)),
    }
    manifest = {
        "schema": "gnn-viz-controlled-pair/v1",
        "generator_version": __version__,
        "inputs": inputs,
        "files": {
            name: hashlib.sha256(data).hexdigest() for name, data in files.items()
        },
        "state": "state[1]",
        "contrast": "action 1 minus action 0 at step 1",
        "reference_difference": str(GAP),
        "recorded_difference": rows[3][4] - rows[1][4],
    }
    files["controlled-pair-manifest.json"] = (
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    ).encode()
    return files


def pair_figure(table):
    svg = canvas(
        780,
        389,
        "Two actions under the same observations",
        f"The state[1] posterior starts at {INITIAL} after observation 0. "
        f"After observation 2 it reaches {FINAL[0]} for action 0 and "
        f"{FINAL[1]} for action 1. The difference is {GAP}.",
    )
    label(
        svg,
        24,
        66,
        "Posterior probability of state[1]   ·   Fractions show analytic targets",
        color=MUTED,
    )
    for action, color in enumerate((TEAL, "#8a4220")):
        left = 65 + action * 378
        label(
            svg,
            left + 127,
            103,
            f"Action {action}",
            color=color,
            weight="bold",
            anchor="middle",
            size=19,
        )
        for tick in (0, 0.5, 1):
            y = 286 - 152 * tick
            element(svg, "line", x1=left, y1=y, x2=left + 260, y2=y, stroke="#bacbc7")
            label(svg, left - 10, y + 5, tick, color=MUTED, anchor="end", size=14)
        points = []
        for _, step, obs, _, probability, target in table.rows[
            2 * action : 2 * action + 2
        ]:
            x = left + 45 + 170 * step
            y = round(286 - 152 * probability, 6)
            if points:
                element(
                    svg,
                    "line",
                    x1=points[0][0],
                    y1=points[0][1],
                    x2=x,
                    y2=y,
                    stroke=color,
                    stroke_width=3,
                )
            points.append((x, y))
            mark = element(
                svg,
                "g",
                data_action=action,
                data_step=step,
                data_probability=probability,
            )
            element(
                mark, "title"
            ).text = f"Action {action}, observation {obs}, state[1] = {probability}"
            element(mark, "circle", cx=x, cy=y, r=6, fill=color)
            label(
                mark,
                x,
                y - 15 if step else y + 25,
                target,
                size=19,
                color=color,
                weight="bold",
                anchor="middle",
            )
            label(mark, x, 311, f"Observation {obs}", size=15, anchor="middle")
    element(svg, "rect", x=24, y=335, width=732, height=40, rx=6, fill="#dfebe6")
    label(
        svg,
        390,
        361,
        f"Final difference   ·   {FINAL[1]} − {FINAL[0]} = {GAP}   ·   +{float(GAP) * 100:.2f} percentage points",
        color=INK,
        anchor="middle",
        weight="bold",
        size=17,
    )
    return svg
