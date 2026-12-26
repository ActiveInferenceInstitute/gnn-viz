# Offline visual inspection of GNN routes, deliveries and belief trajectories

**Preprint** · [DOI 10.5281/zenodo.25644693](https://doi.org/10.5281/zenodo.25644693)

[Graphical abstracts](../graphical-abstracts.md) · [Abstract](00_abstract.md) · [Question](01_question.md) · [Methods](02_methods.md) · [Results](03_results.md) · [Limitations](04_limitations.md)

[How can equal delivery rates imply opposite choices?](../verification.md#reproduce-a-decision-from-the-reporting-channel) Compare an independent outage with a reporting rule that conceals just one reading.

[Which decisions are robust to an unknown erasure mechanism?](../verification.md#verify-the-attainable-interval) The new calculation finds the first possible tie and both attainable extremes.

## Reproduce the illustrated evidence

Check the [source fixtures](../../examples/README.md) and [verification procedure](../verification.md) before rendering. Run `PYTHONPATH=src "$(uv python find 3.14)" scripts/refresh_figures.py` with Python 3.14 or 3.15 from the repository root. The script checks the five opening images and the retained report artifacts without contacting a live coordinator or backend.

Each report identifies its inputs and outputs. [Topology](topology-manifest.json) · [Trace](beacon-manifest.json) · [Original beliefs](beliefs-manifest.json) · [Selected beliefs](selected-beliefs-manifest.json) · [Native filter](controlled-beliefs-manifest.json) · [Paired inputs](controlled-pair-manifest.json) · [Paired probabilities](controlled-pair.csv)

## Render the paper

Point `CORE` to [Generalized Notation Notation at 2a464a6](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/2a464a6c794cbd923497dcdfbdb3263a9961ea11) and `TEMPLATE_ROOT` to [docxology/template at c8f4a97](https://github.com/docxology/template/tree/c8f4a979978f103d7ab4631b6fc8a38dee36a34f). Follow the [native build guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/2a464a6c794cbd923497dcdfbdb3263a9961ea11/docs/development/research_papers.md#native-pdf-and-offline-html) for Pandoc, pandoc-crossref, XeLaTeX, BibTeX, librsvg, Poppler and the locked template environment. Use absolute paths and run from this repository’s root.

Install the [equation tools](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/2a464a6c794cbd923497dcdfbdb3263a9961ea11/docs/development/research_papers.md#number-the-same-equations-in-both-editions) once using the tested aii-publish revision in the guide. Set `AII_PUBLISH` to its absolute executable path. The builder checks that every labeled display has the same number in both editions. In `manifest.json`, `template.equation_pages` gives physical PDF pages including the cover.

```sh
export AII_PUBLISH="$HOME/gnn-equation-tools/.venv/bin/aii-publish"
export TEMPLATE_ROOT
export PAPER_PYTHON="$TEMPLATE_ROOT/.venv/bin/python"
export GNN_PAPER_TOOL="$CORE/scripts/research_paper.py"
"$PAPER_PYTHON" "$GNN_PAPER_TOOL" check --repo .
"$PAPER_PYTHON" "$GNN_PAPER_TOOL" build --repo . --out build/paper
```

The source check verifies captioned images and citations. The build creates `paper.pdf`, a self-contained `index.html` and `manifest.json` under `build/paper`. Inspect physical pages 1–5 for the cover and four individual figures in [configuration order](config.yaml). The contents should follow on page 6. Check the body, references and output hashes as well. The template uses static images in the PDF. The HTML embeds scalable SVGs and their descriptions.

## Check the public guides and the printed and offline editions together

Use the Institute's [paired guide checker](https://github.com/ActiveInferenceInstitute/.github/blob/d7961a3a59fc532119bb88c8b34da16d69f49fd4/scripts/check_document_links.py)
from a separate checkout of `ActiveInferenceInstitute/.github` at the indicated revision.
Set `STANDARD` to its absolute path. First run the paper commands above from the
committed source. The following commands keep the guide check in the standard's
own environment. The viewer still runs independently.

```sh
set -eu
test "$(git -C "$STANDARD" rev-parse HEAD)" = d7961a3a59fc532119bb88c8b34da16d69f49fd4
uv run --project "$STANDARD" --frozen python "$STANDARD/scripts/check_document_links.py" \
  --repo "$PWD" --commit "$(git rev-parse HEAD)" --stage "$PWD/build/paper" \
  --renderer "research_paper.py build" --paired-guide README.md \
  --paired-guide docs/verification.md --paired-guide docs/manuscript/README.md \
  index.html >build/paper-links.json
"$(uv python find 3.14)" scripts/verify_edition.py build/paper build/paper-links.json
```

A staged page can have zero local paths because every SVG is embedded.
The [edition verifier](../../scripts/verify_edition.py) therefore checks
the staged HTML digest, fragment destinations, nonempty alternative text,
embedded SVG bytes in reading order, both output digests and every declared
input at the same Git commit. It expects this paper's one-line Markdown
figure syntax. It excludes remote link availability and visual review of the
PDF. The [offline tests](../../tests/test_edition.py) exercise missing guide
targets, mixed revisions, broken anchors and changed images.
