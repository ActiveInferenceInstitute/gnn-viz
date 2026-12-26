"""Five print plates from the same records used by the viewer and paired CSV."""

import csv
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from xml.etree import ElementTree as ET

from gnn_viz.beliefs import UNAVAILABLE, coordinated_samples
from gnn_viz.figures import element, label, serialize
from gnn_viz.records import expect, read_document, topology_tables, trace_tables

PAPER, INK, RULE = "#fcfcfc", "#131313", "#bebebe"
VIOLET, RED, BLUE = "#222222", "#626262", "#434343"
GOLD, CORAL, CYAN = "#ffffff", "#949494", "#cccccc"

# Captioned case studies require editorial review if their inputs change.
FIXTURES = {
    "thermometers": "a222fad4775b5a30c5e1344084be1aad8fcedb1ccc832670242857289ec8173f",
    "beacon-trace": "be11f7f703cc220535dd508c9a2d2a8a9fba541e4beda78e601a955dbbd41c4d",
    "beacon-selected-beliefs": "5406b4cc165ec4ca4972a30ce2b1685adc65f39238d2ad18083f26a2406f0dd3",
}


def text(svg, x, y, value, size=24, color=INK, anchor="start", bold=False):
    label(
        svg,
        x,
        y,
        value,
        size=size,
        color=color,
        anchor=anchor,
        weight="bold" if bold else "normal",
    )


def rule(svg, x, y, x2, y2, stroke=RULE, width=2):
    element(svg, "line", x1=x, y1=y, x2=x2, y2=y2, stroke=stroke, stroke_width=width)


def sheet(title, desc, kind, source, *, cover=False):
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "role": "img",
            "font-family": "sans-serif",
            "viewBox": "0 0 900 960",
            "width": "900",
            "height": "960",
        },
    )
    element(root, "title").text = title
    element(root, "desc").text = desc
    element(root, "rect", x=0, y=0, width=900, height=960, fill=INK if cover else PAPER)
    text(root, 44, 57, kind, 20, CYAN if cover else VIOLET, bold=True)
    text(root, 856, 57, source, 20, PAPER if cover else INK, "end")
    rule(root, 44, 83, 856, 83, "#575757" if cover else RULE)
    return root


def cover(deliveries):
    page = sheet(
        "Four deliveries at three ticks",
        "One bright disc per delivery. The middle tick has two receiving ports.",
        "GNN   /   VISUAL INSPECTION",
        "BEACON TRACE",
        cover=True,
    )
    counts = Counter(row[0] for row in deliveries.rows)
    text(page, 450, 177, "Four deliveries, three ticks", 50, PAPER, "middle", True)
    palette = (CYAN, CORAL, GOLD)
    for position, (tick, count) in enumerate(sorted(counts.items())):
        x = 174 + 276 * position
        rule(page, x, 238, x, 771, "#505050")
        text(page, x, 816, f"TICK  {tick}", 23, PAPER, "middle", True)
        for j in range(count):
            y = 505 + 142 * (2 * j - count + 1)
            color = palette[position % len(palette)]
            for r in range(40, 164, 6):
                element(
                    page,
                    "circle",
                    cx=x,
                    cy=y,
                    r=r,
                    stroke=color,
                    fill="none",
                    stroke_width=1.5,
                    stroke_opacity=round(1 - r / 225, 3),
                )
            element(page, "circle", cx=x, cy=y, r=28, fill=color, data_delivery=tick)
    rule(page, 44, 860, 856, 860, "#575757")
    text(page, 450, 917, "One filled disc per recorded delivery", 27, CYAN, "middle")
    return page


def routes(doc):
    page = sheet(
        "Two declared inputs",
        "Indoor labels reverse order before reaching the station.",
        "DECLARATION   /   THERMOMETERS",
        "gnn-topology/v1",
    )
    table, _ = topology_tables(doc)
    ports = {p["id"] + ".belief": p["ports"]["belief"] for p in doc["participants"]}
    target = table.rows[0][2]
    weights = ports[target]["reducer"]["weights"]
    text(page, 44, 157, "Which labels line up?", 45, bold=True)
    text(page, 44, 211, "Two routes enter one port at zero delay.", 26)
    for i, source, _, delay, _ in table.rows:
        y = 308 + i * 235
        text(page, 44, y, source, 28, bold=True)
        text(page, 851, y, f"weight {weights[source]}", 25, VIOLET, "end", True)
        for j, state in enumerate(ports[source]["labels"]):
            end = ports[target]["labels"].index(state)
            y1, y2 = y + 56 + 60 * j, y + 56 + 60 * end
            color = BLUE if state == "cold" else RED
            text(page, 44, y1 + 8, state, 24, color)
            text(page, 850, y2 + 8, state, 24, color, "end")
            element(
                page,
                "path",
                d=f"M 166 {y1} C 420 {y1} 480 {y2} 718 {y2}",
                data_from=source,
                data_to=target,
                data_state=state,
                data_delay=delay,
                fill="none",
                stroke=color,
                stroke_width=6,
            )
            element(page, "circle", cx=166, cy=y1, r=10, fill=color)
            element(page, "path", d=f"M 709 {y2 - 12} l 26 12 -26 12 Z", fill=color)
    rule(page, 44, 728, 856, 728)
    text(page, 44, 788, f"Destination    {target}", 30, VIOLET, bold=True)
    text(page, 44, 845, "The indoor route relabels its coordinates before mixing.", 25)
    text(page, 44, 904, "The weights describe the rule. No delivery is implied.", 25)
    return page


