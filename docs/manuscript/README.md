# Offline visual inspection of GNN routes, deliveries and belief trajectories

Read the [abstract](00_abstract.md), [research question](01_question.md), [visual encoding](02_methods.md), [measurements](03_results.md) and [limitations](04_limitations.md). The [fixture provenance](../../examples/README.md) and [verification guide](../verification.md) describe how to regenerate the data and the three figures.

Set `CORE` to the core GNN checkout containing the Linux paper tools. Run from this repository's root.

```sh
python "$CORE/scripts/research_paper.py" check --repo .
python "$CORE/scripts/research_paper.py" build --repo . --out build/paper
```

The paper build emits PDF, offline HTML and a digest manifest. The repository retains the [beacon report manifest](beacon-manifest.json) and [topology report manifest](topology-manifest.json) separately from the rendering metadata.
