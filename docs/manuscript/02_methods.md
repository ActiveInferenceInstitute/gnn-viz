# Project versioned records into accessible figures and tables

The topology mode reads the ordered edges of a `gnn-topology/v1` document. A lane connects one declared output port to one declared input port. A text label gives the tick delay and marks the presence of a condition. The participant table also includes participants with no connections. Scientific validation of reducer choice, variable binding and feedback semantics belongs to the router.

The trace mode reads the coordinator's `gnn-run-trace/v1` export. We group deliveries by the pair (receiving port, logical tick) and count the IDs in each group. Columns use the ordered observed tick values. Position supplies a common axis for examining relative order [@cleveland1984]. Printed numerals give exact counts. Calls and journal events occupy separate tables because several deliveries may contribute to one call. All contributors to a reduced delivery appear in its source list.

The CLI emits a self-contained HTML page, an SVG, comma-separated tables and a manifest. The manifest records the SHA-256 of the original input bytes and each output artifact. HTML table headings, a textual figure description and data downloads provide parallel reading paths. Selecting a versioned export allows inspection without opening the coordinator database or invoking simulation code.


A third mode accepts a labeled probability series or a passed native execution receipt. Every sample declares its source model digest and ordered state labels. We reject inconsistent coordinate order, time reversals and probability mass departing from one by more than 1e-8. A small multiple per state uses a common vertical scale, so coordinate identity survives a change in the emitting model. The native receipt contains a single categorical update and supplies positional coordinates. We compare its posterior with the recorded analytic target and recompute its output digest before plotting it.
