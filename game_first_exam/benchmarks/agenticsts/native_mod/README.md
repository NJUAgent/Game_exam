# Native Mod 0.5.5-gameexam.3

Apply the source patch to AgenticSTS commit e93a7b166b0c4b8721bd802d1e9d6731eecbffcf.
Build the Mod with .NET SDK 9.0.321 against a licensed Linux STS2 v0.111.1
installation (build 26655341). Proprietary game assemblies are not distributed.
The patch includes the earlier game-version compatibility/local-save changes.

Native completion now checks the Play pile as well as Hand and executor queues.
A private health decision_ready field is read on the Godot game thread; native
card-selection screens remain genuine decision points with suspended card plays.
The trusted transport waits for that readiness without replaying action POSTs.
Gameplay dynamics, seeds, private profile, rewards, budgets and prompts are not
changed. Ten original initial hashes match and a 23-action Boss regression passed.
This is a deployment revision; preserve and report old/new timing separately.

Apply with `git apply --ignore-space-change`, then normalize only the
`source_line_endings` files in SOURCE.json to the indicated LF/CRLF convention.
An independent Git-index check reproduced every compiled source byte after
this normalization. Source SHA256 values are recorded in SOURCE.json.
