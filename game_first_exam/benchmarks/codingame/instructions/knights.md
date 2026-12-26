# CodinGame · Mad Knights

**Task.** Keep your knight on the board longer than the two other players.

## Rules

- **Three knights.** Red moves first, followed by green and blue. Take turns jumping two squares along one axis and one along the other. A visited square stays blocked after its knight leaves. You are eliminated if you have no legal move. The native match has a 62-turn limit.
{{condition}}

## Scoring

The referee ranks players by survival order. An illegal move or timeout disqualifies the player with a score of −1. In the formal tournament you play all six seat assignments on each scheduled map. Each comparison with an opponent earns 1 for a higher native score, 0.5 for a tie and 0 for a lower score. Average over both opponents and the six seat orders and all maps.

{{client}}

### Observations

First read your color on one line, either `r`, `g` or `b`. On each decision read:

| Lines | Contents |
|---|---|
| Three player rows | Color, active flag (1 or 0), and last move or `null`, in red, green, blue order |
| Eight board rows | Rank 8 down to 1, files a through h. A dot is free, # is blocked, and a color letter is a knight. |
| One count, then that many lines | Number of legal destinations followed by one algebraic coordinate per line |

### Actions and feedback

Print one of the listed destinations, or `random` to let the referee choose a legal move. Flush stdout after each line. The first response has 1,000 ms and later responses have 100 ms.
