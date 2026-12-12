"""Rebuild the manuscript's SVGs and report manifests from their source exports."""

import argparse
import tempfile
from pathlib import Path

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
    with tempfile.TemporaryDirectory() as tmp:
        for kind, source, figure, manifest in cases:
            report = Path(tmp) / Path(source).stem
            render(kind, ROOT / "examples" / source, report)
            paper = ROOT / "docs/manuscript"
            for generated, retained in [
                (report / "figure.svg", paper / "figures" / figure),
                (report / "manifest.json", paper / manifest),
            ]:
                data = generated.read_bytes()
                if args.write:
                    retained.write_bytes(data)
                elif retained.read_bytes() != data:
                    raise SystemExit(f"stale paper artifact: {retained.name}")


if __name__ == "__main__":
    main()
