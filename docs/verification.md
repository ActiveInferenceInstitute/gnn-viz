# Reproduce figures and audit the tables

```sh
PYTHON="$(uv python find 3.14)" ./run.sh
PYTHON="$(uv python find 3.15)" ./run.sh
uv build
```

The suite runs all three CLI modes, checks checksums, parses the plotted data and CSV cells, and compares figures and tables against retained experiments. It covers sparse ticks, empty traces, parallel inputs, malformed input, and escaped labels. For version 2 it also covers simultaneous publishers with distinct state axes, strict disclosure fields, missing indices, and native action alignment. The report is deterministic for fixed input bytes and generator version. The fixture notes give the producer commands and distinguish stable semantics from per-run journal identity. [Fixture provenance](../examples/README.md)

Generate a report into a fresh directory and compare its SVG with the corresponding file in [the manuscript figures](manuscript/figures/). Compare `manifest.json` against the [beacon](manuscript/beacon-manifest.json) or [topology](manuscript/topology-manifest.json) manifest for an independent check.

Use `PYTHONPATH=src python scripts/refresh_figures.py` for an exact comparison of the manuscript figures and manifests. For browser verification, generate reports with an installed wheel. Open the local HTML with networking disabled on a desktop and a narrow viewport. Check the figure's accessible name, table headers, keyboard focus on overflow regions, and CSV links. Compare exact figures and values against the source record or receipt.
