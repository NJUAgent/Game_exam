# CodinGame · Bender – Episode 4

**Task.** Write a solver that reads a maze and produces a short movement program to bring Bender to Fry.

## Rules

- The top left is `(0,0)`. Right increases x and down increases y. A blocked move leaves Bender in place. Entering an active field or pushing a ball onto Fry loses the game.
{{condition}}

## Scoring

An unsuccessful native result earns zero. For a successful result the reward is the map's fixed reference length divided by the length of your output line, capped at 1. All characters including function definitions and separators count. The exam averages the scheduled map scores.

{{client}}

### Observations

Read width and height, then height grid lines (. empty, # wall, + movable ball), start x y, goal x y and switch count. Each switch row gives switch x y, field x y and an initial flag (1 active). Entering a switch with the robot or pushing a ball onto it toggles its field. Pushing requires a free square behind the ball. Avoid active fields and keep balls off the goal.

### Actions and feedback

Print one line containing the entire movement program. Use U,D,L,R for cardinal steps and digits 1–9 to call numbered functions. Append definitions after semicolons, e.g. `11;RD` calls function 1 twice. Calls can nest or recurse. A missing definition loses the game. Calls and returns also consume interpreter turns within the 1,000-turn limit. Send the program once within 1,000 ms.
