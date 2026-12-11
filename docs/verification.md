# Reproduce figures and audit the tables

```sh
PYTHON="$(uv python find 3.14)" ./run.sh
PYTHON="$(uv python find 3.15)" ./run.sh
uv build
```

The suite executes all three CLI modes, checks checksums, parses the plotted data and CSV cells, verifies figure and table agreement for the retained experiment, and covers sparse ticks, empty traces, parallel inputs, malformed input, and escaped labels. The report is deterministic for fixed input bytes and generator version. The [fixture notes](../examples/README.md) give the producer commands and distinguish stable semantics from per-run journal identity.

Generate a report into a fresh directory and compare its SVG with the corresponding file in [the manuscript figures](manuscript/figures/). Compare `manifest.json` against the [beacon](manuscript/beacon-manifest.json) or [topology](manuscript/topology-manifest.json) manifest for an independent check.

Use `PYTHONPATH=src python scripts/refresh_figures.py` for an exact comparison of all three manuscript figures and their manifests. The beliefs tests compare plotted state/tick coordinates and CSV values with the selected model outputs and the passed native PyMDP receipt. They cover reordered labels, changed source identity, nonmonotonic ticks, unnormalized mass, failed receipts, and tampered runtime digests.
