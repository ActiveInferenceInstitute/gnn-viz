"""Read only explicitly disclosed state probabilities and preserve coordinate identity."""

import hashlib
import json
import math
import re

from .figures import MUTED, TEAL, canvas, element, label
from .records import Table, endpoint, expect, natural, objects, string, string_list


def sha(value):
    expect(
        isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value),
        "expected sha256:<64 lowercase hex digits>",
    )
    return value


def vector(values, count):
    expect(
        isinstance(values, list) and len(values) == count and count > 0,
        "belief vector differs from the state coordinates",
    )
    expect(
        all(type(x) in (int, float) and 0 <= x <= 1 for x in values),
        "state probabilities must be finite values in [0, 1]",
    )
    expect(abs(math.fsum(values) - 1) <= 1e-8, "state probabilities must sum to one")
    return values


def observations(doc):
    labels = string_list(doc.get("labels"), "state labels")
    expect(
        labels and len(set(labels)) == len(labels),
        "state labels must be unique and nonempty",
    )
    lineage = doc.get("provenance")
    expect(isinstance(lineage, dict), "belief series requires provenance")
    string(lineage.get("run_id"), "provenance.run_id")
    sha(lineage.get("journal_sha256"))
    sha(lineage.get("workflow_sha256"))
    rows = []
    bindings = {}
    last_tick = -1
    for item in objects(doc, "samples"):
        tick = natural(item.get("tick"), "tick")
        expect(tick > last_tick, "series ticks must be strictly increasing")
        last_tick = tick
        source = endpoint(item.get("source"))
        identifier = sha(item.get("source_sha256"))
        expect(
            bindings.setdefault(source, identifier) == identifier,
            "source model identity changed within series",
        )
        expect(
            string_list(item.get("labels"), "sample labels") == labels,
            "sample state labels or coordinate order differ from series",
        )
        values = vector(item.get("probabilities"), len(labels))
        rows.extend(
            (tick, key, value, source, identifier)
            for key, value in zip(labels, values, strict=True)
        )
    expect(rows, "belief series needs at least one sample")
    return "Tick", rows


def native(doc):
    expect(
        doc.get("status") == "passed"
        and doc.get("operation") == "categorical-state-update",
        "native receipt must record a passed categorical-state-update",
    )
    model = string(doc.get("model_id"), "model_id")
    identity = sha(doc.get("source_sha256"))
    posterior = doc.get("posterior")
    expect(isinstance(posterior, list), "native receipt needs a posterior array")
    values = vector(posterior, len(posterior))
    expected = vector(doc.get("expected_posterior"), len(values))
    expect(
        max(abs(x - y) for x, y in zip(values, expected, strict=True)) <= 1e-8,
        "native posterior differs from its analytic target",
    )
    runtime = doc.get("runtime")
    expect(
        isinstance(runtime, dict) and runtime,
        "native receipt requires runtime identity",
    )
    encoded = json.dumps(
        {"posterior": posterior, "runtime": runtime},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    expect(
        sha(doc.get("output_sha256"))
        == "sha256:" + hashlib.sha256(encoded.encode()).hexdigest(),
        "native output digest mismatch",
    )
    return "Sample", [
        (0, f"state[{i}]", value, model, identity) for i, value in enumerate(values)
    ]


def belief_table(doc):
    if doc.get("schema") == "gnn-belief-series/v1":
        axis, rows = observations(doc)
    else:
        expect(
            doc.get("schema") == "gnn-execution-receipt/v1",
            "expected gnn-belief-series/v1 or gnn-execution-receipt/v1",
        )
        axis, rows = native(doc)
    return Table(
        "beliefs",
        (axis, "State", "Probability", "Source", "Model SHA-256"),
        tuple(rows),
    )


def belief_figure(table):
    axis = table.columns[0]
    grouped = {}
    ticks = {}
    for tick, state, value, *_ in table.rows:
        grouped.setdefault(state, []).append((tick, value))
        ticks.setdefault(tick, len(ticks))
    left = max(138, 10 * max(len(x) for x in grouped) + 60)
    step = max(96, 12 * max(len(str(t)) for t in ticks) + 30)
    width = max(530, left + 70 + step * (len(ticks) - 1) + 70)
    plot_width = width - left - 70
    height = 115 + len(grouped) * 118
    svg = canvas(
        width,
        height,
        "Recorded state probabilities",
        "Each panel has the same vertical scale, zero to one. Labeled points represent disclosed probabilities. Columns are equally spaced observations in the supplied order. The beliefs table retains full precision and source identity.",
    )
    label(
        svg, 24, 65, f"{axis} order · common probability scale from 0 to 1", color=MUTED
    )

    def x_pos(tick):
        if len(ticks) == 1:
            return left + plot_width / 2
        return left + (ticks[tick] / (len(ticks) - 1)) * plot_width

    for tick in ticks:
        label(svg, x_pos(tick), 93, str(tick), anchor="middle", weight="bold")
    for i, (state, series) in enumerate(grouped.items()):
        top = 121 + i * 118
        label(svg, 24, top + 36, state, weight="bold")
        for probability, y in [(1, top), (0, top + 65)]:
            label(
                svg, left - 17, y + 5, probability, anchor="end", color=MUTED, size=12
            )
            element(
                svg,
                "path",
                d=f"M{left - 8} {y} H{width - 43}",
                stroke="#a8bcb7",
                fill="none",
            )
        points = [(x_pos(t), top + 65 * (1 - p)) for t, p in series]
        if len(points) > 1:
            coords = " ".join(f"{x:.4f},{y:.4f}" for x, y in points)
            element(
                svg, "polyline", points=coords, stroke=TEAL, stroke_width=2, fill="none"
            )
        for (tick, value), (x, y) in zip(series, points, strict=True):
            mark = element(
                svg, "g", data_state=state, data_tick=tick, data_probability=value
            )
            element(mark, "title").text = f"{state}, {axis.lower()} {tick}: {value}"
            element(mark, "circle", cx=x, cy=y, r=5, fill=TEAL)
            label(
                mark,
                x,
                y + 19 if value > 0.5 else y - 10,
                f"{value:.3f}",
                anchor="middle",
                size=12,
            )
    return svg
