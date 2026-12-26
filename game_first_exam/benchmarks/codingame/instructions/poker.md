# CodinGame · Poker

**Task.** Finish ahead of the other two players in a three-seat no-limit Texas hold’em tournament.

## Rules

- **Tournament.** Each player starts with two private cards per hand. Up to five community cards are revealed. Make the best five-card hand, or win the pot when the other players fold. Read the blind schedule at startup. Decisions stop when the tournament ends, including the native limit of 600 rounds. An unfinished hand at the limit is cancelled.
- **Private cards.** Use your own current cards, the public board and the history sent to your seat. Cards revealed by the referee after an earlier hand are legal observations. Other players’ current hole cards and the spectator display are private.
{{condition}}

## Scoring

The native final score uses remaining chips for surviving stacks and an elimination score for players who bust. Compare the referee’s final scores against each opponent separately. Higher, equal and lower scores earn 1, 0.5 and 0. Average over both opponents and the six seat assignments per seed, then average the seeds.

{{client}}

### Observations

Read eight integers on separate lines at startup: initial small blind, big blind, hands per level, blind multiplier, starting stack, initial big-blind seat, player count and your zero-based seat ID. At each decision read the following in order.

| Lines | Contents |
|---|---|
| Two integers on separate lines | Round and hand number |
| One line per seat in ID order | Remaining stack and chips committed to the pot |
| Two card strings on separate lines | Five board slots, then your two cards. Underscores separate slots, e.g. `AD_QH_2S_X_X`. |
| Action count, then that many rows | Round, hand, acting seat, action and board at that action |
| Completed-hand count, then that many rows | Hand number, final board and the hole-card slots disclosed for each seat in order |
| Legal-action count, then that many lines | An action offered on this decision, such as `CHECK`, `CALL` or `BET_240` |

Ranks are `23456789TJQKA`, suits are `CDHS`. `X` marks an unknown card and `E` marks an eliminated seat in earlier hands. From strongest to weakest, hands are straight flush, four of a kind, full house, flush, straight, three of a kind, two pair, pair and high card. An ace can also be low in a five-high straight.

### Actions and feedback

Print one legal action and flush stdout. For example, print `CHECK` if it is listed. A listed `BET_240` gives the minimum bet or raise amount for that decision. Output `BET 240` or a larger legal amount. This is the number of chips to add now. An excessive bet can become an all-in and an unrecognized action can become a fold. Check the next action history. Use `ALL-IN` or `FOLD` when offered. The first response has 1,000 ms and subsequent responses have 50 ms.
