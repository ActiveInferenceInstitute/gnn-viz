"""Sharp information bounds for the controlled model's observable erasure."""

import hashlib
import json
import math

from gnn_viz.figures import INK, MUTED, canvas, element, label, serialize

if __package__:
    from .erasure import MODEL_SHA256, RED, information, joint
else:
    from erasure import MODEL_SHA256, RED, information, joint


def extremizer():
    """Return the maximizing mixture's posterior, weight on reading 0 and loss rate."""

    def entropy(p):
        return -p * math.log(p) - (1 - p) * math.log1p(-p)

    a, middle, b = [float(row[1] / sum(row)) for row in joint(1)]
    if not 0 < a < middle < b < 1:
        raise ValueError("Expected the three strictly ordered interior posteriors")
    q = 1 / (1 + math.exp((entropy(b) - entropy(a)) / (b - a)))
    w = (b - q) / (b - a)
    capacity = entropy(q) - w * entropy(a) - (1 - w) * entropy(b)
    return q, w, capacity


def bounds(e):
    """Minimum and maximum retained nats on the common attainable interval."""
    source = joint(1)
    _, w, capacity = extremizer()
    if not 0 <= e <= float(sum(source[2])) or e * w > sum(source[0]):
        raise ValueError("Erasure probability outside the certified interval")
    initial = information(source)
    return initial - e * capacity, initial


def figure(rows, tie):
    svg = canvas(
        936,
        446,
        "How much information survives an erasure?",
        "The gray band contains all action 1 gains. Its lower edge first meets "
        "the reliable action at 9.03 percent loss. The upper edge stays constant.",
    )
    label(svg, 26, 65, "Information about the next state in nats", size=17, color=MUTED)

    def y(v):
        return round(360 - 1700 * (v - 0.06), 4)

    def x(i):
        return 76 + 12 * i

    element(
        svg,
        "polygon",
        fill="#e3e3e3",
        points=f"76,{y(rows[0][2])} 652,{y(rows[-1][2])} 652,{y(rows[-1][1])}",
    )
    for tick in range(6, 23, 4):
        height = y(tick / 100)
        label(
            svg, 63, height + 5, f"{tick / 100:.2f}", size=16, color=MUTED, anchor="end"
        )
        element(svg, "line", x1=76, x2=652, y1=height, y2=height, stroke="#c4c4c4")
    for i in range(0, 49, 8):
        label(svg, x(i), 386, f"{i}%", size=16, anchor="middle")
    for col, key, title, color, dash in (
        (1, "minimum", "1   Least information", RED, "none"),
        (2, "maximum", "1   Most information", INK, "none"),
        (3, "reliable", "0   Reliable action", INK, "7 5"),
    ):
        points = " ".join(f"{x(i)},{y(row[col]):.4f}" for i, row in enumerate(rows))
        element(
            svg,
            "polyline",
            id=key,
            points=points,
            stroke=color,
            fill="none",
            stroke_dasharray=dash,
            stroke_width=3,
            aria_label=title,
        )
        label(svg, 675, y(rows[-1][col]), title, size=18, weight="bold", color=color)
        label(
            svg,
            675,
            y(rows[-1][col]) + 20,
            f"{rows[-1][col]:.6f} at 48%",
            size=15,
            color=MUTED,
        )
    cross = round(76 + 1200 * tie, 4)
    level = y(rows[0][3])
    element(
        svg,
        "line",
        x1=cross,
        x2=cross,
        y1=level,
        y2=360,
        stroke=RED,
        stroke_dasharray="3 4",
    )
    element(svg, "circle", cx=cross, cy=level, r=5, fill=RED)
    label(
        svg,
        cross + 13,
        284,
        f"First tie at {tie:.2%}",
        size=18,
        color=RED,
        weight="bold",
    )
    label(svg, cross + 13, 311, "Above this rate, either action can win.", size=17)
    label(
        svg,
        364,
        427,
        "Probability of an erasure after action 1",
        anchor="middle",
        size=18,
    )
    return serialize(svg)


def artifacts():
    q, w, capacity = extremizer()
    reliable = information(joint(0))
    tie = (information(joint(1)) - reliable) / capacity
    rows = [(i / 100, *bounds(i / 100), reliable) for i in range(49)]
    data = "loss,minimum,maximum,reliable\n" + "".join(
        f"{e:.2f},{lo:.12f},{hi:.12f},{fixed:.12f}\n" for e, lo, hi, fixed in rows
    )
    files = {"bounds.csv": data.encode(), "figures/bounds.svg": figure(rows, tie)}
    manifest = {
        "schema": "gnn-viz-information-bounds/v1",
        "model_sha256": MODEL_SHA256,
        "first_observation": 0,
        "unit": "nat",
        "first_tie": round(tie, 12),
        "loss_per_erasure": round(capacity, 12),
        "state_one_given_erasure": round(q, 12),
        "reading_zero_given_erasure": round(w, 12),
        "files": {n: hashlib.sha256(v).hexdigest() for n, v in files.items()},
    }
    files["bounds-manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    return files
