# Declared paths, recorded deliveries and changes in state probability

The thermometer declaration has three participants and two edges. Both connect a sensor's belief output to the station's belief input, with zero delay and no condition. The diagram records two possible incoming paths. Whether a batch results in a delivery, and what its reduced value is, depends on the messages and the receiving port contract.

![Two declared output ports feed the station's belief port at zero delay. Each lane represents one route in declaration order.](figures/thermometers.svg)

The beacon run contains four committed deliveries. At tick zero the beacon receives its observation. At tick one the relay receives an observation and a prior through separate ports. At tick two the beacon receives the returning prior. Thus the per-tick counts are one, two and one. The coordinator records three completed adapter calls and thirteen events. Grouping by calls instead of receiving ports would hide the two different inputs assembled for the relay.

![Committed deliveries in the two-model beacon fixture. Each printed one denotes one delivery to the indicated port and tick. Two distinct relay inputs occur at tick one.](figures/beacon-trace.svg)

Automated comparisons reconstruct these counts from the input JSON and match them to the visible SVG cells and the CSV records. The retained manifests identify the exact fixture bytes. A regenerated run can agree on calls, ports and ticks while differing in its timestamped journal identity.

A second run of the beacon demonstration supplied a verified export from two selected ports. It contains six state probabilities over three ticks. Although the run name recurs, the trace and selected export have different journal and workflow digests. We interpret the exports separately. The microphone assigns 0.8 to ringing after observation index 1. At tick one the optical relay reports 8/9 for ringing after its own observation index 1. At tick two the microphone receives and retains 8/9, and the export has no new observation index for that sample. Both sources declare the order quiet then ringing. The figure keeps the two source panels separate, including the relay's single point, and the six-row table gives the source digest for every state probability.

![Quiet and ringing probabilities by publishing port and logical tick. The microphone (port beacon.belief) has samples at ticks zero and two. The optical relay (port relay.belief) has a sample at tick one. The input rows show observation index 1 for the first sample from each publisher.](figures/beacon-selected-beliefs.svg){width=86%}

The independent one-step PyMDP receipt records approximately 0.8 and 0.2 at state indices zero and one. It supplies no semantic state names or temporal history. The viewer reports a single sample with those exact numeric coordinates and preserves the full floating-point values in the CSV.

## The same observations after two different actions

Both retained PyMDP receipts condition on observation 0, apply one transition, and condition on observation 2. They agree on the initial posterior. State index 1 starts at probability 1/3. At the second observation its analytic probability is 28/39 under action 0 and 133/144 under action 1. Subtracting the first target from the second gives **133/144 − 28/39 = 385/1872**, or approximately **20.57 percentage points**. The difference between the recorded floating-point values is 0.20566239316239332.

![State index 1 starts at 1/3 in each panel. Given the same observations, it ends at 28/39 on the left under action 0 and 133/144 on the right under action 1. The shared scale runs from zero to one.](figures/controlled-pair.svg)

## Why the same erasure rate can reverse the preferred action

With reliable delivery, actions zero and one convey 0.188123 and 0.213621 nats about the next state. Independent loss multiplies the second gain by $1-e$. Indeed, the loss indicator is independent of the state, and conditioning on that indicator leaves either the original reading or a constant. The two actions exchange rank at

$$
e_* = 1 - I_0(S;Y)/I_1(S;Y) \simeq 0.119361.
$$ {#eq:independent-erasure-tie}

The threshold in [@eq:independent-erasure-tie] depends on independent loss. Under selective loss the reading is recoverable. Every erasure means reading two. Given that reading, learning whether it was erased contributes no further state information. Thus $I_1(S;R)=I_1(S;Y)$ throughout the feasible interval. Recording the erasure indicator is essential to this conclusion.

![Expected information about the state after each action. The reliable control is the dashed reference. Independent erasures reduce information and cross the reference at 11.94 percent loss. Erasing only reading two preserves its identity throughout the feasible range.](figures/erasure.svg)

At 25 percent loss the two channels have the same marginal probability of an erasure. After an erasure, however, state one has probability $19/30$ under independent loss and $133/144$ under selective loss. Their respective gains are **0.160216** and **0.213621** nats. The lower expected free energy therefore belongs to action zero in the first case and action one in the second. This difference cannot be inferred from a count of successful deliveries.

## When is the choice determined by the loss rate alone?

Allow the instrument to erase any reading with a probability that depends on its value. Require that the instrument has no further access to the state, that every successful reading arrives unchanged and that every erasure produces the same visible symbol. Fix the marginal probability $e$ of erasure after action one. Over $0 \le e \le 0.48$ the exact range of attainable information is

$$
I_1(S;Y)-eC \ \le\ I_1(S;R)\ \le\ I_1(S;Y),
\qquad C \simeq 0.282407\ \text{nats}.
$$ {#eq:attainable-information-interval}

The lower bound in [@eq:attainable-information-interval] first meets the gain from reliable action zero at $(I_1(S;Y)-I_0(S;Y))/C$, about **9.03 percent**. Below it, action one wins for every allowed instrument. Above it, either action can win. For example, at ten percent an independent outage would still favor action one, while a device that conceals a particular mixture of readings zero and two would favor action zero.

![Attainable information after action one for any allowed reporting rule. The lower edge crosses the reliable action at 9.03 percent loss. At 48 percent the range extends from 0.078066 to 0.213621 nats.](figures/bounds.svg){width=80%}

### Deriving the two sharp bounds

Let $m_i$ be the probability of reading $i$ under action one and $p_i$ the posterior probability of state one given that reading. Here $m=(85,71,144)/300$ and $p=(19/85,38/71,133/144)$. For $e>0$ let $r_i$ be the conditional probability that an erased reading was $i$. An instrument can realize such a mixture precisely when $e r_i \le m_i$ for each $i$. Use erasure probabilities $e r_i/m_i$.

Write $h$ for binary entropy in nats and $q=\sum_i r_i p_i$. Conditional independence of the report and state given the reading gives the following expression for lost information. Only erased readings contribute because every other report identifies its reading.

$$
I_1(S;Y)-I_1(S;R)
= I_1(S;Y\mid R)
= e\left[h(q)-\sum_i r_i h(p_i)\right].
$$ {#eq:erased-mixture-information-loss}

Concavity makes the bracket in [@eq:erased-mixture-information-loss] nonnegative. It vanishes when only reading two is erased. For the opposite extreme, let $\ell$ be the line joining the two endpoint values of $h$ on $[p_0,p_2]$. Concavity places each $h(p_i)$ above or on this line. Thus the bracket is at most $h(q)-\ell(q)$. The maximum $C$ occurs at the unique $q_*$ with

$$
\log\frac{1-q_*}{q_*}=\frac{h(p_2)-h(p_0)}{p_2-p_0}.
$$ {#eq:optimal-erasure-mixture}

Solving [@eq:optimal-erasure-mixture] gives $q_*\simeq 0.592304$. Erase readings zero and two in proportions $w=(p_2-q_*)/(p_2-p_0)$ and $1-w$. The resulting mixture $(w,0,1-w)$ attains the bound. At $e=0.48$, $e w\simeq 0.22716 < 85/300$ and $e(1-w)\simeq 0.25284 < 144/300$. Both constraints therefore hold over the full interval. Mixing the two feasible rules continuously at fixed $e$ realizes every intermediate information value. At $e=0$ the two bounds coincide directly.
