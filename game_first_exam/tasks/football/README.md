# Google Research Football

Uses the original Football Academy scenarios. The simulator is built from
commit `3d9e754720a95621bba6475c4d3b0d56fe919014` of the official engine.
The native action, scoring and termination rules are retained. This suite
uses one controlled player, selected public fields from the native raw observation,
and a fixed engine seed. It evaluates scoring in individual Academy episodes.
The original legacy `done` signal ends the episode. The Linux recipe uses Python 3.11,
and Gym 0.23.1 for the legacy four-value step API. The timed service records an
overhead view of live engine tracking data. Showcase videos use the native 3D
renderer on the same frozen trajectories.

- [Google Research Football](https://github.com/google-research/football)
- [Academy scenarios](https://github.com/google-research/football/blob/master/gfootball/doc/scenarios.md)
