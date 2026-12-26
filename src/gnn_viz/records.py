"""Project the supported JSON wire formats onto public, tabular observations."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

NAME = r"[A-Za-z_][A-Za-z_0-9-]*"
ENDPOINT = re.compile(rf"{NAME}\.{NAME}\Z")


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        expect(key not in value, f"duplicate JSON key {key!r}")
        value[key] = item
    return value


def read_document(path):
    raw = Path(path).read_bytes()
    doc = json.loads(raw, object_pairs_hook=unique_object)
    try:
        json.dumps(doc, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("input contains unpaired Unicode surrogate") from None
    expect(isinstance(doc, dict), "input must be a JSON object")
    return raw, doc


def objects(doc, key):
    records = doc.get(key)
    expect(
        isinstance(records, list) and all(isinstance(row, dict) for row in records),
        f"{key} must be an array of objects",
    )
    return records


def string(value, context):
    expect(isinstance(value, str) and value, f"{context} must be a nonempty string")
    return value


def natural(value, context):
    expect(
        type(value) is int and value >= 0, f"{context} must be a nonnegative integer"
    )
    return value


def endpoint(value):
    expect(
        isinstance(value, str) and ENDPOINT.fullmatch(value),
        f"invalid port endpoint {value!r}",
    )
    return value


def string_list(value, context):
    expect(isinstance(value, list), f"{context} must be an array")
    return tuple(string(item, context) for item in value)


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple
    rows: tuple


def topology_tables(doc):
    expect(doc.get("schema") == "gnn-topology/v1", "expected gnn-topology/v1")
    participants, endpoints = {}, {}
    for part in objects(doc, "participants"):
        name = string(part.get("id"), "participant ID")
        expect(
            re.fullmatch(NAME, name) and name not in participants,
            f"invalid or duplicate participant {name!r}",
        )
        ports = part.get("ports")
        expect(isinstance(ports, dict), f"{name} needs a ports object")
        participants[name] = len(ports)
        for key, port in ports.items():
            expect(
                isinstance(port, dict) and port.get("direction") in ("in", "out"),
                f"invalid port direction for {name}.{key}",
            )
            endpoints[endpoint(f"{name}.{key}")] = port["direction"]
    expect(participants, "topology needs participants")
    routes = []
    for ordinal, route in enumerate(objects(doc, "routes")):
        source, target = endpoint(route.get("from")), endpoint(route.get("to"))
        expect(
            endpoints.get(source) == "out" and endpoints.get(target) == "in",
            f"route {ordinal} has an undeclared or reversed port",
        )
        routes.append(
            (
                ordinal,
                source,
                target,
                natural(route.get("delay", 0), "delay"),
                "yes" if "when" in route else "no",
            )
        )
    return (
        Table(
            "routes",
            ("Route", "Source", "Target", "Delay (ticks)", "Conditional"),
            tuple(routes),
        ),
        Table(
            "participants",
            ("Participant", "Ports"),
            tuple(sorted(participants.items())),
        ),
    )


def trace_tables(doc):
    expect(doc.get("schema") == "gnn-run-trace/v1", "expected gnn-run-trace/v1")
    string(doc.get("run_id"), "run_id")
    string(doc.get("state"), "state")
    deliveries, observed = [], set()
    for row in objects(doc, "deliveries"):
        ident = string(row.get("id"), "delivery ID")
        expect(ident not in observed, f"duplicate delivery {ident!r}")
        observed.add(ident)
        primary = endpoint(row.get("source"))
        sources = string_list(row.get("sources", [primary]), "sources")
        expect(
            sources and primary in sources, "delivery sources omit the primary source"
        )
        for value in sources:
            endpoint(value)
        target = endpoint(row.get("target"))
        parents = string_list(row.get("parents"), "parents")
        evidence = string_list(row.get("evidence_ids"), "evidence_ids")
        deliveries.append(
            (
                natural(row.get("tick"), "tick"),
                target,
                ident,
                sources,
                parents,
                evidence,
            )
        )
    calls = []
    for row in objects(doc, "calls"):
        calls.append(
            (
                natural(row.get("tick"), "tick"),
                *(
                    string(row.get(k), k)
                    for k in ("participant", "id", "role", "state")
                ),
            )
        )
    events = []
    for row in objects(doc, "events"):
        events.append(
            (
                natural(row.get("seq"), "event sequence"),
                string(row.get("kind"), "event kind"),
            )
        )
    expect(len({c[2] for c in calls}) == len(calls), "duplicate call ID")
    expect(len({e[0] for e in events}) == len(events), "duplicate event sequence")
    return (
        Table(
            "deliveries",
            ("Tick", "Target", "Delivery", "Sources", "Parents", "Evidence IDs"),
            tuple(sorted(deliveries)),
        ),
        Table(
            "calls",
            ("Tick", "Participant", "Call", "Role", "State"),
            tuple(sorted(calls)),
        ),
        Table("events", ("Sequence", "Kind"), tuple(sorted(events))),
    )


def delivery_cells(table):
    """Index exact delivery IDs and source ports by receiving port and tick."""
    cells = defaultdict(list)
    for tick, target, ident, sources, _, _ in table.rows:
        cells[target, tick].append((ident, sources))
    return cells
