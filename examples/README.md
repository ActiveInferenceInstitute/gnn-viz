# Provenance of the topology, trace and belief figures

`thermometers.json` reproduces the Router's two-sensor weighted-mixture example. It declares three participants and two routes. The outdoor source and indoor source both feed the station's belief port. The router example first appeared in commit `cf9adca`.

`beacon-trace.json` is an actual payload-free export from the coordinator's two-model beacon acceptance demonstration. The model sources and records used by that demonstration were read with Generalized Notation Notation v6.0.0 at `574a43ed25670d52e1e6c0a8418ab25cb2f47041`. Use a Python 3.14 or 3.15 environment with matching Router, Orchestrate and Viz installations. From the Orchestrate repository, run the following commands with a new output directory.

```sh
sample=$(mktemp -d)
python examples/acceptance/demonstrate.py models --output "$sample/run"
gnn-orchestrate --db "$sample/run/runs.sqlite" trace beacon-run > "$sample/trace.json"
gnn-viz trace "$sample/trace.json" --out "$sample/report"
```

Keep the same shell when changing checkouts. The variable `sample` points to your retained run and exports.

The recorded run has four deliveries at ticks 0, 1, 1 and 2. Three adapter calls complete. A new execution persists new timestamped events and a new journal digest. Re-render the retained fixture to reproduce the exact input and output checksums. Full inputs, outputs and external calls remain in the coordinator's journal.

`beacon-beliefs.json` retains only the actual belief outputs of the three model calls in the same beacon experiment. It includes their declared state order and verified model source digests. Its workflow and journal digests match the recorded payload-free trace export. To disclose those outputs, switch to the `gnn-viz` checkout in the same shell. Use the local replay and its original model sources. Keep the replay private.

```sh
gnn-orchestrate --db "$sample/run/runs.sqlite" replay beacon-run > "$sample/beacon-replay.json"
PYTHONPATH=src python scripts/export_beacon_beliefs.py "$sample/run/beacon-run.workflow.json" "$sample/beacon-replay.json" > "$sample/beacon-beliefs.json"
gnn-viz beliefs "$sample/beacon-beliefs.json" --out "$sample/beacon-beliefs-figure"
```

`native-pymdp.json` is the copied passed `two_state_bistable` categorical-state-update receipt from `gnn-execute/evidence/pymdp-two-state-bistable.json`. The recorded runtime is PyMDP 1.0.5 on CPU. SHA-256 of the original bytes is `f59a329c098e72d626d3b95408b77fc4e0abd2ee89ce668349ebbb23e0ea9e8d`. The one-sample visualization preserves positional indices and verifies the producer's posterior/runtime digest. Re-run the producer's verification to check the native worker and its model independently.

`beacon-selected-beliefs.json` is a version 2 export from a fresh coordinator acceptance run. It contains two explicitly disclosed output ports and the categorical observation indices supplied through `--include-inputs`. The third sample has no recorded observation input. The producer command yields a new journal digest on each fresh run. The SHA-256 digest of the retained export is `5406b4cc165ec4ca4972a30ce2b1685adc65f39238d2ad18083f26a2406f0dd3`.

```sh
gnn-orchestrate --db "$sample/run/runs.sqlite" export-beliefs beacon-run \
  --port beacon.belief --port relay.belief --include-inputs > "$sample/beacon-selected.json"
gnn-viz beliefs "$sample/beacon-selected.json" --out "$sample/beacon-selected-figure"
```

`native-controlled-action-0.json` and `native-controlled-action-1.json` are byte-for-byte copies of the Execute 2026.12.12 `pymdp-controlled-action-0.json` and `pymdp-controlled-action-1.json` receipts. Both use the catalog-bound `controlled_observation` model and PyMDP 1.0.5 on CPU. They use the same observation sequence `[0, 2]` with different transition actions. Their SHA-256 file digests are `aa642b684b3b99805bc6f9c01ff9ffb3e7dc7fbb7dbc05b97f8532a8d55ee180` and `dc87668b1c214cd787f86d899d33cc0470a6ff78747b8506d610d2d67abd429b`, respectively. Execute's local verification checks each receipt against the source model and recorded choices. [Producer evidence](https://github.com/ActiveInferenceInstitute/gnn-execute/tree/main/evidence)
