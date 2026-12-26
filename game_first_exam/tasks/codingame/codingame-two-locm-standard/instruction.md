# CodinGame · Legends of Code & Magic

**Task.** Draft a deck and use it to reduce your opponent's health to zero in the original single-board competition rules.

Read the offline **Legends of Code & Magic · Battle reference** with `cat /app/manual.md` during authoring. This starts no match.

## Rules

- Each battle reply describes your full turn. Commands resolve in order. A parsed but illegal action is skipped. Malformed output or a timeout can lose the match.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Average both seat orders on each scheduled seed, then average the seeds. A win, draw or loss earns 1, 0.5 or 0. The draft and battle belong to the same match.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Every decision begins with two rows (your player first): health, mana, cards in deck, next rune and draw. Next read opposing hand size and opposing action count. Consume that many action lines, then a card count and the corresponding cards. Each card gives base ID, instance ID, location (0 hand or draft offer, 1 friendly board, -1 enemy board), type (0 creature, 1 green item, 2 red item, 3 blue item), cost, attack, defense, abilities, own health change, enemy health change and cards drawn.

### Actions and feedback

For the first 30 decisions choose `PICK 0`, `PICK 1` or `PICK 2` from three offers. In battle print a semicolon-separated list of SUMMON id, USE id target, ATTACK id target, or PASS. Use instance IDs. Green items target your creatures, red items target enemy creatures and blue items can target enemy creatures or the opposing player (`-1`). Pay mana for cards, keep at most six friendly creatures in play and attack guards before unguarded targets. A creature normally waits one turn after being summoned. See the battle reference for abilities, runes and combat. The opening draft and opening battle response have 1000 ms, other decisions 100 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
