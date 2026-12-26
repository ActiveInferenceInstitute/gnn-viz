# Map versioned records to accessible figures and auditable tables

The topology mode reads the ordered edges of a `gnn-topology/v1` document. A lane connects one declared output port to one declared input port. A text label gives the tick delay and marks the presence of a condition. The participant table also includes participants with no connections. Scientific validation of reducer choice, variable binding and feedback semantics belongs to the router.

In the thermometer declaration, the outdoor source uses the station’s cold, warm order. The indoor source reports warm, cold. The second route declares a relabeling transform. We draw one lane per route in the report and expand each lane into its two label correspondences in the graphical abstract. The receiver declares mixture weights of three for outdoor and one for indoor. These values describe a rule for combining messages. The topology alone supplies no input probabilities.

The trace mode reads the coordinator's `gnn-run-trace/v1` export. We group deliveries by the pair (receiving port, logical tick) and count the IDs in each group. Columns use the ordered observed tick values. Position supplies a common axis for examining relative order [@cleveland1984]. Printed numerals give exact counts. Calls and journal events occupy separate tables because several deliveries may contribute to one call. All contributors to a reduced delivery appear in its source list.

The CLI emits a self-contained HTML page, an SVG, comma-separated tables and a manifest. The manifest records the SHA-256 of the original input bytes and each output artifact. HTML table headings, a textual figure description and data downloads provide parallel reading paths. Selecting a versioned export allows inspection without opening the coordinator database or invoking simulation code.

The belief mode accepts a labeled probability series or a passed native execution receipt. Each version 2 coordinator sample belongs to an explicitly selected publishing port and repeats the model digest and ordered state coordinates. Publishers can report at the same tick. Within each publisher we check the model digest, state order and probability mass within 1e-9 of one. Small multiples share a zero-to-one vertical scale. Separate source panels preserve publisher identity and allow state labels to differ. Aligned input rows give recorded zero-based indices when present. Columns use the ordered observed ticks, and plots label the recorded probability at each point.

The native receipt provides positional state coordinates. A controlled filter supplies the ordered observation indices and one transition action between adjacent posteriors. We display a transition action on the step it enters. We compare recorded posteriors with their analytic targets and recompute the output digest over the posterior sequence and runtime. Execute independently verifies source bytes and the recorded choices.

For the paired comparison we check both retained files against their original SHA-256 digests. We require the same model, source, record, catalog, backend, worker, software revisions and runtime. Both trials must agree on the ordered state labels, observation sequence and initial posterior. The action indices must be 0 and 1 in that order. We plot the recorded probabilities, label the points with the model's analytic fractions and subtract the fractions using rational arithmetic. The CSV preserves the recorded precision. A separate manifest binds both inputs to the CSV and SVG.

## From a logged action to a prospective comparison

A terminal posterior describes one reading. Choosing a measurement requires a prediction over every possible report. We use the same two-state instrument to isolate the contribution of the reporting rule. This is a calculation from the specified model. The two recorded trials supply checks on one column of the calculation.

Let $S$ be the state after the transition, $Y$ the second instrument reading, and $R$ the report. All probabilities here condition on the first reading being zero. The initial posterior assigns state one probability $1/3$. The transition then assigns it $4/15$ after action zero and $19/30$ after action one. The conditional reading probabilities for states zero and one are $(0.6,0.3,0.1)$ and $(0.1,0.2,0.7)$. The predictive probability of reading two is therefore $13/50$ or $12/25$, respectively.

Action zero always reports the reading. After action one a scheduled attempt produces either the reading or a visible erasure symbol. Compare two ways of erasing a fraction $e$ of all readings.

* **Independent loss** erases every reading with probability $e$.
* **Selective loss** erases only reading two, with conditional probability $e/(12/25)$. This rule is feasible for $0 \le e \le 12/25$.

In the language of missing-data analysis [@rubin1976], the first rule ignores the value that is lost and the second depends on it.

We use the predictive expected free energy convention with uniform preferences on the same four report symbols under both actions [@parr2019]. Write $H$ for entropy and $I$ for mutual information. The score in nats is

$$
G(a) = D_{\mathrm{KL}}(p_a(R)\Vert U_4) + H_a(R\mid S)
     = \log 4 - I_a(S;R).
$$ {#eq:reported-expected-free-energy}

Expanding the divergence gives the second equality in [@eq:reported-expected-free-energy]. It uses exact predictive probabilities and no action cost. The scoring alphabet includes the erasure symbol even for the reliable instrument. Giving each action a separately normalized preference over only its reachable symbols would change the comparison.
