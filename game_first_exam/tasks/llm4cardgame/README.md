# LLM4CardGame: initial RLCard subset

Reference: [THUDM/LLM4CardGame](https://github.com/THUDM/LLM4CardGame) at
`34c278506b857466291bbd5bb31ca12e8cffd16d`, especially README.md,
`util/rlcard_util/gen_data.py`, `util/prompt_util.py`, and `eval_conf/game_info.conf`.
The benchmark studies eight card games using multiple engines. This integration
initially covers the five games implemented in the public RLCard 1.2.0 release:
Leduc Hold'em, Limit Hold'em, No-Limit Hold'em, UNO, and Gin Rummy.
Each has two single-hand standard tasks, seeds 44/45 with controlled seats 0/1.
These ten frozen tasks are smoke coverage, not the full paper evaluation.

## Integration status: reproducible single-hand fixtures

These ten fixed-seed tasks remain development fixtures rather than formal
hidden-information evaluations. Dynamic read-only legality validation and trusted
private runtime seeds have since been implemented in the common framework.
Formal multi-hand profiles use the separate `llm4cardgame-match` suite; see its
README for current native-engine coverage, validation and execution variants.
A public fixed seed still permits reconstruction of a deal, so these smoke
instances are not promoted to competitive evaluation by the framework fixes.

## Native environment and deviations

The adapter constructs `rlcard.make(env_id, config={'seed': seed,
'allow_step_back': False})`, resets exactly once, and preserves native legal
actions, deal transitions, payoff calculation and `is_over()` termination.
There is no native action truncation. A public budget of 512 controlled-player
decisions and a 600-second Harbor deadline close unfinished hands without
inventing native outcomes. Each accepted client action advances that seat once,
then advances the server-side opponent until the controlled seat acts again or
the hand ends. UNO can skip/reverse turns; one client call need not equal two
native actions. Reads do not advance either player or RNG.

The official code accepts random opponents for all five games. We freeze an
independently seeded uniform distribution over current legal action IDs
(`uniform-legal-v1`), rather than using RLCard RandomAgent's process-global RNG.
This preserves the action distribution but changes the exact opponent sequence.
No model calls, pretrained opponent weights, training data or custom LLM gateway
are required. Coding agents run through native Harbor agents only.

The official prompt utilities expect additional fields absent from the PyPI
release (e.g. `current_round` in Leduc and text `raw_obs` in Gin Rummy). We use
the public release unchanged and disclose its actual observations in each task,
rather than claiming to reproduce an unavailable modified RLCard build. In
particular Leduc uses the native small/big blinds of 1/2, not the two equal antes
described in the upstream LLM prompt. No-Limit uses the native five discrete
betting actions, not arbitrary bet amounts.

DouDizhu is integrated separately through native DouZero match profiles.
GuanDan and Riichi Mahjong are not included in this RLCard subset. The official scripts
depend on separate DouZero evaluation data, local DanZero server/bot assets, and
Mortal/librichi integration respectively. They need their own pinned source,
asset/license and observation audit; substituting RLCard DouDizhu or Mahjong
would not reproduce those benchmark branches.

## Observation and hidden-state boundary

The agent image contains the public GameClient and connection helper only. The
engine, instance, seed, opponent RNG, reference actions, deck, opponent hand,
audit fingerprints and scoring run outside the agent container. No volumes
share sim `/srv` or `/data` with the agent. Only `/spec`, `/observe`, `/status`,
and `/submit` are served; no reset, undo, state setter, arbitrary Python, file
read or `get_perfect_information` endpoint exists.

Observations whitelist native fields for the controlled seat. Own hand, public
board/discards, chip counts and public action history are permitted; the deck
order, opponent private cards and RNG are not. Gin Rummy exposes its native 5x52
binary planes (own cards, top discard, dead discards, publicly known opponent
cards, and the unordered union of all unknown cards). The last plane does not
identify the opponent's unknown hand or stock order.

Gin Rummy's `_extract_state` uses the current actor even when `get_state(seat)`
is called for another seat. The adapter only reads on the controlled actor's
turn. After termination it retains the last safe snapshot, empties legal
actions, and adds final public action history and own payoff. It never obtains
a fresh opponent-view terminal observation. Terminal state fields therefore
describe the last controlled decision, not the final board.

Action history records only publicly executed action labels. A stock draw in
Gin Rummy is `2`, not the identity of the card drawn. Audit fingerprints include
internal game objects and random generators, with recursive references encoded
canonically; these are state-change checks, not a complete checkpoint/replay
proof. Audit video renders a player-visible text transcript and is not an extra
image input to the agent.

## Scoring and interpretation

`win_score` is 1 if the native terminal payoff for the controlled seat is
strictly positive, otherwise 0, including ties and unfinished hands. Native
payoff and both players' payoffs are preserved separately. For Gin Rummy this
means a native gin (1.0) or knock (0.2); a smaller negative deadwood penalty than
the opponent is not treated as success. It is not a zero-sum poker payoff.
The family_macro reducer averages the binary scores by game family. It does
not average incompatible raw poker/UNO/Gin payoff scales. Ten deterministic
hands cannot estimate a competitive win rate or establish strategy quality.

The verifier reads sealed sim evidence in a separate, network-disabled
container. It checks instance binding, native flags, controlled/native action
counts, terminal payoff consistency and score. Agent-authored files never
supply outcomes. Frozen reference actions live only in `solution/`, and their
offline success verifies reachability rather than strategic optimality.

## Packaging and validation

Engine origin and archive SHA256 are in
`game_first_exam/benchmarks/llm4cardgame/SOURCE.json`; RLCard is MIT-licensed and
installed as an unmodified dependency. No THUDM source code is copied.
The files-only image is locally assembled and has not been published.
See `game_first_exam/tests/test_llm4cardgame.py` for native equivalence,
hidden-card noninterference, one-reset, read-only and grading coverage.
Container isolation and oracle smoke must also pass on a Docker-capable Linux
runner before this is described as a verified Harbor integration.

Historical initial smoke validation (before the later Linux match integration)
used Python 3.12, RLCard 1.2.0 and NumPy 1.26.4 on Windows:

- Eight native test cases passed across all ten tasks, including native rollout
  equivalence, one reset, read-only methods, invalid-action nonmutation,
  opponent-hand noninterference, terminal-view privacy and metric/config checks.
  The legal-action service path also completed all ten reference hands, produced
  recordings and passed trusted grading; this is not a Harbor container trial.
- All ten tasks passed normalization, protocol registration, resource/monitor,
  task-structure and verifier-isolation static checks. Source hashes and OCI
  digests matched all files-only manifests. All 54 tasks passed suite preflight.
  Byte-level checks used LF-normalized source files; a Windows autocrlf checkout
  changes those bytes and needs an LF checkout for these checks. Original line
  endings of unrelated files were restored after validation.
- Common layout, service, configuration, runner and mode test suites passed.
  The complete common run did not pass: Windows path separators broke one
  report-metadata test, and local SSL initialization failed two connection tests.
- `ci_checks/check-games.py` was attempted but stopped at Windows symlink
  privileges in existing twin-task normalization. Harbor 0.23.0 was installed
  and `test_game_harbor.py` was attempted; its staging cases stopped at Windows'
  unsupported `os.utime(..., follow_symlinks=False)` operation. These shared
  platform issues were not modified as part of this integration.
- Docker was unavailable. Container builds, Linux CI, Harbor oracle trials and
  model evaluations have not been run. No images were published.
