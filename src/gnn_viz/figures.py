"""Accessible static SVGs derived from the corresponding table rows."""

import json
import re
from collections import defaultdict
from unicodedata import category
from xml.etree import ElementTree as ET

from .beliefs import publisher_series
from .records import delivery_cells

INK = "#141414"
MUTED = "#525252"
TEAL = "#2e2e2e"
PAPER = "#fafafa"

# JSON-style escapes make forbidden, whitespace, format and control code points
# visible. Escape literal backslashes too so every displayed identifier is
# reversible.
_XML_DISPLAY_ESCAPE = re.compile(
    r"\\|[^\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]"
)


def _visible_text(value):
    escaped = _XML_DISPLAY_ESCAPE.sub(
        lambda match: json.dumps(match[0])[1:-1], value
    )
    return "".join(
        (
            f"\\u{ord(char):04x}"
            if ord(char) < 0x80
            else json.dumps(char)[1:-1]
        )
        if category(char) in ("Cc", "Cf") or 0x80 <= ord(char) <= 0x9F
        else char
        for char in escaped
    )


def _delivery_id_label(value):
    escaped = _visible_text(value).replace('"', r'\"')
    return f'"{escaped}"'


def element(parent, tag, **attrs):
    return ET.SubElement(
        parent, tag, {key.replace("_", "-"): str(value) for key, value in attrs.items()}
    )


def label(svg, x, y, value, *, size=15, color=INK, anchor="start", weight="normal"):
    element(
        svg,
        "text",
        x=x,
        y=y,
        fill=color,
        font_size=size,
        text_anchor=anchor,
        font_weight=weight,
    ).text = str(value)


def canvas(width, height, title, description):
    svg = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "viewBox": f"0 0 {width} {height}",
            "role": "img",
            "aria-label": title,
            "aria-description": description,
            "font-family": "sans-serif",
        },
    )
    element(svg, "title").text = title
    element(svg, "desc").text = description
    element(svg, "rect", width=width, height=height, fill=PAPER)
    label(svg, 24, 36, title, size=23, weight="bold")
    return svg


def topology_figure(tables):
    routes = tables[0].rows
    # Each edge has a separate lane. Long endpoint identifiers expand the figure.
    left = max([178, *(int(10 * len(row[1])) + 16 for row in routes)])
    right = max([178, *(int(10 * len(row[2])) + 16 for row in routes)])
    width, height = left + right + 220, 108 + max(1, len(routes)) * 48
    svg = canvas(
        width,
        height,
        "Declared port routes",
        "Each row is a directed route. The source and target port names, delay and conditional flag are printed. Isolated participants appear in the participant table.",
    )
    svg.set("style", f"--figure-width:{width}px")
    label(svg, 24, 74, "Output port", color=MUTED, weight="bold")
    label(svg, left + 186, 74, "Input port", color=MUTED, weight="bold")
    if not routes:
        label(svg, 24, 113, "No routes declared.")
    for ordinal, source, target, delay, conditional in routes:
        y = 107 + ordinal * 48
        lane = element(svg, "g", data_route=ordinal)
        element(
            lane, "title"
        ).text = f"Route {ordinal}: {source} to {target}; delay {delay} ticks; conditional {conditional}."
        label(lane, 24, y + 5, source)
        label(lane, left + 186, y + 5, target)
        x1, x2 = left + 20, left + 156
        element(
            lane,
            "path",
            d=f"M{x1} {y} H{x2} l-7 -4 m7 4 l-7 4",
            fill="none",
            stroke=TEAL,
            stroke_width=2,
        )
        label(
            lane,
            (x1 + x2) // 2,
            y - 7,
            f"{delay}t" + (" · conditional" if conditional == "yes" else ""),
            size=12,
            anchor="middle",
            color=MUTED,
        )
    return svg


