# Legends of Code & Magic · Battle reference

## What changes between decisions?

Each player starts at 30 health. After the draft, each side draws from its own deck. Mana refills each turn and its normal maximum grows by one up to 12. The second player starts with an extra card and a temporary mana advantage. The hand limit is eight.

Damage crossing the 25, 20, 15, 10 or 5 health thresholds breaks runes and grants extra draws next turn. Healing does not restore runes. A failed draw from an empty deck reduces health to the next remaining rune, or to zero with none left.

## Which targets are legal?

| Action | Source and target |
| --- | --- |
| SUMMON | A creature in hand. Pay its mana cost and place it on your board, up to six creatures. |
| USE | A green item targets a friendly creature. Red and blue items can target enemy creatures. Blue can also target the opposing player with -1. Pay the item cost once. |
| ATTACK | An eligible friendly creature targets an enemy creature or the opposing player (-1). If any enemy Guard remains, attacks must target a Guard. |
| PASS | No action. A line containing only PASS gives up the turn. |

Resolve actions in order. A parsed but currently illegal action is skipped. A malformed command or a late reply can forfeit the match. The next observation already includes the opponent's intervening actions.

## How is damage resolved?

Creatures fighting each other deal their attack to one another. A creature with no defense left dies. Each creature can attack once per turn, normally starting the turn after it enters play. Item modifiers change attack, defense and abilities. The health-change fields apply to the card's owner and opponent when played. Extra card draws apply on the next turn.

| Letter | Effect |
| --- | --- |
| B | Breakthrough sends excess attacking damage past a defeated defender to its owner. |
| C | Charge permits an immediate attack. |
| D | Drain heals the attacking creature's owner when it deals damage. |
| G | Guard restricts enemy attack targets. |
| L | Lethal destroys a creature dealt positive combat damage by this creature. |
| W | Ward absorbs the next positive damage hit and is then lost. |
