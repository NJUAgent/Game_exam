# CodinGame · Legends of Code & Magic

**Task.** Draft a deck and use it to reduce your opponent's health to zero in the original single-board competition rules.

## Rules

- Each battle reply describes your full turn. Commands resolve in order. A parsed but illegal action is skipped. Malformed output or a timeout can lose the match.
{{condition}}

## Scoring

Average both seat orders on each scheduled seed, then average the seeds. A win, draw or loss earns 1, 0.5 or 0. The draft and battle belong to the same match.

{{client}}

### Observations

Every decision begins with two rows (your player first): health, mana, cards in deck, next rune and draw. Next read opposing hand size and opposing action count. Consume that many action lines, then a card count and the corresponding cards. Each card gives base ID, instance ID, location (0 hand or draft offer, 1 friendly board, -1 enemy board), type (0 creature, 1 green item, 2 red item, 3 blue item), cost, attack, defense, abilities, own health change, enemy health change and cards drawn.

### Actions and feedback

For the first 30 decisions choose `PICK 0`, `PICK 1` or `PICK 2` from three offers. In battle print a semicolon-separated list of SUMMON id, USE id target, ATTACK id target, or PASS. Use instance IDs. Green items target your creatures, red items target enemy creatures and blue items can target enemy creatures or the opposing player (`-1`). Pay mana for cards, keep at most six friendly creatures in play and attack guards before unguarded targets. A creature normally waits one turn after being summoned. See the battle reference for abilities, runes and combat. The opening draft and opening battle response have 1000 ms, other decisions 100 ms.
