# Win one Silent/A0 run

Play the current Slay the Spire 2 single-player run as The Silent at ascension 0. Native victory scores 1; death or an unfinished run scores 0. There is one attempt and no reset.

## Observe and act

Write and run strategy code using the public Python client. Observations are structured text, without screenshot input. Inspect `observation` for map, deck, HP/gold, relics/potions, hand, enemy intents, rewards, shops and events. `available_actions` changes with the current screen. The draw pile is unordered. Use current native indices and legal targets.

```python
import json
from game_client import GameClient
c = GameClient(request_timeout=90)
print(c.spec())
s = c.observe()
print(json.dumps(s, indent=2))
# When this indexed map choice is available:
# s = c.step(json.dumps({"action":"choose_map_node","option_index":0}), s["step"])
```

Pass a JSON string as the action to `c.step(action, expected_step)`; the result contains `step`, `done` and the next `observation`. A timed-out action may already have executed: inspect state/status and do not blindly repeat it.

| Command | Parameters and observation source |
|---|---|
| `play_card` | `card_index` from `combat.hand`; `target_index` when required, from that card's `valid_target_indices` |
| `choose_map_node` | `option_index` from `map.available_nodes` |
| `choose_event_option`, `choose_rest_option` | `option_index` from `event.options`, `rest.options` |
| `select_deck_card` | `option_index` from `selection.selectable_cards`; `confirm_selection` when available |
| `claim_reward`, `choose_reward_card`, `choose_reward_alternative` | `option_index` from `reward.rewards`, `reward.card_options`, `reward.alternatives` |
| `buy_card`, `buy_relic`, `buy_potion` | `option_index` from the matching `shop` list; check stock and gold |
| `use_potion`, `discard_potion` | `option_index` from `run.potions`; a legal `target_index` when required |
| `choose_treasure_relic` | `option_index` from `chest.relic_options` |
| `resolve_rewards` | optional `option_index`; -1 skips card choice |
| `crystal_sphere_set_tool`, `crystal_sphere_click_cell` | `tool` (`big`/`small`), or `x` and `y` from the current minigame |
| Other listed commands | only `action`; e.g. `end_turn`, `proceed`, `open_chest`, `open_shop_inventory`, `close_shop_inventory`, `remove_card_at_shop`, `skip_reward_cards` |

The game waits for actions at decision points. Native enemy turns and animations finish before the next observation. Console commands, new runs, saving/loading and reset are unavailable.

## Reference context

Condition: full-frozen, migrated to native Harbor coding agents. The scaffold, the same hand-authored skills as mode-a and up to two matching historical episodes are supplied in `reference_context`. Historical examples can be stale; observed native facts take precedence.

## Limits

At most 10,000 accepted gameplay commands. Invalid actions do not advance the game. Stop at `done`. No output file is required; trusted live gameplay determines the score.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
