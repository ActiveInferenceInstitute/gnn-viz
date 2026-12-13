# Reproduce figures and audit the tables

```sh
PYTHON="$(uv python find 3.14)" ./run.sh
PYTHON="$(uv python find 3.15)" ./run.sh
uv build
```

The suite runs all three CLI modes, checks checksums, parses the plotted data and CSV cells, and compares figures and tables against retained experiments. It covers sparse ticks, empty traces, parallel inputs, malformed input, and escaped labels. For version 2 it also covers simultaneous publishers with distinct state axes, strict disclosure fields, missing indices, and native action alignment. The report is deterministic for fixed input bytes and generator version. The fixture notes give the producer commands and distinguish stable semantics from per-run journal identity. [Fixture provenance](../examples/README.md)

Generate a report into a fresh directory and compare its SVG with the corresponding file in [the manuscript figures](manuscript/figures/). Compare `manifest.json` against the [beacon](manuscript/beacon-manifest.json) or [topology](manuscript/topology-manifest.json) manifest for an independent check.

Use `PYTHONPATH=src python scripts/refresh_figures.py` for an exact comparison of the manuscript figures and manifests. For browser verification, generate reports with an installed wheel. Open the local HTML with networking disabled on a desktop and a narrow viewport. Check the figure's accessible name, table headers, keyboard focus on overflow regions, and CSV links. Compare exact figures and values against the source record or receipt.

## Compare the retained controlled trials

Run `PYTHONPATH=src python scripts/refresh_figures.py` from the checkout to check the [paired figure](manuscript/figures/controlled-pair.svg), [CSV](manuscript/controlled-pair.csv) and [two-input manifest](manuscript/controlled-pair-manifest.json). The [comparison](../scripts/compare_controlled.py) is specific to the two retained files. It checks their identities and common inputs before drawing either panel. Use `--write` only to regenerate the manuscript artifacts after reviewing an intentional change.

The [model calculation](https://github.com/ActiveInferenceInstitute/gnn-models/blob/877efa8a54d7505b6e40d314e51fb50545ce92cc/docs/manuscript/03_results.md) gives the rational targets. The plotted points use the recorded floating-point values. Regenerating this comparison requires no native execution.

## Audit the print figures

The [illustrated guide](graphical-abstracts.md) maps each printed claim to a fixture and names the two distinct beacon runs. Use the [template build](manuscript/README.md#render-the-paper) after the figure and test checks. The report generator still runs independently of the manuscript tools.

## Reproduce a decision from the reporting channel

The [controlled instrument](https://github.com/ActiveInferenceInstitute/gnn-models/blob/877efa8a54d7505b6e40d314e51fb50545ce92cc/src/gnn_models/data/controlled/controlled_observation.gnn.md)
defines the likelihood, transition tensor and initial state probabilities used in
[the calculation](../scripts/erasure.py). The likelihood and transition entries are
integer tenths. The transition axes are next state, previous state and control. Verify
the source hash against [the manifest](manuscript/erasure-manifest.json) and both
retained receipts before changing the numbers.

Run `PYTHONPATH=src python3 scripts/refresh_figures.py` and
`PYTHONPATH=src python3 -m unittest discover -s tests -p test_erasure.py`.
The first checks all manuscript artifacts. The second recomputes the expected
posterior divergence for every point and checks the [49 data rows](manuscript/erasure.csv)
and all 147 plotted coordinates in the [figure](manuscript/figures/erasure.svg).
The erasure column is a probability. The other columns are mutual information
in nats. The fixed column refers to action zero. The independent and selective
columns refer to action one. A recorded erasure represents a scheduled attempt.
An absent row in a coordinator export does not supply this evidence.
