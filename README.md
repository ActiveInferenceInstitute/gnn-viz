# gnn-viz

Render a Generalized Notation Notation routing topology, an exported coordinator trace, or an explicitly disclosed belief trajectory on Linux. Each report includes an offline HTML page, an accessible SVG, CSV tables and a manifest. The renderer has no runtime dependencies and supports Python 3.14 and 3.15. A browser can open the generated report directly from disk.

[How can equal delivery rates imply opposite choices?](docs/verification.md#reproduce-a-decision-from-the-reporting-channel) Compare an independent outage with a reporting rule that conceals just one reading.

## Install a release

Use Python 3.14 or 3.15 on Linux and an authenticated GitHub CLI with access
to [the repository releases](https://github.com/ActiveInferenceInstitute/gnn-viz/releases).
These commands select the latest published release. You can set the tag to
any published release listed for the repository. The checkout instructions
below are available before the first release.

```sh
repo=ActiveInferenceInstitute/gnn-viz
tag="$(gh release view --repo "$repo" --json tagName --jq .tagName)"
downloads="$(mktemp -d)"
gh release download "$tag" --repo "$repo" --pattern 'gnn_viz-*-py3-none-any.whl' --dir "$downloads"
uv tool install --python 3.14 --no-index "$downloads"/gnn_viz-*-py3-none-any.whl
```

## Run the examples from a checkout

```sh
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python .
.venv/bin/gnn-viz topology examples/thermometers.json --out build/thermometers
.venv/bin/gnn-viz trace examples/beacon-trace.json --out build/beacon
.venv/bin/gnn-viz beliefs examples/beacon-beliefs.json --out build/beliefs
.venv/bin/gnn-viz beliefs examples/native-controlled-action-1.json --out build/controlled
```

Open `index.html` in each output directory. The routed beacon fixture contains four recorded deliveries over three logical ticks. A count marks each occupied tick and receiving port. The delivery table retains every contributor and the opaque lineage identifiers supplied by the coordinator.

For verified coordinator runs, export only explicitly selected belief ports. Separate panels retain each publisher's state coordinates, and the input table shows zero-based observation and action indices when disclosed. For native controlled filtering, the action column identifies the transition into each step. [Export walkthrough](docs/usage.md)

[Compare both actions under the same observations](docs/verification.md#compare-the-retained-controlled-trials)

[Documentation](docs/README.md) · [Graphical abstracts](docs/graphical-abstracts.md) · [Methods manuscript](docs/manuscript/README.md) · [Fixture provenance](examples/README.md) · [Citation](CITATION.cff) · [License](LICENSE)

[Contributing](https://github.com/ActiveInferenceInstitute/.github/blob/main/CONTRIBUTING.md) · [Security policy](https://github.com/ActiveInferenceInstitute/.github/blob/main/SECURITY.md)

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
