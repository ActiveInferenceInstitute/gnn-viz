# Offline visual inspection of GNN routes, deliveries and belief trajectories

[Graphical abstracts](../graphical-abstracts.md) · [Abstract](00_abstract.md) · [Question](01_question.md) · [Methods](02_methods.md) · [Results](03_results.md) · [Limitations](04_limitations.md)

[How can equal delivery rates imply opposite choices?](../verification.md#reproduce-a-decision-from-the-reporting-channel) Compare an independent outage with a reporting rule that conceals just one reading.

## Reproduce the illustrated evidence

Check the [source fixtures](../../examples/README.md) and [verification procedure](../verification.md) before rendering. Run `PYTHONPATH=src python3 scripts/refresh_figures.py` with Python 3.14 or 3.15 from the repository root. The script checks the five opening images and the retained report artifacts without contacting a live coordinator or backend.

Each report identifies its inputs and outputs. [Topology](topology-manifest.json) · [Trace](beacon-manifest.json) · [Original beliefs](beliefs-manifest.json) · [Selected beliefs](selected-beliefs-manifest.json) · [Native filter](controlled-beliefs-manifest.json) · [Paired inputs](controlled-pair-manifest.json) · [Paired probabilities](controlled-pair.csv)

## Render the paper

Point `CORE` to [Generalized Notation Notation at bd29707](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/bd2970717996472c6441e9820c46907179e57af1) and `TEMPLATE_ROOT` to [docxology/template at c8f4a97](https://github.com/docxology/template/tree/c8f4a979978f103d7ab4631b6fc8a38dee36a34f). Follow the [native build guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/bd2970717996472c6441e9820c46907179e57af1/docs/development/research_papers.md#native-pdf-and-offline-html) for Pandoc, pandoc-crossref, XeLaTeX, BibTeX, librsvg, Poppler and the locked template environment. Use absolute paths and run from this repository’s root.

```sh
export TEMPLATE_ROOT
export PAPER_PYTHON="$TEMPLATE_ROOT/.venv/bin/python"
export GNN_PAPER_TOOL="$CORE/scripts/research_paper.py"
"$PAPER_PYTHON" "$GNN_PAPER_TOOL" check --repo .
"$PAPER_PYTHON" "$GNN_PAPER_TOOL" build --repo . --out build/paper
```

The source check verifies captioned images and citations. The build creates `paper.pdf`, a self-contained `index.html` and `manifest.json` under `build/paper`. Inspect physical pages 1–5 for the cover and four individual figures in [configuration order](config.yaml). The contents should follow on page 6. Check the body, references and output hashes as well. The template uses static images in the PDF. The HTML embeds scalable SVGs and their descriptions.
