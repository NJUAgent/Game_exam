# LOLPlay on Game Exam

The development suite covers two native custom games. Use one dedicated, signed-in
Windows desktop for one trial. The Linux side runs Harbor 0.31.0 and the isolated
sim and verifier. A working Windows game client is required for native validation.

| Family | Native task | Goal | Scoring instant |
| --- | --- | --- | --- |
| caitlyn | task_001 | At least 30 CS | Stop, collection or 600 s |
| sion | task_004 | At least 2000 maximum health | At 600 s, even after early stop |

Both return the upstream binary score. The other 34 tasks are inventoried only.
SOURCE.json pins answers111/LOLPlay at 0b5a8f5916938b93a88d5320712cf3f09903ea8a
and the bytes of the 54 required Python files. The upstream checkout has no
redistribution license recorded here. Keep it outside the framework repository.
The League client patch, live state and random seed cannot be frozen.

## Native boundary

The Windows adapter calls the original task setup, evaluator and computer_13
converter. Input is limited to the listed in-game keys, skill-level chords,
absolute pixel mouse actions and markers. The model cannot submit Python, type
arbitrary text, use the clipboard, hold modifiers or read the Live Client API.
Focus, window identity and client area are checked. Full-screen capture may still
include overlays. Disable notifications and use an exclusive desktop.

The first observe starts setup with a 600-second allowance. The independent native
deadline begins at setup completion. The adapter captures the score on a timer
even if the agent is silent. An early DONE or FAIL only stops input. The deployment
limits one episode to 100 individual inputs instead of upstream prediction rounds.
There is no periodic noop or reset. The outer Harbor budget is 1320 seconds.
The only agent-visible gameplay observation is PNG. This prototype logs actions
and compact verdicts without an audit video. The separate verifier checks the
instance hash, threshold, timing and subgoal counts. Invalid native data and
transport faults invalidate the attempt. It trusts the operator's Windows host.
A result from this suite is separate from upstream agent results.

## Deployment

On an isolated Windows machine use Python 3.12. Copy the benchmark folder with
unchanged bytes. Under upstream/ extract only the paths in SOURCE.json's
runtime_sha256 from the pinned checkout. Do not convert line endings. Install
pyautogui==0.9.54, pydirectinput-rgx==2.1.3, pygetwindow, pyperclip and Pillow.
Open the League client, log in and stay at the idle home screen. The game must
cover the primary display. Back up the first rune page and Quickbinds before
approving a game. Setup overwrites that page, changes spells and skin and persists
normal Q/W/E/R casting. Cleanup attempts to leave the custom game and never
force-kills a process. Check the client manually after an interrupted run.

Run these alternatives from the Windows benchmark folder. Only the first command
is read-only. The second starts a single local Caitlyn test, sends Space, evaluates
and exits. The third arms one SSH session for a server trial.

```powershell
python -B host.py
python -B host.py --task 1 --smoke
python -B host.py --task 1 --ssh SERVER_ALIAS
```

The SSH alias must authenticate the operator and trust the server host key.
The deployment companion at ~/GameExam/LOLPlay/deployment/relay.py serves a
single Unix socket at runtime/bridge/game.sock. The socket directory is private
(mode 0700). Only sim mounts it read-only. No public port or game password is
needed. One host invocation serves one task. Use --task 4 with --family sion.
Use the native Harbor CLI wrapper with an authorized agent configuration and
an output directory outside the repository. No model is needed for listing.

```bash
harbor run --game-suite lolplay --realtime --list
export RCB_GAME_SOCKET="$(realpath ../runtime/bridge/game.sock)"
harbor run --game-suite lolplay --realtime --family caitlyn \
  -c "$AGENT_PROFILE" --jobs-dir ../runs --plugin game_harbor:GameRecords
```

## Offline checks

Run python -B game_first_exam/tests/test_lolplay.py from the Linux project root.
LOLPLAY_SOURCE defaults to ../upstream/source. The tests exercise the pinned
scorers on synthetic boundary data, input validation, clocks, connection loss,
HTTP and the isolated verdict. The private deployment/smoke.py harness stages
a temporary oracle and a cached agent base outside the checkout. It exercises
Harbor with fixtures. Never treat its results as native gameplay or model scores.
