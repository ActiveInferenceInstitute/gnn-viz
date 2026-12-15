# Working on the viewer

Start with the [input guide](README.md#choose-the-input-that-answers-your-question)
and [format reference](docs/formats.md). A topology describes declared
routes. A trace records deliveries. A belief series discloses selected
probabilities. Keep those evidence boundaries visible in every report.

## Qualify changes locally

Use the [local verification suite](docs/verification.md) on the exact
candidate commit before merging ordinary changes. Run from the Linux checkout
root with both supported interpreters. The comparison script reads the
existing manuscript figures by default.

```sh
PYTHON="$(uv python find 3.14)" ./run.sh
PYTHON="$(uv python find 3.15)" ./run.sh
PYTHONPATH=src "$(uv python find 3.14)" scripts/refresh_figures.py
```

- Render a fresh [beacon report](README.md#run-the-examples-from-a-checkout).
  Compare each mark with the source tick, port and CSV row. Open the HTML
  offline and check table headers, keyboard access, narrow viewports and SVG
  descriptions. Preserve text or shape cues alongside color.
- Keep the renderer independent of live services, private imports,
  JavaScript and host-specific fonts. Test numeric assertions across
  inputs, CSV tables and SVG marks together. Use explicit versions for
  wire changes and retain rejection tests for malformed data.
- Check [fixture provenance](examples/README.md) and the
  [reader boundary](.github/GNN.md) before replacing inputs. Review
  differences before regenerating figures with `--write`. A regenerated
  chart alone cannot establish a new inference result.

## Read the Institute readiness results

The viewer builds static reports. A rendering check can establish correspondence to the disclosed data while leaving the upstream inference unverified.

The [readiness manifest](.aii/readiness.json) declares the Python library
tier because the package does not operate a persistent HTTP service.
Its baseline identifies the default commit examined before adoption.
Keep the local commands above as the project checks. Record the candidate
commit, interpreter, command, exit status, executed tests and skips together.
A missing hosted check stays missing in the Institute report. The manifest
grants no waivers and publishes no status.
