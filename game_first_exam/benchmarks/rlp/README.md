# Black Box native engine

Black Box builds Simon Tatham's original puzzle engine from a pinned
[PUZZLES/RLP source archive](https://github.com/ETH-DISCO/rlp/tree/9116c7b19b492993449e0c55b579c71e0c818d23).
The installer verifies the archive hash and retains both license notices in
the simulator image. It builds the headless Pygame frontend with the upstream
no-icon source and corrects the font callback return and reference ownership.
The Black Box game's rules and engine source are preserved.

The adapter initializes the native engine with a fixed `params#seed` game ID,
maps each coordinate command to one native click (press and release), and
exposes the 512×512 RGB board plus visible fields. A macro costs one action
regardless of how many keyboard events it replaces. Native no-ops, including
an out-of-range `check`, also cost one action. Locking, undo, reset and the
native solver are not exposed. Native completion determines success. The adapter maps
native status to `-100 / 0 / +100` rewards. Game Exam applies its own wall-clock
and action budgets in place of the Gymnasium wrapper's repeat-state truncation.
Only the trusted simulator runs the engine. The offline verifier has the
matching frozen instance and checks `native_status`, `native_return`, `success`
and `normalized_score = 100 × success` against the sealed episode. It does not
replay the whole trajectory.

The [task README](../../tasks/blackbox/README.md) gives the three frozen boards,
the coding agent configuration and the calibration results.
