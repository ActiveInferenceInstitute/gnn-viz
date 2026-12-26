# Generate and read an offline report

The [installation example](../README.md) renders the topology, trace and belief fixtures. Each invocation requires a new output directory. Validation errors exit with status 2 and leave the requested directory unpublished. A successful command prints its manifest as JSON on standard output.

For a new coordinator run, export the payload-free trace after a verified replay. With both CLI programs installed, use the same database and identifier used by the coordinator.

```sh
gnn-orchestrate --db runs.sqlite trace beacon-run > beacon-trace.json
gnn-viz trace beacon-trace.json --out reports/beacon-run
```

Use the HTML report for reading and the CSV downloads for analysis. The standalone SVG includes titles and descriptions. The HTML includes each full table with column headings. On narrow viewports the table and figure regions scroll independently and accept keyboard focus. A downloaded report can be viewed from a local file without a server or external fonts. CSV downloads prefix string cells that begin with `=`, `+`, `-`, `@`, a tab, a carriage return or a line feed with a single apostrophe (`'`) so spreadsheet applications treat them as text; numeric cells, JSON-encoded array cells and the verbatim HTML and SVG text are unchanged. [Input and output formats](formats.md)

To disclose selected beliefs from the same run, name each output port. The coordinator verifies the retained run before it writes the series. Add `--include-inputs` to disclose the validated categorical input indices wherever the selected publisher recorded them. Choose the ports and inputs appropriate for your audience before sharing the export.

```sh
gnn-orchestrate --db runs.sqlite export-beliefs beacon-run \
  --port beacon.belief --port relay.belief --include-inputs > beacon-selected.json
gnn-viz beliefs beacon-selected.json --out reports/beacon-selected
```

Read each publisher's small multiples with the shared tick order and probability scale. Download `beliefs.csv` for the full posterior values and `inputs.csv` for the observation and action indices. The figure labels each sample directly. A separate native report accepts a passed controlled filter or a single-update receipt.

```sh
gnn-viz beliefs examples/beacon-beliefs.json --out reports/beacon-beliefs
gnn-viz beliefs examples/native-pymdp.json --out reports/native-posterior
gnn-viz beliefs examples/native-controlled-action-1.json --out reports/native-controlled
```

The fixture's [provenance](../examples/README.md) describes exactly which model outputs were selected for the beacon series.