def trace_figure(tables):
    cells = delivery_cells(tables[0])
    ticks = sorted({tick for _, tick in cells})
    targets = sorted({target for target, _ in cells})
    left = max([150, *(10 * len(target) + 44 for target in targets)])
    step = max([70, *(11 * len(str(tick)) + 28 for tick in ticks)])
    width = max(620, left + step * len(ticks) + 35)
    height = 132 + max(1, len(targets)) * 44
    svg = canvas(
        width,
        height,
        "Recorded deliveries by logical tick",
        "Columns are observed logical ticks, spaced equally. Rows are receiving ports. Each numeral counts committed deliveries to that port at that tick. Mark descriptions and the deliveries table give their IDs and source ports. No probability values are disclosed.",
    )
    svg.set("style", f"--figure-width:{width}px")
    label(
        svg, 24, 66, "Observed ticks in order · numerals count deliveries", color=MUTED
    )
    if not cells:
        label(svg, 24, 126, "No deliveries recorded.")
    for col, tick in enumerate(ticks):
        label(
            svg,
            left + col * step + step // 2,
            100,
            tick,
            anchor="middle",
            weight="bold",
        )
    for index, target in enumerate(targets):
        y = 131 + index * 44
        label(svg, 24, y + 5, target)
        element(
            svg, "path", d=f"M{left} {y} H{width - 24}", stroke="#bababa", fill="none"
        )
    # Draw only observed cells; sparse traces do not allocate a dense matrix.
    columns = {t: i for i, t in enumerate(ticks)}
    rows = {t: i for i, t in enumerate(targets)}
    for (target, tick), deliveries in sorted(cells.items()):
        x = left + columns[tick] * step + step // 2
        y = 131 + rows[target] * 44
        value = len(deliveries)
        badge = max(30, len(str(value)) * 10 + 12)
        mark = element(
            svg,
            "g",
            data_target=target,
            data_tick=tick,
            data_deliveries=json.dumps(deliveries, separators=(",", ":")),
        )
        detail = "; ".join(
            f"{_delivery_id_label(ident)} from {', '.join(sources)}"
            for ident, sources in deliveries
        )
        element(mark, "title").text = (
            f"{target} at tick {tick}: {value} deliveries. {detail}"
        )
        element(
            mark,
            "rect",
            x=x - badge / 2,
            y=y - 14,
            width=badge,
            height=28,
            rx=7,
            fill=TEAL,
        )
        label(mark, x, y + 5, value, anchor="middle", color="#ffffff", weight="bold")
    return svg


def belief_figure(table):
    return _publisher_figure(table, ())


def trajectory_figure(tables):
    beliefs, inputs = tables
    return _publisher_figure(beliefs, inputs.rows)


def _state_lines(panel, state, series, points):
    # A line across a gap would imply values where none were disclosed.
    start = 0
    for end in range(1, len(series) + 1):
        if end < len(series) and series[end][0] == series[end - 1][0] + 1:
            continue
        if end - start > 1:
            coords = " ".join(
                f"{points[i][0]:.4f},{points[i][1]:.4f}" for i in range(start, end)
            )
            element(
                panel,
                "polyline",
                points=coords,
                data_state=state,
                stroke=TEAL,
                stroke_width=2,
                fill="none",
            )
        start = end


