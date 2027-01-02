# gnn-viz

**Preprint** · [DOI 10.5281/zenodo.25662399](https://doi.org/10.5281/zenodo.25662399) · [Methods manuscript](docs/manuscript/README.md)

**Cite v2027.1.1** · [All versions](https://doi.org/10.5281/zenodo.25308267) · [Archived v2026.12.16 DOI 10.5281/zenodo.25308268](https://doi.org/10.5281/zenodo.25308268) · [Releases](https://github.com/ActiveInferenceInstitute/gnn-viz/releases)

Render a Generalized Notation Notation routing topology, an exported coordinator trace, or an explicitly disclosed belief trajectory on Linux. Each report includes an offline HTML page, an accessible SVG, CSV tables and a manifest. The renderer has no runtime dependencies and supports Python 3.14 and 3.15. A browser can open the generated report directly from disk.

[How can equal delivery rates imply opposite choices?](docs/verification.md#reproduce-a-decision-from-the-reporting-channel) Compare an independent outage with a reporting rule that conceals just one reading.

## Version 2027.1.1

Calendar version bump aligning `pyproject.toml`, `__version__`, `CITATION.cff`, `uv.lock`, and `.github/calendar-release.json` (`v2027.01.01`). Historical report manifests and archived Zenodo version DOI `10.5281/zenodo.25308268` remain bound to `v2026.12.16`.

## Version 2026.12.16

A report can preserve a delivery count while hiding which observations arrived. The [verification guide](docs/verification.md) compares reporting channels and traces plotted values back to CSV rows and the report manifest. Retain those digests when sharing a rendering. The six regenerated report manifests identify this renderer version. The [earlier manifests](https://github.com/ActiveInferenceInstitute/gnn-viz/tree/8d447a151ebca5ba990b03776df02520d7c14d18/docs/manuscript) share the same input hashes and CSV digests. The beacon, beliefs, selected-beliefs and controlled-beliefs reports changed their `figure.svg` and `index.html` digests in 2026.12.16. The native measurement receipts retain their original execution versions.

## Choose the input that answers your question

| Question | Mode and [checkout fixture](#run-the-examples-from-a-checkout) | What the report can establish |
| --- | --- | --- |
| Which connections are declared? | `topology`, [thermometers](examples/thermometers.json) | Two routes reach a single station port. |
| Which messages arrived? | `trace`, [beacon](examples/beacon-trace.json) | Four deliveries occurred across three ticks. |
| How did the state estimate change? | `beliefs`, [selected outputs](examples/beacon-selected-beliefs.json) | Each series retains the publisher’s state order. |

A trace omits the probability values. Request an explicit belief export
from [gnn-orchestrate](https://github.com/ActiveInferenceInstitute/gnn-orchestrate#inspect-a-retained-run)
to plot them. The [fixture notes](examples/README.md) identify the corresponding runs.

## Install a release

Use Python 3.14 or 3.15 on Linux and an authenticated GitHub CLI with access
to [the repository releases](https://github.com/ActiveInferenceInstitute/gnn-viz/releases).
The commands below select the latest wheel. To reproduce a study, set
`tag` to its published tag before downloading. Keep the tag and the wheel
digest with the result. Checkout examples use files from this repository.

```sh
repo=ActiveInferenceInstitute/gnn-viz
tag="$(gh release view --repo "$repo" --json tagName --jq .tagName)"
downloads="$(mktemp -d)"
gh release download "$tag" --repo "$repo" --pattern 'gnn_viz-*-py3-none-any.whl' --dir "$downloads"
uv tool install --python 3.14 --no-index "$downloads"/gnn_viz-*-py3-none-any.whl
```

## Run the examples from a checkout

```sh
uv sync --locked --python 3.14
reports=$(mktemp -d)
uv run --locked gnn-viz topology examples/thermometers.json --out "$reports/thermometers"
uv run --locked gnn-viz trace examples/beacon-trace.json --out "$reports/beacon"
uv run --locked gnn-viz beliefs examples/beacon-selected-beliefs.json --out "$reports/selected"
uv run --locked gnn-viz beliefs examples/native-pymdp.json --out "$reports/native-pymdp"
# version 1 series
uv run --locked gnn-viz beliefs examples/beacon-beliefs.json --out "$reports/beliefs-v1"
uv run --locked gnn-viz beliefs examples/native-controlled-action-1.json --out "$reports/controlled"
printf 'Open %s/beacon/index.html\n' "$reports"
```

Choose a new output directory for each report. The renderer refuses to
overwrite an existing directory. Compare the beacon's `figure.svg` with
`deliveries.csv`. At tick one, `relay.observation` and `relay.prior`
receive separate messages. The two rows explain why there are more
deliveries than calls. Keep `manifest.json` beside the report.

For verified coordinator runs, export only explicitly selected belief ports. Separate panels retain each publisher's state coordinates, and the input table shows zero-based observation and action indices when disclosed. For native controlled filtering, the action column identifies the transition into each step. [Export walkthrough](docs/usage.md)

[Compare both actions under the same observations](docs/verification.md#compare-the-retained-controlled-trials)

[Documentation](docs/README.md) · [Graphical abstracts](docs/graphical-abstracts.md) · [Methods manuscript](docs/manuscript/README.md) · [Fixture provenance](examples/README.md) · [Citation](CITATION.cff) · [License](LICENSE)

[Contributing](https://github.com/ActiveInferenceInstitute/.github/blob/main/CONTRIBUTING.md) · [Security policy](https://github.com/ActiveInferenceInstitute/.github/blob/main/SECURITY.md)

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
