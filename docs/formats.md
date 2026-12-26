# Interpret a route declaration and an observed run

**Topology.** The source is a `gnn-topology/v1` document. One lane corresponds to one element of `routes` in declaration order. The arrow joins exact output and input port names. The printed delay uses logical ticks and the conditional label marks an edge with a `when` predicate. An isolated participant still appears in the participant table. The viewer checks endpoint names, references, directions and delays needed for the diagram. Use `gnn-router validate` to qualify model bindings, reducer algebra and feedback bounds.

**Trace.** The source is a `gnn-run-trace/v1` document. Each SVG mark counts committed deliveries to a receiving port at one observed logical tick. The columns show ordered observed ticks with equal spacing. Gaps in tick numbers can therefore be wide or narrow in run time without altering the column spacing. Each delivery occupies one row in the CSV even if its reducer combines multiple parents. Its Sources, Parents and Evidence IDs columns use JSON arrays within CSV cells. The operator and journal provide the underlying evidence.

**Calls and events.** The calls table reports call ID, receiving participant, declared role, tick and state. The events table preserves sequence and kind. Event sequence describes journal order. The visualization filters extra fields and omits payloads, adapter arguments, credentials and prompts. Run IDs and participant names can still identify a particular experiment.

**Manifest.** `gnn-visual-report/v1` records the SHA-256 digest of the exact input bytes, input schema, generator version, row counts and digest of every other output. A formatting-only edit changes the input digest. The coordinator owns journal verification. This manifest identifies the precise export consumed by the viewer.

**CSV safety.** CSV tables prefix any string cell beginning with `=`, `+`, `-`, `@`, tab, carriage return or line feed with a single apostrophe (`'`), so spreadsheet applications evaluate it as text. Numeric cells and JSON-encoded array cells keep their existing encoding. The HTML tables and SVG retain the verbatim identifier or label.

**Beliefs.** A `gnn-belief-series/v1` supplies a named state axis, provenance and strictly increasing samples. Each sample repeats its ordered labels and binds its source port to a model digest. The viewer requires finite probabilities in [0, 1] with total mass within 1e-8 of one. It rejects reordered labels and conflicting digests for a repeated source. The figure plots one panel per publisher, with one lane per state in the declared order on a shared probability scale. Equal column spacing represents observation order. The table retains full values and emitting source identity. [Belief series JSON Schema](../src/gnn_viz/schemas/belief-series.schema.json)

A `gnn-belief-series/v2` comes from the coordinator's verified export. The `ports` field lists the exact output ports authorized for disclosure, and each listed port has at least one sample. Samples are sorted by tick and source. Publishers can share a tick, and each publisher keeps a stable source digest and its own ordered state coordinates. Positions use the ordered observed ticks, including sparse logical ticks. The run ID, workflow digest and journal digest appear with the report to identify the producer evidence. The offline renderer checks the exported fields and records the input digest. Journal verification belongs to the producer. [Coordinator series JSON Schema](../src/gnn_viz/schemas/coordinated-belief-series.schema.json)

Coordinated v2 samples use the [producer’s probability check](https://github.com/ActiveInferenceInstitute/gnn-orchestrate/blob/9d91ec7d607f40c1850270c58164e8c97e82747f/src/gnn_orchestrate/beliefs.py).
Each number lies in [0, 1]. The absolute difference between the sum and
one must be at most `1e-9`. Independent v1 and native records retain
their existing `1e-8` tolerance. The viewer preserves the input values.
A matching total alone cannot verify the producer or journal.

The optional `observation` and `action` fields carry explicitly disclosed zero-based indices associated with a sample. The figure and the `inputs.csv` table keep these alongside the source and tick. A dash marks an unavailable or inapplicable index. An empty column for a publisher means the export has no sample there. The CSV uses `Not recorded` for omitted indices and preserves a recorded zero.

A passed `gnn-execution-receipt/v1` for a categorical state update supplies one required nonnegative integer `observation` index and one native posterior. The viewer checks its output digest and analytic target. It uses positional state names such as `state[0]` because the receipt supplies no labeled axis. The disclosed observation index labels the single sample in the CSV table, HTML and SVG. A `gnn-run-trace/v1` can be opened only in trace mode.

A passed `gnn-execution-receipt/v2` for `categorical-controlled-filter` requires a nonempty `model_id` and supplies one observation and posterior at every step. The action entering step `t` appears on that step. The first step is marked `No transition`. Verify the source and recorded choices with `gnn-execute verify`. The receipt output digest binds the posterior sequence and the native runtime. The Viz manifest hashes the complete receipt bytes used by the report.