def _publisher_figure(beliefs, inputs):
    axis = beliefs.columns[0]
    publishers = publisher_series(beliefs)
    source_labels = {source: _visible_text(source) for source in publishers}
    state_labels = {}
    for _, states in publishers.values():
        for state in states:
            if state not in state_labels:
                state_labels[state] = _visible_text(state)
    contexts = defaultdict(list)
    for tick, source, observation, action in inputs:
        contexts[source].append((tick, observation, action))
    ticks = sorted({row[0] for row in beliefs.rows})
    left = max(152, 10 * max(map(len, state_labels.values())) + 60)
    index_width = max(
        (
            len(str(value))
            for row in inputs
            for value in row[2:]
            if isinstance(value, int)
        ),
        default=1,
    )
    step = max(88, 11 * max(index_width, max(len(str(tick)) for tick in ticks)) + 24)
    width = max(
        620,
        left + step * (len(ticks) + 1),
        max(map(len, source_labels.values())) * 11 + 48,
    )
    top, heading_height = (123, 134) if inputs else (99, 78)
    height = top + sum(
        heading_height + 13 + 114 * len(states) for _, states in publishers.values()
    )
    description = (
        "Each source has its own labeled panel. Equally spaced columns show ordered "
        "indices. Each labeled state lane spans zero to one. Lines join only "
        "consecutive indices for that source. An empty column means the source "
        "has no sample. The beliefs table retains full precision."
    )
    subtitle = f"{axis} order · probability scale from 0 to 1"
    if inputs:
        description += (
            " The input rows show zero-based indices. A dash marks an unavailable "
            "index or the initial native step."
        )
        subtitle += " · input indices start at 0"
    svg = canvas(
        width,
        height,
        "State probabilities and recorded inputs"
        if inputs
        else "Recorded state probabilities",
        description,
    )
    svg.set("style", f"--trajectory-width:{width}px")
    svg.set("data-layout", "trajectory")
    label(svg, 24, 66, subtitle, color=MUTED)
    if inputs:
        label(svg, 24, 89, "—  Input index unavailable or inapplicable", color=MUTED)
    positions = {
        tick: left + (column + 1) * (width - left) / (len(ticks) + 1)
        for column, tick in enumerate(ticks)
    }
    y = top
    for ordinal, (source, (identity, states)) in enumerate(publishers.items()):
        source_label = source_labels[source]
        panel = element(svg, "g", data_source=source_label, data_source_sha256=identity)
        element(panel, "title").text = source_label
        label(panel, 24, y + 17, source_label, weight="bold", size=19)
        for tick, x in positions.items():
            label(panel, x, y + 45, tick, anchor="middle", weight="bold")
        if inputs:
            for lane, (index, heading) in enumerate(
                (("observation", "Observation index"), ("action", "Action index"))
            ):
                center = y + 72 + lane * 28
                label(panel, 24, center + 4, heading, color=MUTED, size=13)
                for tick, observation, action in contexts[source]:
                    value = observation if lane == 0 else action
                    mark = element(
                        panel, "g", data_input=index, data_tick=tick, data_index=value
                    )
                    label(
                        mark,
                        positions[tick],
                        center + 4,
                        value if isinstance(value, int) else "—",
                        anchor="middle",
                        size=13,
                    )
        y += heading_height
        for raw_state, series in states.items():
            state = state_labels[raw_state]
            label(panel, 24, y + 33, state, weight="bold")
            for probability, guide_y in ((1, y), (0, y + 62)):
                label(
                    panel,
                    left - 12,
                    guide_y + 4,
                    probability,
                    anchor="end",
                    color=MUTED,
                    size=12,
                )
                element(
                    panel,
                    "path",
                    d=f"M{left} {guide_y} H{width - 24}",
                    stroke="#7b7b7b",
                    fill="none",
                )
            points = [
                (positions[tick], y + 62 * (1 - probability))
                for tick, probability in series
            ]
            _state_lines(panel, state, series, points)
            for (tick, probability), (x, row_y) in zip(series, points, strict=True):
                mark = element(
                    panel,
                    "g",
                    data_state=state,
                    data_tick=tick,
                    data_probability=probability,
                )
                element(mark, "title").text = (
                    f"{source_label}, {state}, {axis.lower()} {tick}: {probability}"
                )
                if ordinal % 2:
                    element(
                        mark,
                        "path",
                        d=f"M{x} {row_y - 6} l6 6 -6 6 -6 -6 Z",
                        fill=TEAL,
                    )
                else:
                    element(mark, "circle", cx=x, cy=row_y, r=4.5, fill=TEAL)
                label(
                    mark,
                    x,
                    row_y + 18 if probability > 0.5 else row_y - 9,
                    f"{probability:.3f}",
                    anchor="middle",
                    size=12,
                )
            y += 114
        y += 13
    return svg


def serialize(svg):
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)
