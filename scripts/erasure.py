"""Reproduce the channel comparison in the manuscript from the documented controlled model."""

import hashlib
import json
import math
from fractions import Fraction as F

from gnn_viz.figures import INK, MUTED, canvas, element, label, serialize

# Exact transcription in the GNN source's order. See docs/verification.md for the pinned bytes.
MODEL_SHA256 = "13c0d2f16084d08b9e276487689a9e0834d07305d6f1bf16050e5ef39ba34970"
A = ((6, 1), (3, 2), (1, 7))  # Counts out of ten in each state column.
B = (((9, 2), (4, 7)), ((1, 8), (6, 3)))
D = (F(1, 4), F(3, 4))
RED = "#a71824"


def joint(action):
    """Return (reading, final state) probabilities conditional on the initial reading 0."""
    if action not in (0, 1):
        raise ValueError("Unknown control")
    initial = [D[s] * A[0][s] for s in range(2)]
    prediction = [
        sum(initial[u] * B[s][u][action] for u in range(2)) / (10 * sum(initial))
        for s in range(2)
    ]
    return tuple(tuple(prediction[s] * n / 10 for s, n in enumerate(row)) for row in A)


def experiment(action, e, rule):
    """Append an explicit erasure symbol. e is the requested marginal probability of erasure."""
    source = joint(action)
    if rule not in ("selective", "independent") or not 0 <= e <= 1:
        raise ValueError("Invalid channel")
    lost = (0, 0, F(e) / sum(source[2])) if rule == "selective" else (F(e),) * 3
    if max(lost) > 1:
        raise ValueError("Requested mass exceeds the frequency of reading 2")
    delivered = tuple(
        tuple((1 - lost[i]) * m for m in row) for i, row in enumerate(source)
    )
    missing = tuple(
        sum(lost[i] * row[s] for i, row in enumerate(source)) for s in range(2)
    )
    return (*delivered, missing)


def information(rows):
    """Compute I(state;report) = H(state) + H(report) - H(state,report) in nats."""

    def h(values):
        return -math.fsum(float(v) * math.log(float(v)) for v in values if v)

    return (
        h(map(sum, zip(*rows, strict=True)))
        + h(map(sum, rows))
        - h(v for row in rows for v in row)
    )


def figure(rows, switch):
    svg = canvas(
        880,
        460,
        "The same loss rate can favor opposite controls",
        "Action 0 has a reliable channel. Action 1 overtakes it when an explicit "
        "erasure identifies reading 2, but loses for independent erasure above "
        f"{100 * switch:.2f} percent. Information is in natural units.",
    )
    label(
        svg,
        25,
        69,
        "Expected information about the next state  /  nats",
        size=18,
        color=MUTED,
    )

    def height(value):
        return round(360 - 1900 * (value - 0.1), 4)

    for j in range(7):
        value = 0.1 + j * 0.02
        y = height(value)
        label(svg, 71, y + 5, f"{value:.2f}", anchor="end", size=16, color=MUTED)
        element(svg, "line", x1=85, x2=613, y1=y, y2=y, stroke="#d3d3d3")
    for j in range(0, 49, 8):
        label(svg, 85 + 11 * j, 386, f"{j}%", size=16, anchor="middle")
    for index, (key, name, color, dash) in enumerate(
        (
            ("fixed", "0   Reliable delivery", INK, "8 5"),
            ("independent", "1   Independent loss", RED, "none"),
            ("selective", "1   Erase only reading 2", INK, "none"),
        ),
        1,
    ):
        points = " ".join(
            f"{85 + i * 11},{height(r[index]):.4f}" for i, r in enumerate(rows)
        )
        element(
            svg,
            "polyline",
            id=key,
            points=points,
            stroke=color,
            fill="none",
            stroke_dasharray=dash,
            stroke_width=3,
            aria_label=name,
        )
        y = height(rows[-1][index])
        label(svg, 631, y + 3, name, size=18, weight="bold", color=color)
        label(svg, 631, y + 23, f"{rows[-1][index]:.6f} at 48%", size=15, color=MUTED)
    x = round(85 + 1100 * switch, 4)
    y = height(rows[0][1])
    element(svg, "line", x1=x, y1=y, x2=x, y2=360, stroke=MUTED, stroke_dasharray="3 5")
    element(svg, "circle", cx=x, cy=y, r=6, fill=RED)
    label(svg, x + 13, 310, "Ranking changes", size=17, weight="bold")
    label(svg, x + 13, 333, f"at {switch:.2%} independent loss", size=16)
    label(
        svg,
        349,
        427,
        "Probability of an erasure after action 1",
        anchor="middle",
        size=18,
    )
    return serialize(svg)


def artifacts():
    """Return deterministic CSV, accessible SVG and the source identity used in both."""
    fixed = information(joint(0))
    switch = 1 - fixed / information(joint(1))
    rows = []
    for i in range(49):
        e = F(i, 100)
        rows.append(
            (
                e,
                fixed,
                information(experiment(1, e, "independent")),
                information(experiment(1, e, "selective")),
            )
        )
    csv = "erasure,fixed,independent,selective\n" + "".join(
        f"{e},{base:.12f},{ind:.12f},{sel:.12f}\n" for e, base, ind, sel in rows
    )
    files = {"erasure.csv": csv.encode(), "figures/erasure.svg": figure(rows, switch)}
    manifest = {
        "schema": "gnn-viz-erasure/v1",
        "model_sha256": MODEL_SHA256,
        "switch": round(switch, 12),
        "unit": "nat",
        "first_observation": 0,
        "files": {
            name: hashlib.sha256(value).hexdigest() for name, value in files.items()
        },
    }
    files["erasure-manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    return files
