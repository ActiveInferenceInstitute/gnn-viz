# Generate and read an offline report

The [installation example](../README.md) renders the topology, trace and belief fixtures. Each invocation requires a new output directory. Validation errors exit with status 2 and leave the requested directory unpublished. A successful command prints its manifest as JSON on standard output.

For a new coordinator run, export the payload-free trace after a verified replay. With both CLI programs installed, use the same database and identifier used by the coordinator.

```sh
gnn-orchestrate --db runs.sqlite trace beacon-run > beacon-trace.json
gnn-viz trace beacon-trace.json --out reports/beacon-run
```

Use the HTML report for reading and the CSV downloads for analysis. The standalone SVG includes titles and descriptions. The HTML includes each full table with column headings. On narrow viewports the table and figure regions scroll independently and accept keyboard focus. A downloaded report can be viewed from a local file without a server or external fonts. [Input and output formats](formats.md)

To examine selected scientific outputs, choose a labeled belief series. A native execution receipt also supports a single-sample report.

```sh
gnn-viz beliefs examples/beacon-beliefs.json --out reports/beacon-beliefs
gnn-viz beliefs examples/native-pymdp.json --out reports/native-posterior
```

The fixture's [provenance](../examples/README.md) describes exactly which model outputs were selected for the beacon series.
