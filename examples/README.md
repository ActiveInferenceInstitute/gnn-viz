# Provenance of the topology, trace and belief figures

`thermometers.json` reproduces the Router's two-sensor weighted-mixture example. It declares three participants and two routes. The outdoor source and indoor source both feed the station's belief port. The router example first appeared in commit `cf9adca`.

`beacon-trace.json` is an actual payload-free export from the coordinator's two-model beacon acceptance demonstration. The model sources and records used by that demonstration were read with Generalized Notation Notation v6.0.0 at `574a43ed25670d52e1e6c0a8418ab25cb2f47041`. Use a Python 3.14 or 3.15 environment with matching Router and Orchestrate checkouts installed. From the Orchestrate repository, run the following commands with a new output directory.

```sh
python examples/acceptance/demonstrate.py models --output /tmp/beacon-viz-fresh
gnn-orchestrate --db /tmp/beacon-viz-fresh/runs.sqlite trace beacon-run > /tmp/fresh-trace.json
gnn-viz trace /tmp/fresh-trace.json --out /tmp/beacon-figure-fresh
```

The recorded run has four deliveries at ticks 0, 1, 1 and 2. Three adapter calls complete. A new execution persists new timestamped events and a new journal digest. Re-render the retained fixture to reproduce the exact input and output checksums. Full inputs, outputs and external calls remain in the coordinator's journal.

`beacon-beliefs.json` retains only the actual belief outputs of the three model calls in the same beacon experiment. It includes their declared state order and verified model source digests. Its workflow and journal digests match the recorded payload-free trace export. To deliberately disclose those outputs from a fresh verified run, use the disposable local replay and its original model sources.

```sh
gnn-orchestrate --db /tmp/beacon-viz-fresh/runs.sqlite replay beacon-run > /tmp/beacon-replay.json
PYTHONPATH=src python scripts/export_beacon_beliefs.py /tmp/beacon-viz-fresh/beacon-run.workflow.json /tmp/beacon-replay.json > /tmp/beacon-beliefs.json
gnn-viz beliefs /tmp/beacon-beliefs.json --out /tmp/beacon-beliefs-figure
```

`native-pymdp.json` is the copied passed `two_state_bistable` categorical-state-update receipt from `gnn-execute/evidence/pymdp-two-state-bistable.json`. The recorded runtime is PyMDP 1.0.5 on CPU. SHA-256 of the original bytes is `f59a329c098e72d626d3b95408b77fc4e0abd2ee89ce668349ebbb23e0ea9e8d`. The one-sample visualization preserves positional indices and verifies the producer's posterior/runtime digest. Re-run the producer's verification to check the native worker and its model independently.
