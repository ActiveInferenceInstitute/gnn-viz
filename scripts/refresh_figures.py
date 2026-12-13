"""Rebuild the manuscript's SVGs and report manifests from their source exports."""

import argparse
import tempfile
from pathlib import Path

from compare_controlled import comparison
from erasure import artifacts as erasure_artifacts
from information_bounds import artifacts as bound_artifacts
from plates import plates

from gnn_viz.cli import render

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="accept the regenerated figures and manifests",
    )
    args = parser.parse_args()
    cases = (
        (
            "beliefs",
            "beacon-beliefs.json",
            "beacon-beliefs.svg",
            "beliefs-manifest.json",
        ),
        (
            "beliefs",
            "beacon-selected-beliefs.json",
            "beacon-selected-beliefs.svg",
            "selected-beliefs-manifest.json",
        ),
        (
            "beliefs",
            "native-controlled-action-1.json",
            "native-controlled.svg",
            "controlled-beliefs-manifest.json",
        ),
        ("trace", "beacon-trace.json", "beacon-trace.svg", "beacon-manifest.json"),
        ("topology", "thermometers.json", "thermometers.svg", "topology-manifest.json"),
    )
    paper = ROOT / "docs/manuscript"
    artifacts = comparison(
        ROOT / "examples/native-controlled-action-0.json",
        ROOT / "examples/native-controlled-action-1.json",
    )
    artifacts.update(erasure_artifacts())
    artifacts.update(bound_artifacts())
    artifacts.update(plates(ROOT / "examples", artifacts["controlled-pair.csv"]))
    with tempfile.TemporaryDirectory() as tmp:
        for kind, source, figure, manifest in cases:
            report = Path(tmp) / Path(source).stem
            render(kind, ROOT / "examples" / source, report)
            for generated, retained in [
                (report / "figure.svg", paper / "figures" / figure),
                (report / "manifest.json", paper / manifest),
            ]:
                artifacts[str(retained.relative_to(paper))] = generated.read_bytes()
    for name, data in artifacts.items():
        retained = paper / name
        if args.write:
            retained.write_bytes(data)
        elif retained.read_bytes() != data:
            raise SystemExit(f"stale paper artifact: {name}")


if __name__ == "__main__":
    main()
