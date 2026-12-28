# Overcooked-AI

Uses the public Overcooked-AI 1.1.0 engine and its cramped room and asymmetric advantages kitchens.
The native soup reward, joint transition and horizon logic are preserved. The 200-step horizon and
two-delivery target are Game Exam configuration. The partner exam uses the bundled greedy human
model as a simulator-owned policy. A single structured observation profile exposes native player and
object records and static public terrain. Native RGB rendering is recorded for replay.

The oracle trajectories use the native planner. Their results establish solvability on the frozen cases.
The task evaluates a coding agent against a fixed episode, using the Game Exam standard protocol.

- [Overcooked-AI project](https://github.com/HumanCompatibleAI/overcooked_ai)
- [Original human coordination benchmark](https://arxiv.org/abs/1910.05789)
