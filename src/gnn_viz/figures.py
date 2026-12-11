"""Accessible static SVGs derived from the corresponding table rows."""

from collections import Counter
from xml.etree import ElementTree as ET

INK = "#102d3a"
MUTED = "#395b68"
TEAL = "#106756"
PAPER = "#f9faf7"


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
            "aria-labelledby": "title desc",
            "font-family": "sans-serif",
        },
    )
    element(svg, "title", id="title").text = title
    element(svg, "desc", id="desc").text = description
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
    deliveries = tables[0].rows
    count = Counter((row[1], row[0]) for row in deliveries)
    ticks = sorted({r[0] for r in deliveries})
    targets = sorted({r[1] for r in deliveries})
    left = max([150, *(10 * len(target) + 44 for target in targets)])
    step = max([70, *(11 * len(str(tick)) + 28 for tick in ticks)])
    width = max(620, left + step * len(ticks) + 35)
    height = 132 + max(1, len(targets)) * 44
    svg = canvas(
        width,
        height,
        "Recorded deliveries by logical tick",
        "Columns are observed logical ticks, spaced equally. Rows are receiving ports. Each numeral is the number of committed deliveries to that port at that tick. The deliveries table gives their IDs and sources.",
    )
    label(
        svg, 24, 66, "Observed ticks in order · numerals count deliveries", color=MUTED
    )
    if not deliveries:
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
            svg, "path", d=f"M{left} {y} H{width - 24}", stroke="#a8bcb7", fill="none"
        )
    # Draw only observed cells; sparse traces do not allocate a dense matrix.
    columns = {t: i for i, t in enumerate(ticks)}
    rows = {t: i for i, t in enumerate(targets)}
    for (target, tick), value in sorted(count.items()):
        x = left + columns[tick] * step + step // 2
        y = 131 + rows[target] * 44
        badge = max(30, len(str(value)) * 10 + 12)
        mark = element(svg, "g", data_target=target, data_tick=tick)
        element(mark, "title").text = f"{target} at tick {tick}: {value} deliveries."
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


def serialize(svg):
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)
