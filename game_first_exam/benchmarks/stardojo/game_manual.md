# StarDojo-Lite | Player manual

Use the public Python client for this episode. Read the task for the exact goal, budget and any required tool, person or destination. All sections apply to the same action-stepped mode. Reading this file spends wall time but no action and does not advance the game.

Search with `grep -in 'chest' /app/game_manual.md` or list sections with `grep -n '^## ' /app/game_manual.md`. Read a range with `sed -n '1,35p' /app/game_manual.md`.

## 1. What changed after a command?

Use `game.spec()` to inspect `action_schema` and `max_steps`. Use `game.status()` for just `step` and `done`. Use `game.observe()` for the current snapshot. These reads cost no actions. The first observation or accepted command starts the game-service countdown. Check the separate agent deadline in the task.

| Result | What to check |
|---|---|
| `done` is true | Stop. Both success and a limit can end the episode. The client gives no live score or private progress counter. |
| `step` increased | The game accepted the command. Verify the effect using the new image and fields. A blocked move, ineffective tool use or missed click still costs one step. |
| `ValueError` | Check syntax, the current step and whether the episode is still open. Rejected commands cost no step. A stale request may follow an earlier accepted action. |
| Timeout or lost response | Read a fresh snapshot before acting. Check the step, menu and inventory before repeating any purchase, sale, gift or click. |
| Nothing changes on repeated reads | The world is paused. Use an appropriate action to advance play. `wait` costs one step and allows brief progress. It has no fixed conversion to in-game minutes. |

For each action call `game.step(command, expected_step=obs["step"])` and use the returned snapshot as the new `obs`. Stop a loop on `done`, an unexpected menu, a location change or a failed precondition. Do not assume a whole batch succeeded.

## 2. Where am I? Map, doors and movement

The image is a 1280 × 720 PNG. Save the latest snapshot with `game.save_image(obs, "/app/output/view.png")` and inspect the file. The client returns data to your program. Print the fields you need from `obs["observation"]`.

- `location` identifies the current area. `position` is an absolute tile pair [x, y] within it. Right increases x, down increases y. Coordinates from different areas are unrelated.
- `surroundings` covers at most three tiles on each axis around the player, clipped at edges. Entries have absolute positions and may have `object_at_tile`, `terrain_at_tile`, `building_info`, `debris_at_tile`, `furniture_at_tile`, `crop_at_tile.seed_name` or `npc_name`. Missing labels do not guarantee a clear path. Use the image for doors, enemies, animals and visual changes.
- `move DX DY` requests a relative displacement. Both offsets are integers from −35 to 35. Routing may end nearby, stop early or enter a new area. Compare the returned location and position before another move.
- Stand one tile beside an interactive target and face it with `interact D`. For a door, approach its entrance and interact toward it. A boundary crossing may trigger during movement. Read any message if entry fails.
- `open_map` displays the map. Inspect the screenshot and close it with `exit_menu` before walking. The open map reports `current_menu.type` as `Map`. Close any other menu before opening the map. Movement with a menu open spends a step without walking. Check the screen again after closing.

## 3. Which item and direction will I use?

| Command | Meaning |
|---|---|
| `choose_item SLOT` | Select a zero-based inventory slot. Syntax allows 0–35. Only slots in your current pack exist. Check the selected item before acting. |
| `use D` | Face that way and use the selected tool or usable item. A tool can consume energy. |
| `interact D` | Face that way and interact with an adjacent target. The held item can change the effect, including planting, gifting or shipping. |
| `attach_item SLOT` | Attach a compatible inventory item to the selected tool. Use a valid zero-based slot. A swap can return an old attachment. Check the inventory afterward. |
| `unattach_item` | Remove an attachment from the selected tool and return it to the pack. Close menus and leave at least one empty slot. A full pack or a tool without a removable attachment has no effect. |

Directions for `use` and `interact` are 0 up, 1 right, 2 down, 3 left. `facing_direction` describes the player's facing. Close menus before using tools, interacting in the world or crafting.

`inventory` is ordered. Read `Name` and `Quantity` with that capitalization. Empty slots can have null values. `chosen_item.index` and `chosen_item.currentitem` describe the selection. Before producing or collecting items, leave room for the output. Afterward, compare totals across all matching stacks. A dropped item or an item on the cursor may still need collecting.

## 4. Which menu command applies?

Read `current_menu.type` and the image together. Text may appear in `message`, `dialogues` or the screenshot. `exit_menu` requests closure. Resolve a confirmation or a held item first. Some interactions open another page.

`choose_option INDEX QUANTITY DIRECTION` requires three integers. Syntax permits INDEX 0–250, QUANTITY 0–999 and DIRECTION 0 or 1. Use only entries present in this menu. Zero for INDEX requests closure. The last parameter selects the transaction direction.

| Context | INDEX | QUANTITY | DIRECTION |
|---|---|---|---|
| Dialogue | 1-based response in `responses`, read `responseText`. Use 1 to advance plain dialogue | 0 | 0 |
| Buy in a regular shop | 1-based stock order in `shopmenudata` | Positive number to buy | 0 |
| Sell in a regular shop | 1-based player inventory slot | Ignored. **The whole stack is sold.** | 1 |
| Take from a chest | Zero-based chest slot in `itemsinchest` | Positive amount | 0 |
| Put into a chest | Zero-based player slot | Positive amount | 1 |

