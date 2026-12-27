# CodinGame · Potion Brewing

**Task.** Brew potions worth more rupees than the other witch. Learn spells, manage your inventory, and claim valuable orders.

## Rules

- Ingredients have four tiers. Carry at most ten ingredients in total. A cast spends or creates ingredients according to its four signed deltas and exhausts the spell. Rest to restore exhausted spells. Learning an entry costs tier-0 ingredients based on its place in the tome, returns its stored tax up to available inventory space, and adds the spell to your list. Both witches act on each round.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Add one rupee per remaining tier-1, tier-2 or tier-3 ingredient to your earned rupees. The match ends when a witch has brewed six potions, after 100 rounds, or on a terminal error. A win, draw or loss earns 1, 0.5 or 0. The formal schedule averages over both seat orders.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read the action count, then that many lines of `id type delta0 delta1 delta2 delta3 price tomeIndex taxCount castable repeatable`. `BREW` rows are potion orders, `CAST` rows are your spells, `OPPONENT_CAST` rows belong to the other player, and `LEARN` rows are learnable spells. For recipes, `price` already includes the urgency bonus. The two tome fields give that bonus and its remaining uses. Both players may claim the same order on the same turn. For `LEARN`, pay `tomeIndex` tier-0 ingredients and gain up to `taxCount` back. A 1 in `castable` or `repeatable` means the property holds. Read your inventory and score, then the opponent's inventory and score, each as four ingredient counts followed by rupees.

### Actions and feedback

Print one of `BREW id`, `CAST id`, `CAST id times`, `LEARN id`, `REST`, or `WAIT`. Use the current action ID. A cast needs a ready spell. Multiple casts require a repeatable spell and enough inventory capacity and ingredients at every cast. The first reply has 1,000 ms and subsequent replies have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
