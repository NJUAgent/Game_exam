# CodinGame · Mean Max

**Task.** Collect more water than two rivals. Control three vehicles and account for inertia, collisions and their distinct roles.

## Rules

- The Reaper gathers water from wrecks. A Destroyer can ram a tanker to create a wreck. The Doof generates rage that your team spends on skills. All commands resolve in the same round. Each Reaper inside a wreck can take one water per round while supplies last, unless covered by oil. The game can end at 50 water or after 200 rounds.
{{condition}}

## Scoring

Native water scores determine the ranking. Each comparison with an opponent earns 1, 0.5 or 0 for a higher, equal or lower score. Average the two opponent comparisons and all six seat orders per seed, then average the seeds.

{{client}}

### Observations

Read six lines, your score followed by the two opponent scores, then your rage followed by the two opponent rage values. Read the unit count and that many lines of `id type player mass radius x y vx vy extra extra2`. Player 0 is your team in your input, 1 and 2 are the other teams, and -1 is neutral. Types 0, 1 and 2 are the three vehicles in output order. Types 3 and 4 are tankers and wrecks. Types 5 and 6 are mass and oil zones. The arena is centered at (0,0) with radius 6,000. A wreck's extra field holds its remaining water.

### Actions and feedback

Print three lines in Reaper, Destroyer and Doof order. Each line is `x y power` (thrust from 0 to 300), `SKILL x y`, or `WAIT`. Skills share rage, target within 2,000 units and affect a radius of 1,000. Reaper spends 30 to add 10 mass for three rounds, Destroyer spends 60 for an immediate outward push, Doof spends 30 for oil that suppresses harvesting and friction for three rounds. A failed skill consumes the action. `WAIT` retains inertia. The first response has 1,000 ms and subsequent responses have 50 ms.
