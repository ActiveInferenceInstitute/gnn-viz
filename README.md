# gnn-viz

Render a Generalized Notation Notation routing topology, an exported coordinator trace, or an explicitly disclosed belief trajectory on Linux. Each report includes an offline HTML page, an accessible SVG, CSV tables and a manifest. The renderer has no runtime dependencies and supports Python 3.14 and 3.15. A browser can open the generated report directly from disk.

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

[Documentation](docs/README.md) · [Methods manuscript](docs/manuscript/README.md) · [Fixture provenance](examples/README.md) · [Citation](CITATION.cff) · [License](LICENSE)
