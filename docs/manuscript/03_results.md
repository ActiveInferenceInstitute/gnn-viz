# Declared paths and observed deliveries in two reference fixtures

The thermometer declaration has three participants and two edges. Both connect a sensor's belief output to the station's belief input, with zero delay and no condition. The diagram records two possible incoming paths. Whether a batch results in a delivery, and what its reduced value is, depends on the messages and the receiving port contract.

![Two declared output ports feed the station's belief port at zero delay. Each lane represents one route in declaration order.](figures/thermometers.svg)

The beacon run contains four committed deliveries. At tick zero the beacon receives its observation. At tick one the relay receives an observation and a prior through separate ports. At tick two the beacon receives the returning prior. Thus the per-tick counts are one, two and one. The coordinator records three completed adapter calls and thirteen events. Grouping by calls instead of receiving ports would hide the two different inputs assembled for the relay.

![Committed deliveries in the two-model beacon fixture. Each printed one denotes one delivery to the indicated port and tick. Two distinct relay inputs occur at tick one.](figures/beacon-trace.svg)

Automated comparisons reconstruct these counts from the input JSON and match them to the visible SVG cells and the CSV records. The retained manifests identify the exact fixture bytes. A regenerated run can agree on calls, ports and ticks while differing in its timestamped journal identity.


A separately authorized export of recorded belief outputs gives six state probabilities over three ticks. The microphone assigns 0.8 to ringing after its observation. The optical relay updates that probability to 8/9. At tick two, without a fresh observation, the microphone receives and retains 8/9. Both sources declare the order quiet then ringing. The source model digest changes at the relay, so the six-row table identifies which model reported each vector.

![Recorded quiet and ringing probabilities from the opt-in beacon belief series. Each panel uses the same zero-to-one scale. The points show observations at logical ticks zero, one and two.](figures/beacon-beliefs.svg)

The independent one-step PyMDP receipt records approximately 0.8 and 0.2 at state indices zero and one. It supplies no semantic state names or temporal history. The viewer reports a single sample with those exact numeric coordinates and preserves the full floating-point values in the CSV.
