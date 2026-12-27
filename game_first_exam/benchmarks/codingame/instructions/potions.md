# CodinGame · Potion Brewing

**Task.** Brew potions worth more rupees than the other witch. Learn spells, manage your inventory, and claim valuable orders.

## Rules

- Ingredients have four tiers. Carry at most ten ingredients in total. A cast spends or creates ingredients according to its four signed deltas and exhausts the spell. Rest to restore exhausted spells. Learning an entry costs tier-0 ingredients based on its place in the tome, returns its stored tax up to available inventory space, and adds the spell to your list. Both witches act on each round.
{{condition}}

## Scoring

Add one rupee per remaining tier-1, tier-2 or tier-3 ingredient to your earned rupees. The match ends when a witch has brewed six potions, after 100 rounds, or on a terminal error. A win, draw or loss earns 1, 0.5 or 0. The formal schedule averages over both seat orders.

{{client}}

### Observations

Read the action count, then that many lines of `id type delta0 delta1 delta2 delta3 price tomeIndex taxCount castable repeatable`. `BREW` rows are potion orders, `CAST` rows are your spells, `OPPONENT_CAST` rows belong to the other player, and `LEARN` rows are learnable spells. For recipes, `price` already includes the urgency bonus. The two tome fields give that bonus and its remaining uses. Both players may claim the same order on the same turn. For `LEARN`, pay `tomeIndex` tier-0 ingredients and gain up to `taxCount` back. A 1 in `castable` or `repeatable` means the property holds. Read your inventory and score, then the opponent's inventory and score, each as four ingredient counts followed by rupees.

### Actions and feedback

Print one of `BREW id`, `CAST id`, `CAST id times`, `LEARN id`, `REST`, or `WAIT`. Use the current action ID. A cast needs a ready spell. Multiple casts require a repeatable spell and enough inventory capacity and ingredients at every cast. The first reply has 1,000 ms and subsequent replies have 50 ms.
