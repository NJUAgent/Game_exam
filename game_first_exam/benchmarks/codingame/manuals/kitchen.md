# Code à la Mode · Kitchen reference

## What can I carry?

Hands hold one item, which can be a dish with several different finished foods. A hyphen joins the components, for example `DISH-ICE_CREAM`. An empty hand or oven reads `NONE`. Three dishes circulate. A delivered dish goes back to the dishwasher. Use the dishwasher with a filled dish to clear its contents. Individual foods cannot be removed from a dish.

An ordinary table can hold one item. Use an empty table to set down what you hold, or pick up its item with empty hands. Compatible items can combine. Chefs exchange items through tables, never directly.

## What do stations produce?

| Input | Station | Result |
| --- | --- | --- |
| Empty hands or finished food | Dishwasher D | A dish if available, carrying any food you held |
| Empty hands or compatible dish | B or I | Blueberries or ice cream |
| Strawberries from S | Chopping board C | CHOPPED_STRAWBERRIES |
| Dough from H | Oven O | CROISSANT |
| Dough from H | Chopping board C | CHOPPED_DOUGH |
| CHOPPED_DOUGH | Blueberries B | RAW_TART |
| RAW_TART | Oven O | TART |

Raw ingredients and intermediate products must be processed before plating. In the oven, dough or raw tart takes ten shared turns to cook. The finished food lasts another ten shared turns before burning. The timer counts down to the next transition. Both chefs' turns advance it.

## Did my action work?

A distant `USE` spends the turn moving closer. Check your next position, held item, occupied tables and oven before assuming an interaction succeeded. The partner may also have changed them. The window takes the dish even if no order matches. Only an exact match earns points. The displayed award falls by one each shared turn. Delivered orders leave the queue.

## When do partners change?

Each pair plays up to 200 alternating turns. Both chefs earn the round's points. A new pairing starts with fresh kitchen state. Keep reading until EOF even if the counter restarts.
