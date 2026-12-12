# Declared paths, recorded deliveries and changes in state probability

The thermometer declaration has three participants and two edges. Both connect a sensor's belief output to the station's belief input, with zero delay and no condition. The diagram records two possible incoming paths. Whether a batch results in a delivery, and what its reduced value is, depends on the messages and the receiving port contract.

![Two declared output ports feed the station's belief port at zero delay. Each lane represents one route in declaration order.](figures/thermometers.svg)

The beacon run contains four committed deliveries. At tick zero the beacon receives its observation. At tick one the relay receives an observation and a prior through separate ports. At tick two the beacon receives the returning prior. Thus the per-tick counts are one, two and one. The coordinator records three completed adapter calls and thirteen events. Grouping by calls instead of receiving ports would hide the two different inputs assembled for the relay.

![Committed deliveries in the two-model beacon fixture. Each printed one denotes one delivery to the indicated port and tick. Two distinct relay inputs occur at tick one.](figures/beacon-trace.svg)

Automated comparisons reconstruct these counts from the input JSON and match them to the visible SVG cells and the CSV records. The retained manifests identify the exact fixture bytes. A regenerated run can agree on calls, ports and ticks while differing in its timestamped journal identity.

A verified, explicitly port-selected export gives six state probabilities over three ticks. The microphone assigns 0.8 to ringing after observation index 1. At tick one the optical relay reports 8/9 for ringing after its own observation index 1. At tick two the microphone receives and retains 8/9, and the export has no new observation index for that sample. Both sources declare the order quiet then ringing. The figure keeps the two source panels separate, including the relay's single point, and the six-row table gives the source digest for every state probability.

![Quiet and ringing probabilities by publishing port and logical tick. The microphone has samples at ticks zero and two. The optical relay has a sample at tick one. The input rows show observation index 1 for the first sample from each publisher.](figures/beacon-selected-beliefs.svg){width=86%}

The independent one-step PyMDP receipt records approximately 0.8 and 0.2 at state indices zero and one. It supplies no semantic state names or temporal history. The viewer reports a single sample with those exact numeric coordinates and preserves the full floating-point values in the CSV.

In the controlled-filter experiment, both PyMDP receipts use observations 0 and 2. The second state's probability starts at 1/3. After action 0 it reaches approximately 0.718. After action 1 it reaches approximately 0.924. The action 1 figure places the action alongside observation index 2 at the step that produces the changed posterior. Its initial action cell is marked `No transition` in the input table.

![Native controlled filtering with observation 0 at the first step, then action 1 and observation 2 at the second step. The second state's posterior rises from 0.333 to 0.924.](figures/native-controlled.svg)
