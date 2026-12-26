# How the viewer consumes GNN results

The viewer reads exported model results. Its inputs include routing topologies,
execution receipts, coordinator traces and disclosed belief series. It has no
runtime dependency on a GNN parser. Each retained receipt records the upstream
reader used by its producer. For example, `core_revision` in the
[controlled action 1 fixture](../examples/native-controlled-action-1.json)
records the historical pre-rewrite GNN commit
`574a43ed25670d52e1e6c0a8418ab25cb2f47041`. That commit has the same tree as
the current [GNN v6.0.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4)
tag commit `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`; the retained receipt
keeps the historical identifier.

From this checkout, run the tests and render the two observations offline with
Python 3.14 or 3.15.

```sh
./run.sh
PYTHONPATH=src "$(uv python find 3.14)" -m gnn_viz beliefs examples/native-controlled-action-1.json --out build/controlled
```

The report shows the action between the observations. Compare the CSV state
probabilities with the posteriors in the receipt. The tests exercise the output
figures, data tables and checksums. [Fixture provenance](../examples/README.md)
and [verification guide](../docs/verification.md)
