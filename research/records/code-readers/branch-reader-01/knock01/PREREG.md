# Forward-only edge knockout on saved Branch Reader 01 E models | exploratory, written before running, D-22301 already seen
Far octet rows, both E seeds, no fitting. Edges are changed only between update tokens and other tokens, in both directions.
Conditions: intact; `marker` removes edges to `if`, `else` and their colons; `filler` removes edges to the same number of filler tokens nearest in distance to those markers;
`nonlocal` removes every edge beyond 3 positions; `only_marker` removes nonlocal edges except those to the markers.
Reading: ERGT uses the branch marker through its edges if `marker` drops accuracy at least 10 points more than `filler` in both seeds.
Otherwise the edge route is diffuse or indirect. Zeroing edges in a trained model is off-distribution, so this supports a mechanism and does not measure benefit.
Also for D: norm of the edge context at update tokens, near versus far, to see whether an unnormalised sum explains its far failure. Same quantity for E.
