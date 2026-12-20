# Cardice · crown

Defeat the floor 14 boss and finish the reward screen with at least 68 HP, 702 gold and 16 cards in your deck. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Every episode begins on the map with a preset dual class. Your checkpoint is evaluated immediately after the specified floor. Finish each battle and reward choice first. Dying or returning to the map at your checkpoint short of any required resource ends the attempt. The observation includes floor (increases on entry), hp, gold, deck and view. Every action costs one decision, including pass and unavailable choices, which do nothing.

Map (sm). Choose route1 through route4 using the one-based column shown in paths. Symbols 💀, 👿 and 😈 mean normal fight, elite and boss. 💰 is treasure, 💖 is automatic healing, 🤑 is a seller, and ❓ hides its type. next lists the following columns reachable from each column. Hero letters w, m, t, p and h represent warrior, fire mage, ice mage, protector and healer.

Battle (sg). Use useDC with D the current one-based die index and C the current one-based hand index. For example use21 assigns die two to card one. All indices shift after use. valid lists the playable hand indices for each die. dice entries are [roll,burning,stunned]. Burning deals 5 damage on use. A stunned die may be wasted. Use end to finish the turn and resolve the opponent. More dice become available each turn up to five. enemy is [class,hp,max_hp,shield,poison] and effects shows your [shield,poison]. Shield absorbs damage, poison deals recurring damage, and a fresh turn resets shield.

Cards show [key,requirement,effects]. A blank requirement allows any die. +4 means at least four, -3 at most three, a plain number requires that face. A vertical bar in the requirement indicates two dice, with the second consumed automatically. Effects use X for the chosen roll. Commas separate effects, a prefix like odd: or 6: restricts an effect to matching rolls. Damage hits the opponent, reflect hits you. Burn, freeze and stun affect enemy dice. Heal and shield protect you.

Rewards (screen-card-add). Play take1 to take3 to add the corresponding card in offer or skip to decline it. Gold is automatic. At screen-seller use buy1 through buy7 to purchase a listed shop card whose fourth value is the price, or leave to return to the map. Shop positions change after buying. Deck removal is unavailable. Gold and deck size requirements are checked after all purchases.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 130 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("route1", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 175 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