def timeline(deliveries, calls, events):
    page = sheet(
        "Port by tick",
        "The middle tick contains separate observation and prior inputs.",
        "COMMITTED DELIVERIES",
        "gnn-run-trace/v1",
    )
    text(page, 44, 157, "Two inputs, one relay call", 44, bold=True)
    text(page, 44, 213, "Each filled circle marks a delivery to that port.", 26)
    counts = Counter(row[:2] for row in deliveries.rows)
    ticks = sorted({row[0] for row in deliveries.rows})
    for position, tick in enumerate(ticks):
        text(page, 433 + 163 * position, 303, f"Tick {tick}", 25, VIOLET, "middle", True)
    ports = list(dict.fromkeys(row[1] for row in deliveries.rows))
    for i, port in enumerate(ports):
        y = 388 + 105 * i
        text(page, 44, y + 9, port, 26)
        for position, tick in enumerate(ticks):
            x = 433 + 163 * position
            n = counts[tick, port]
            element(
                page,
                "circle",
                cx=x,
                cy=y,
                r=39,
                fill=VIOLET if n else "#e5e5e5",
                data_tick=tick,
                data_port=port,
                data_count=n,
            )
            text(page, x, y + 10, n, 29, PAPER if n else "#505050", "middle", bool(n))
    rule(page, 44, 788, 856, 788)
    for i, (table, name) in enumerate(
        ((deliveries, "deliveries"), (calls, "calls"), (events, "events"))
    ):
        x = 171 + 279 * i
        text(page, x, 865, len(table.rows), 56, VIOLET, "middle", True)
        text(page, x, 914, name, 25, INK, "middle")
    return page


def samples(doc):
    page = sheet(
        "Separate publisher samples",
        "Ringing mass is four fifths, eight ninths and eight ninths.",
        "SELECTED PORTS",
        "gnn-belief-series/v2",
    )
    text(page, 44, 153, "Who reported ringing?", 46, bold=True)
    text(page, 44, 210, "A separate export from another beacon run", 26)
    for index, (tick, port, _, labels, values, observation, _) in enumerate(
        coordinated_samples(doc)
    ):
        y = 303 + 188 * index
        text(page, 44, y, f"Tick {tick}    {port}", 26, bold=True)
        note = (
            "No observation recorded"
            if observation == UNAVAILABLE
            else f"Observation {observation}"
        )
        text(page, 856, y, note, 24, VIOLET, "end")
        x = 45
        for state, value in zip(labels, values, strict=True):
            width = value * 810
            color = BLUE if state == "quiet" else RED
            element(
                page,
                "rect",
                x=x,
                y=y + 27,
                width=width,
                height=81,
                fill=color,
                data_tick=tick,
                data_publisher=port,
                data_label=state,
                data_probability=value,
            )
            fraction = Fraction(value).limit_denominator(100)
            expect(float(fraction) == value, "unrepresentable sample label")
            text(page, x + width / 2, y + 77, fraction, 26, PAPER, "middle", True)
            x += width
    for i, (state, color) in enumerate((("Quiet", BLUE), ("Ringing", RED))):
        element(page, "rect", x=238 + i * 226, y=850, width=33, height=33, fill=color)
        text(page, 289 + i * 226, 876, state, 27, color, bold=True)
    return page


def contrast(csv_bytes):
    page = sheet(
        "State one posterior",
        "Action one minus action zero after the same observations.",
        "RETAINED PYMDP RECEIPTS",
        "Controlled filtering",
    )
    text(page, 44, 154, "Same readings, two actions", 43, bold=True)
    text(page, 44, 214, "Probability of state 1 after each observation", 26)
    targets = []
    for i in range(5):
        x = 213 + 150 * i
        rule(page, x, 296, x, 670)
        text(page, x, 277, f"{i / 4:g}", 21, INK, "middle")
    for row in csv.DictReader(csv_bytes.decode().splitlines()):
        a, step = int(row["Trial action"]), int(row["Step"])
        p = float(row["Probability"])
        color = RED if a else VIOLET
        y = 355 + 194 * a + 86 * step
        if not step:
            text(page, 44, y - 26, f"Action {a}", 25, color, bold=True)
        else:
            targets.append(Fraction(row["Reference"]))
        text(page, 44, y + 8, "Reading " + row["Observation"], 23)
        element(
            page,
            "rect",
            x=213,
            y=y - 24,
            width=600 * p,
            height=48,
            data_step=step,
            data_action=a,
            data_probability=p,
            fill=color,
        )
        text(page, 213 + 600 * p - 15, y + 9, row["Reference"], 25, PAPER, "end", True)
    rule(page, 44, 701, 856, 701)
    difference = targets[1] - targets[0]
    text(
        page,
        450,
        770,
        f"{targets[1]} − {targets[0]} = {difference}",
        44,
        VIOLET,
        "middle",
        True,
    )
    text(
        page,
        450,
        831,
        f"Action 1 exceeds action 0 by {float(difference) * 100:.2f} percentage points.",
        24,
        INK,
        "middle",
    )
    text(
        page,
        450,
        907,
        "Fractions give analytic targets. Lengths use recorded values.",
        23,
        INK,
        "middle",
    )
    return page


def plates(examples, pair_csv):
    inputs = {}
    for key, fingerprint in FIXTURES.items():
        raw, inputs[key] = read_document(examples / f"{key}.json")
        expect(sha256(raw).hexdigest() == fingerprint, f"changed print fixture {key}")
    tables = trace_tables(inputs["beacon-trace"])
    pages = {
        "cover": cover(tables[0]),
        "routes": routes(inputs["thermometers"]),
        "deliveries": timeline(*tables),
        "publishers": samples(inputs["beacon-selected-beliefs"]),
        "contrast": contrast(pair_csv),
    }
    figures = {}
    for name, page in pages.items():
        ET.indent(page)
        figures[f"figures/{name}.svg"] = serialize(page) + b"\n"
    return figures
