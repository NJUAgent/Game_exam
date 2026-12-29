# FightingICE Arena

FightingICE uses DareFightingICE 7.1 for a 30-minute coaching session and a
tournament of sealed GARNET controllers. The native engine owns the real-time
clock, combat rules and round outcomes. The controller observes delayed
FrameData and returns native key inputs.

- [Training, tournament and replay commands](arena.md)
- [Task instructions shown to the coding agent](arena_task/instruction.md)

Game Exam pins the release and resource ZIPs in `arena_runtime.py`. The
evaluation uses structured data and its own tournament schedule and scoring.
Download game binaries and assets separately from the upstream release.
The included pyftg license notice covers the upstream Python library.

The registry contract validates private `fightingice-arena-v2` coding exams
generated from the two archives. They require a host practice coordinator,
so they are not entries in the single-player suite index. The authoring
metric only confirms a sealed submission. The separate double round robin
determines ranking. The metadata seed identifies this fixed setup; it does
not make asynchronous execution deterministic. Native callbacks expose
delayed frames and the latest control flag, without audio, pixels or the
undelayed frame. The harness supplies the coaches, controller limits,
forfeit policy and tiebreaks; these are not official competition scores.
