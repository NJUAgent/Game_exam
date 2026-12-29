# Breakout

The player controls a paddle to return the ball and destroy colored bricks.
`FIRE` serves a ball and the horizontal joystick actions move the paddle.
Breakout uses the four choices of `ALE/Breakout-v5`.

| Task | Playable opening | Seed | Mode | Difficulty switch | New points |
|---|---|---:|---:|---:|---:|
| `volley` | Full wall, five balls and the initial serve | 11 | 0 | 0 | 65 |
| `tunnel` | Partially cleared wall, ball in play, three balls left | 13 | 0 | 0 | 120 |
| `expert-paddle` | Invisible wall, descending ball, narrow paddle and two balls left | 13 | 12 | 1 | 160 |

The intermediate opening rewards playing through a partly cleared wall.
In native invisible mode, bricks briefly appear when hit. The expert task
combines this limited visibility with a narrower paddle and two balls.
The score target applies to new points from the frozen opening. Each of the
three tasks uses the 20-minute, best-of-three evaluation with up to 3,000
actions per attempt.

The oracle traces come from the upstream Stable-Baselines3
Breakout checkpoints [DQN](https://huggingface.co/sb3/dqn-BreakoutNoFrameskip-v4/tree/0086849ff5b805121a1adda76989d9ef227ff997)
and [PPO](https://huggingface.co/sb3/ppo-BreakoutNoFrameskip-v4/tree/c6da999c2175d9d0c154bab232dd1478082b63c6).
Only native action sequences are stored in the oracle directories.

[Shared ALE settings and execution](../ale/README.md)
