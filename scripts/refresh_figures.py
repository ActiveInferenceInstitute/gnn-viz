"""Rebuild the manuscript's SVGs and report manifests from their source exports."""

import argparse
import os
import tempfile
from pathlib import Path

if __package__:
    from .compare_controlled import comparison
    from .erasure import artifacts as erasure_artifacts
    from .information_bounds import artifacts as bound_artifacts
    from .plates import plates
else:
    from compare_controlled import comparison
    from erasure import artifacts as erasure_artifacts
    from information_bounds import artifacts as bound_artifacts
    from plates import plates

from gnn_viz.cli import render

ROOT = Path(__file__).resolve().parents[1]


def write_artifacts(paper, artifacts):
    """Stage every artifact first, then replace targets with rollback on failure."""
    paper = Path(paper)
    targets = {name: paper / name for name in artifacts}
    backups = {
        name: target.read_bytes()
        for name, target in targets.items()
        if target.exists()
    }
    for target in targets.values():
        target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=paper, prefix=".refresh-") as staging:
        staged = []
        for name, data in artifacts.items():
            path = Path(staging) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            staged.append((name, path))
        replaced = []
        try:
            for name, path in staged:
                os.replace(path, targets[name])
                replaced.append(name)
        except BaseException:
            for name in replaced:
                if name in backups:
                    targets[name].write_bytes(backups[name])
                else:
                    targets[name].unlink(missing_ok=True)
            raise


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
    if args.write:
        write_artifacts(paper, artifacts)
        return
    for name, data in artifacts.items():
        retained = paper / name
        if retained.read_bytes() != data:
            raise SystemExit(f"stale paper artifact: {name}")


if __name__ == "__main__":
    main()
