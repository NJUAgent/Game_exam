# MicroRTS

Frozen Gym-MicroRTS 0.6.0, native 16×16 map and built-in WorkerRush and LightRush opponents.
The adapter serializes the native grid and masks, and uses the native WinLoss reward.
The Java package is required only by the simulator. The installed legacy package is used with
a newer Python by disabling its packaging version guard, while retaining its native Java engine.

The oracle action traces were generated with native bots for the frozen map. Native RGB frames
are recorded for replay. The benchmark uses the Game Exam standard protocol and allowlist.

- [MicroRTS-Py project](https://github.com/Farama-Foundation/MicroRTS-Py)
