# MazeBench · Connected world

Explore a world of 256 connected rooms. Collect the 100 gems. You see a 3D image of the current room and its status. Walking off an open edge takes you to another room.

Changing the camera changes the view and movement directions. Play one continuous episode without a restart.

- Each distinct gem adds one point. Credited gems stay collected after undo, reset and room changes. Only collecting all 100 wins.
- There is no action cap (`steps_remaining` is `None`). The time limit still applies. You keep collected gems if you run out of time or stop early.
- Exploration is reported separately as the fraction of distinct rooms visited out of 256. Visiting a room adds no gem points.

## Commands

- Send one of `up`, `down`, `left`, `right`, `camera up`, `camera down`, `camera left`, `camera right`, `undo` or `reset`. Reset restores the room entry state. After `dead`, use undo, reset or a visited room to resume.
- `room HxI` illustrates the format for a visited room. Use two uppercase letters A–P separated by lowercase x. This starts a fresh visit at the authored spawn.
- The clock advances by one command per accepted action, including blocked moves. `error` reports a refused room visit or movement while dead. These use one submission but leave `action_count` and the board unchanged.

## Reply

An empty, multiline or truncated reply, or one rejected by the input format check, ends your session. The game grades the state reached so far.

Return one command exactly as written, with no quotes. Reply on one line without explanations, code or Markdown fences.
