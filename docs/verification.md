# Reproduce figures and audit the tables

Qualify ordinary pull requests locally. Include the candidate commit SHA,
Python versions and command results in the pull request. From the Linux
checkout root, run both suites.

```sh
PYTHON="$(uv python find 3.14)" ./run.sh
PYTHON="$(uv python find 3.15)" ./run.sh
```

For release package validation, build the wheel and source distribution with
`uv build`.

The suite runs all three CLI modes, checks checksums, parses the plotted data and CSV cells, and compares figures and tables against retained experiments. It covers sparse ticks, empty traces, parallel inputs, malformed input, and escaped labels. For version 2 it also covers simultaneous publishers with distinct state axes, strict disclosure fields, missing indices, and native action alignment. The report is deterministic for fixed input bytes and generator version. The fixture notes give the producer commands and distinguish stable semantics from per-run journal identity. [Fixture provenance](../examples/README.md)

Generate a report into a fresh directory and compare its SVG with the corresponding file in [the manuscript figures](manuscript/figures/). Compare `manifest.json` against the [beacon](manuscript/beacon-manifest.json) or [topology](manuscript/topology-manifest.json) manifest for an independent check.

Use `PYTHONPATH=src "$(uv python find 3.14)" scripts/refresh_figures.py` for an exact comparison of the manuscript figures and manifests. For browser verification, generate reports with an installed wheel. Open the local HTML with networking disabled on a desktop and a narrow viewport. Check the figure's accessible name, table headers, keyboard focus on overflow regions, and CSV links. Compare exact figures and values against the source record or receipt.

## Compare the retained controlled trials

Run `PYTHONPATH=src "$(uv python find 3.14)" scripts/refresh_figures.py` from the checkout to check the [paired figure](manuscript/figures/controlled-pair.svg), [CSV](manuscript/controlled-pair.csv) and [two-input manifest](manuscript/controlled-pair-manifest.json). The [comparison](../scripts/compare_controlled.py) is specific to the two retained files. It checks their identities and common inputs before drawing either panel. Use `--write` only to regenerate the manuscript artifacts after reviewing an intentional change.

The [model calculation](https://github.com/ActiveInferenceInstitute/gnn-models/blob/e69469592aac07fbae28b3168564b925dc3a0e54/docs/manuscript/03_results.md) gives the rational targets. The plotted points use the recorded floating-point values. Regenerating this comparison requires no native execution.

## Audit the print figures

The [illustrated guide](graphical-abstracts.md) maps each printed claim to a fixture and names the two distinct beacon runs. Use the [template build](manuscript/README.md#render-the-paper) after the figure and test checks. The report generator still runs independently of the manuscript tools.

## Reproduce a decision from the reporting channel

The [controlled instrument](https://github.com/ActiveInferenceInstitute/gnn-models/blob/e69469592aac07fbae28b3168564b925dc3a0e54/src/gnn_models/data/controlled/controlled_observation.gnn.md)
defines the likelihood, transition tensor and initial state probabilities used in
[the calculation](../scripts/erasure.py). The likelihood and transition entries are
integer tenths. The transition axes are next state, previous state and control. Verify
the source hash against [the manifest](manuscript/erasure-manifest.json) and both
retained receipts before changing the numbers.

Run `PYTHONPATH=src "$(uv python find 3.14)" scripts/refresh_figures.py` and
`PYTHONPATH=src "$(uv python find 3.14)" -m unittest discover -s tests -p test_erasure.py`.
The first checks all manuscript artifacts. The second recomputes the expected
posterior divergence for every point and checks the [49 data rows](manuscript/erasure.csv)
and all 147 plotted coordinates in the [figure](manuscript/figures/erasure.svg).
The erasure column is a probability, written as the exact rational the model uses
(`1/100`, `1/4`) because the plotted values are exact hundredths; the same axis in
`bounds.csv` is written as a decimal. The other columns are mutual information
in nats. The fixed column refers to action zero. The independent and selective
columns refer to action one. A recorded erasure represents a scheduled attempt.
An absent row in a coordinator export does not supply this evidence.

### Verify the attainable interval

The [calculation](../scripts/information_bounds.py) generates a [49-row table](manuscript/bounds.csv), its [figure](manuscript/figures/bounds.svg) and a [manifest](manuscript/bounds-manifest.json) from the same observation law. Each row keeps the loss probability fixed. The other three columns give the smallest and largest information attainable under action one and the reliable reference under action zero, all in nats.

Run `PYTHONPATH=src "$(uv python find 3.14)" -m unittest discover -s tests -p test_information_bounds.py`. The [independent check](../tests/test_information_bounds.py) evaluates the KL divergence from each posterior to the optimizing mixture. For any other mixture, its information equals the weighted sum of those divergences minus the divergence from its own mean to the optimizing mean. Both extremes attain the same maximum divergence. The tests reconstruct each minimizing and maximizing instrument, verify its probability budget, check the first tie and compare all 147 chart coordinates with the table.
