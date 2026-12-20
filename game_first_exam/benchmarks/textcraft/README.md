# TextCraft adapter

The simulator installs [TextCraft 1.3.2](https://github.com/tiptreesystems/textcraft/tree/7fce69a450f130dfee39967a355176d2d987f09a) from a SHA-256 checked archive at build time. It retains the upstream license and omits the replay artwork. The spectator draws its own geometric map from the live state.

## Match protocol

- Player 1 receives the native `render_state` text under fog of war. The public specification includes the upstream command reference. Only the recorder gets the full map.
- Player 2 is the upstream Rush or Defensive scripted agent, with its native access to game state. Both players issue orders against the same pre-tick state. The simulator advances only on a step request.
- Both maps use the engine's command-center victory condition and 500-tick draw limit. There is no tournament wrapper, model opponent or extra early draw heuristic. Scores here measure performance against these two bots and cannot be compared directly to a model tournament.
- Game, opponent and entity IDs have separate random streams seeded with 42. The single-threaded simulator scopes deterministic UUID generation to the native modules that create entities. This keeps IDs reproducible without consuming draws from the game RNG.

## Regression evidence

The reference orders were recorded offline from upstream scripted agents with access to native state. Economy plays against Rush and Rush plays against Defensive. The losing control uses Defensive against Rush on Bottleneck. During evaluation the oracle replays orders only through the public client. These traces check solvability, grading and recording. They do not estimate a model's win rate.

See [tasks and replays](../../tasks/textcraft/README.md) for the two maps, outcomes and verification commands.
