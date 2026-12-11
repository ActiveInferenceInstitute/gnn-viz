# gnn-viz

Render a Generalized Notation Notation routing topology, an exported coordinator trace, or an explicitly disclosed belief trajectory on Linux. Each report includes an offline HTML page, an accessible SVG, CSV tables and a manifest. A browser can open the generated report directly from disk.

```sh
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python .
.venv/bin/gnn-viz topology examples/thermometers.json --out build/thermometers
.venv/bin/gnn-viz trace examples/beacon-trace.json --out build/beacon
.venv/bin/gnn-viz beliefs examples/beacon-beliefs.json --out build/beliefs
```

Open `index.html` in each output directory. The routed beacon fixture contains four recorded deliveries over three logical ticks. A count marks each occupied tick and receiving port. The delivery table retains every contributor and the opaque lineage identifiers supplied by the coordinator.

[Documentation](docs/README.md) · [Methods manuscript](docs/manuscript/README.md) · [Fixture provenance](examples/README.md)
