"""Read only explicitly disclosed state probabilities and preserve coordinate identity."""

import hashlib
import json
import math
import re

from .records import Table, endpoint, expect, natural, objects, string, string_list

COORDINATED = "gnn-belief-series/v2"
CONTROLLED = "gnn-execution-receipt/v2"
UNAVAILABLE = "Not recorded"
INITIAL = "No transition"


def sha(value):
    expect(
        isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value),
        "expected sha256:<64 lowercase hex digits>",
    )
    return value


def vector(values, count, *, tolerance=1e-8):
    expect(
        isinstance(values, list) and len(values) == count and count > 0,
        "belief vector differs from the state coordinates",
    )
    expect(
        all(type(x) in (int, float) and 0 <= x <= 1 for x in values),
        "state probabilities must be finite values in [0, 1]",
    )
    expect(abs(math.fsum(values) - 1) <= tolerance, "state probabilities must sum to one")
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
    observation = natural(doc.get("observation"), "observation")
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
        (observation, f"state[{i}]", value, model, identity)
        for i, value in enumerate(values)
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


def coordinated_samples(doc):
    expect(
        set(doc) == {"schema", "ports", "provenance", "samples"},
        "coordinated series requires only schema, ports, provenance and samples",
    )
    ports = tuple(endpoint(value) for value in string_list(doc["ports"], "ports"))
    disclosed = set(ports)
    expect(
        ports and ports == tuple(sorted(disclosed)), "ports must be unique and sorted"
    )
    lineage = doc["provenance"]
    expect(
        isinstance(lineage, dict)
        and set(lineage) == {"run_id", "journal_sha256", "workflow_sha256"},
        "coordinated series requires run, journal and workflow provenance",
    )
    string(lineage["run_id"], "provenance.run_id")
    sha(lineage["journal_sha256"])
    sha(lineage["workflow_sha256"])
    required = {"tick", "source", "source_sha256", "labels", "probabilities"}
    allowed = required | {"observation", "action"}
    identities = {}
    samples = []
    previous = (-1, "")
    for sample in objects(doc, "samples"):
        expect(
            required <= sample.keys() <= allowed, "unexpected coordinated sample fields"
        )
        tick = natural(sample["tick"], "tick")
        source = endpoint(sample["source"])
        expect(source in disclosed, "sample source is outside the disclosed ports")
        expect(
            (tick, source) > previous,
            "samples must have unique, sorted tick/source pairs",
        )
        previous = (tick, source)
        identity = sha(sample["source_sha256"])
        labels = string_list(sample["labels"], "sample labels")
        expect(
            labels and len(set(labels)) == len(labels),
            "sample labels must be unique and nonempty",
        )
        expect(
            identities.setdefault(source, (identity, labels)) == (identity, labels),
            "source model identity or state coordinates changed within a port",
        )
        # Retain the exporter’s tighter bound for coordinated trajectories.
        probabilities = vector(sample["probabilities"], len(labels), tolerance=1e-9)
        observation, action = (
            natural(sample[key], key) if key in sample else UNAVAILABLE
            for key in ("observation", "action")
        )
        samples.append(
            (tick, source, identity, labels, probabilities, observation, action)
        )
    expect(identities.keys() == disclosed, "each disclosed port requires a sample")
    return samples


def controlled_samples(doc):
    expect(
        doc.get("status") == "passed"
        and doc.get("operation") == "categorical-controlled-filter",
        "controlled receipt must record a passed categorical-controlled-filter",
    )
    source = string(doc.get("model_id"), "model_id")
    identity = sha(doc.get("source_sha256"))
    sha(doc.get("record_sha256"))
    if "catalog_sha256" in doc:
        sha(doc["catalog_sha256"])
    labels = string_list(doc.get("state_labels"), "state labels")
    expect(
        labels and len(set(labels)) == len(labels),
        "state labels must be unique and nonempty",
    )
    observations, actions, posteriors, expected = (
        doc.get(key)
        for key in ("observations", "actions", "posteriors", "expected_posteriors")
    )
    expect(
        all(
            isinstance(value, list)
            for value in (observations, actions, posteriors, expected)
        )
        and len(observations) == len(posteriors) == len(expected) == len(actions) + 1,
        "controlled receipt needs one posterior per observation and one action per transition",
    )
    runtime = doc.get("runtime")
    expect(
        isinstance(runtime, dict) and runtime,
        "native receipt requires runtime identity",
    )
    encoded = json.dumps(
        {"posteriors": posteriors, "runtime": runtime},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()
    expect(
        sha(doc.get("output_sha256"))
        == "sha256:" + hashlib.sha256(encoded).hexdigest(),
        "native output digest mismatch",
    )
    samples = []
    for step, (posterior, target) in enumerate(zip(posteriors, expected, strict=True)):
        values = vector(posterior, len(labels))
        target = vector(target, len(labels))
        expect(
            max(abs(a - b) for a, b in zip(values, target, strict=True)) <= 1e-8,
            "native posterior differs from its analytic target",
        )
        observation = natural(observations[step], "observation")
        action = natural(actions[step - 1], "action") if step else INITIAL
        samples.append((step, source, identity, labels, values, observation, action))
    return samples


def trajectory_tables(doc):
    coordinated = doc["schema"] == COORDINATED
    samples = coordinated_samples(doc) if coordinated else controlled_samples(doc)
    axis = "Tick" if coordinated else "Step"
    return (
        Table(
            "beliefs",
            (axis, "State", "Probability", "Source", "Model SHA-256"),
            tuple(
                (tick, state, probability, source, identity)
                for tick, source, identity, labels, probabilities, _, _ in samples
                for state, probability in zip(labels, probabilities, strict=True)
            ),
        ),
        Table(
            "inputs",
            (axis, "Source", "Observation index", "Action index"),
            tuple(
                (tick, source, observation, action)
                for tick, source, _, _, _, observation, action in samples
            ),
        ),
    )


def publisher_series(table):
    """Group state lanes by publisher, keeping each port's bound model digest."""
    publishers = {}
    for tick, state, probability, source, identity in table.rows:
        if source not in publishers:
            publishers[source] = (identity, {})
        states = publishers[source][1]
        if state not in states:
            states[state] = []
        states[state].append((tick, probability))
    return publishers
