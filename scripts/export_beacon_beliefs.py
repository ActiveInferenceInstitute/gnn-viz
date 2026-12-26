"""Explicit disclosure of the beacon experiment's labeled belief vectors from an operator replay."""

import argparse
import hashlib
import json
from pathlib import Path

from gnn_viz.beliefs import belief_table
from gnn_viz.records import expect, read_document


def derive(workflow_file, replay_file):
    _, workflow = read_document(workflow_file)
    _, replay = read_document(replay_file)
    root = Path(workflow_file).parent.resolve()
    expect(
        replay["integrity"] == "verified" and replay["state"] == "completed",
        "expected a verified, completed beacon replay",
    )
    parts = {p["id"]: p for p in workflow["topology"]["participants"]}
    samples = []
    for call in sorted(replay["calls"], key=lambda c: c["tick"]):
        name = call["participant"]
        expect(
            name in ("beacon", "relay") and call["state"] == "done",
            "unknown beacon fixture call",
        )
        part = parts[name]
        contract = part["ports"]["belief"]
        model = part["model"]
        source = model["source"]
        expect(
            isinstance(source, str) and source,
            "model source must be a nonempty relative path",
        )
        relative = Path(source)
        expect(
            not relative.is_absolute(),
            "model source must be relative to the workflow directory",
        )
        resolved = (root / relative).resolve()
        expect(
            resolved.is_relative_to(root),
            "model source escapes the workflow directory",
        )
        raw = resolved.read_bytes()
        identity = "sha256:" + hashlib.sha256(raw).hexdigest()
        expect(
            identity == model["sha256"] and contract["axes"] == ["state"],
            "beacon fixture model or state axis differs",
        )
        bound = call["spec"]["model"]
        expect(
            bound["source"]["sha256"] == identity,
            "call model differs from workflow binding",
        )
        samples.append(
            {
                "tick": call["tick"],
                "source": name + ".belief",
                "source_sha256": identity,
                "labels": contract["labels"],
                "probabilities": call["outputs"]["belief"],
            }
        )
    result = {
        "schema": "gnn-belief-series/v1",
        "labels": ["quiet", "ringing"],
        "provenance": {
            "run_id": replay["id"],
            "workflow_sha256": "sha256:" + replay["workflow_sha256"],
            "journal_sha256": "sha256:" + replay["journal_sha256"],
        },
        "samples": samples,
    }
    belief_table(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow", type=Path)
    parser.add_argument("replay", type=Path)
    opts = parser.parse_args()
    print(json.dumps(derive(opts.workflow, opts.replay), indent=2))