The chest command reserves index 0 for closing, so source slot 0 cannot be transferred through this command. Recheck both inventories after a transfer. Contents may shift or fit only partly. Before a purchase, check the displayed cost, money, quantity and free space. Structured shop entries can include `name` and `price`. That value can differ from the purchase price. Read the screen before committing and confirm the actual cost afterward.

Use `menu_click X Y` for visible controls in the mine elevator, carpenter, animal purchase and management, naming, quest journal, bulletin board, cooking, geode processing and letter menus. Use original screenshot pixels from the upper left, x 0–1279 and y 0–719. If you resized the image, convert back to the original scale. Inspect the next frame before clicking again. A click outside an active control can spend a step with no effect.

## 5. How do time, sleep and delayed effects work?

`time` is an in-game HHMM string, e.g. `"600"` means 06:00. Check `day` and `season` too. `health`, `energy` and `money` are numeric strings. Watch health in combat and energy when working. Game time, action count and wall time measure different things.

Enter the bed and confirm the sleep prompt to advance a day. Check the new day or season and the screen. Advancing a day can change available services, crop growth, animal production and construction progress. A shop may be closed or its counter unattended. Read signs and dialogue. An order can be accepted while its result is still pending. Polling alone cannot complete it.

## 6. How do I work the land and collect resources?

- Use a Hoe to till suitable soil, a Pickaxe to break rocks, an Axe to chop wood and a Scythe to cut weeds or grass. Select the tool and check the targeted tile afterward. Clearing an obstacle and collecting its drops are separate effects.
- For a fertilizer or soil amendment, select the material and apply it to suitable tilled soil. Check the soil appearance and the quantity consumed. Occupied or already treated tiles may reject it.
- To sow, select seeds and `interact` toward empty tilled soil. Check the crop label and seed stack. Use a Watering Can on the planted tile. Inspect soil color. Watering twice on one day does not provide another day of growth. Refill the can at water when needed.
- Crops grow across game days. Check maturity visually and interact to collect ready produce. Confirm the named harvest in the pack. The nearby seed label alone does not indicate maturity.
- For forage, approach the visible item and interact. For digging or mining, use the specified tool and collect the resulting item. Grass cut for a silo contributes to farm storage. Check the silo and available capacity when relevant.

## 7. How do I make, smelt or cook something?

- **Crafting** uses `craft RECIPE` with the learned English recipe key and ingredients in the inventory. Close other menus first. The task supplies the key for a direct crafting goal. Preserve spaces and punctuation. If no product appears, check the exact key, ingredients, learned recipe and free space. The action can consume ingredients before the output fits.
- **Furnace** processing requires a placed furnace, suitable input and fuel. Carry Coal, select the input and interact with the furnace. Check for processing, let game time advance and collect the finished item when ready. Check the resulting inventory.
- **Cooking** requires a working stove or placed Cookout Kit and the ingredients for the chosen dish. Interact to open cooking, inspect the recipe and click its control. Move a dish held by the cursor into an available slot. Check that the dish is in your pack.

## 8. How do I explore mines and fight?

Read the current area after stairs, ladders or elevator travel. Interact with the elevator to open its panel. Use a visible available floor button and check the destination. Selecting a button can leave the floor unchanged.

Use the screenshot to identify the requested enemy and select the specified weapon. Face the target and use the weapon within reach. Enemies can move while an action runs. Check health and the new frame. A hit, an enemy moving out of view and a confirmed defeat are different outcomes. The public view has no exact kill counter.

## 9. How do I care for animals and buildings?

- Interact with an animal to pet it. A later interaction can open its management menu. Distinguish the animal door on a coop from the player entrance. Use a Watering Can for the pet bowl. For a feeding space, select Hay and use `use D` toward the adjacent trough. Check the new bundle and the remaining stack. An interaction can leave the space empty. In a Deluxe Coop or Deluxe Barn a full feeding bench has Hay in all 12 spaces.
- Use a Milk Pail toward an adjacent cow ready to give milk. Each cow produces at most once per game day. Check the pack after each attempt. To hatch a chicken, put an Egg into a coop incubator, keep room for the new animal and allow game days to pass.
- In Marnie's animal purchase menu, check the animal, available housing and cost. Choose its home and confirm its name. For a sale, check the animal in the management menu before committing.
- In Robin's building menu, inspect money, materials and the selected building. A move needs a valid new site. Verify placement on the farm view. Confirm the target before demolition. An upgrade order can require multiple nights. Inspect the completed building after time has advanced.

## 10. How do I trade, socialize and manage quests?

- Approach a staffed counter and interact. Inspect the menu before choosing a transaction. For shipping, check the selected item near the bin. Interacting there can deposit the entire shippable stack. A shipping deposit and a sale to a named merchant are different task objectives.
- At the Blacksmith, tool upgrades can require a later visit to collect the upgraded tool. For geodes, enter the processing menu, select a geode and click the anvil. Check what was processed and what remains. For a backpack, membership or development project, check the specific purchase and any follow-up messages.
- To talk, avoid holding an unintended gift. To give a gift, select the requested item, verify who is beside you and interact. Check the response and inventory. Repeated interactions can be subject to daily limits. Exact friendship points and live NPC schedules are unavailable through the client.
- `open_journal` shows quests when no other menu or event blocks it. Use the screenshot to select an entry and read its current objective. Accept Help Wanted requests at the board. Follow the journal for delivery, conversation or other requirements. Completing, claiming a reward and cancelling are distinct operations. Cancellation can remove the task. Check the selected entry before confirming. Stop on `done` even if a separate reward is still available.
