# PettingZoo Chess Research

The `chess-research` development suite crosses two published development openings with three frozen Black policies.
White uses the same strict GameClient task interface and has 128 decisions and 600 seconds.
The simulator applies the eight setup plies as native actions before opening the scored trace.
The separate verifier replays native masks, action IDs, Black replies and results after the same setup.
The simulator keeps a 2,000-node cap for S and reports a decision exceeding 2.5 seconds as an environment fault.
Verifier replay has its own 360-second ceiling.

This suite uses the separate `chess-research` identity and a new files-only image. The original standard-start smoke suite uses its original image and verifier. Version 0.1.2 declares coding as the Agent type and uses the Harbor 0.31.0 restricted Docker path. The task describes the controller, outcome and two clocks. The development openings are engineering cases. Independent holdout records and reference programs are outside this suite.

See the [Chess source and image distribution notes](../chess/README.md#source-and-image-distribution) for the shared Chess dependencies and upstream assets.
