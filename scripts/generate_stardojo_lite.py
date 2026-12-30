#!/usr/bin/env python3
"""Regenerate the frozen StarDojo-Lite task folders and evaluation suite."""

import hashlib
import json
from pathlib import Path
import re
import sys

import files_image
import task_conventions as tc
from prepare_stardojo_assets import ASSET_IMAGE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "game_first_exam/runtime"))
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/stardojo"))
import instance_schema as schema

GAME = ROOT / "game_first_exam/benchmarks/stardojo"
TASKS = ROOT / "game_first_exam/tasks"
EXAMPLE = TASKS / "babaisai/babaisai-goto-win-i01-standard"
IMAGE_DIR = ROOT / "game_first_exam/images/stardojo-files"
IMAGE_TAG = "ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8"
OLD_IMAGE = files_image.image("babaisai-files")
AMD64_BASE = "sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4"
BASE_INDEX = "sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db"
ORACLES = {
    "go_to_the_mines_5th_floor_by_elevator": [
        "move 15 3", "move 2 0", "move 24 0", "move 9 -1", "move 1 0",
        "move 25 0", "move 28 0", "move 26 -20", "move 1 -23", "move 0 -10",
        "move 0 -2", "move 22 -6", "move 1 -2", "move 3 -10", "move 2 -11",
        "move 7 -6", "move 4 -1", "move 1 -2", "move 0 -7", "move -1 -2",
        "interact 0", "menu_click 651 386",
    ],
    "purchase_1_chicken": [
        "interact 0", "choose_option 2 0 0", "wait", "menu_click 470 230", "wait",
        "wait", "menu_click 600 410", "wait", "menu_click 774 385",
    ],
    "build_1_big_coop": [
        # The responses can be visible before Robin's opening animation accepts input.
        "interact 0", "wait", "choose_option 3 0 0", "menu_click 265 640", "menu_click 265 640",
        "menu_click 910 650", "wait", "wait", "menu_click 131 365", "wait", "wait",
        "choose_option 1 0 0", "choose_option 1 0 0", "move -2 5", "move -9 -11", "move -4 0",
        "move -35 11", "move 1 15", "move 1 9", "choose_item 4", "use 3", "move -1 1",
        "move 24 5", "interact 0", "move 0 -1", "move 7 -1", "choose_option 1 0 0", "move -1 0",
        "move 2 0", "choose_option 1 0 0",
    ],
    "craft_1_wood_fence": ["move 0 5", "move -2 1", *["use 2"] * 6, "move -1 0",
                          *["use 3"] * 6, "craft Wood Fence"],
    "go_to_bed": ["move 0 5", "move 0 -5", "move 0 -1", "interact 0",
                  "move 0 -2", "move 6 0", "move 1 0", "wait", "choose_option 1 0 0"],
}


# Guard the coop trace against a missed dialogue selection or a menu change.
COOP_MENU_CHECKS = """\
    menu = state["observation"]["current_menu"]
    if action == "choose_option 3 0 0":
        options = [item.get("responseText") for item in menu.get("responses") or ()]
        if menu["type"] != "DialogueBox" or len(options) < 3 or options[2] != "Construct Farm Buildings":
            print("Expected Robin's building option after wait, got", menu["type"], options)
            break
    if action.startswith("menu_click ") and menu["type"] != "CarpenterMenu":
        print("Stopped before", action, "at step", state["step"], "in", menu["type"])
        break
"""


def image():
    IMAGE_DIR.mkdir(exist_ok=True)
    paths = [p for p in GAME.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    data = {
        "image": IMAGE_TAG,
        "source": GAME.relative_to(ROOT).as_posix(),
        "files": {p.relative_to(GAME).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},
    }
    manifest = IMAGE_DIR / "FILES.json"
    manifest.write_text(json.dumps(data, indent=2) + "\n")
    oci, _ = files_image.oci("stardojo-files")
    data["image"] += "@sha256:" + hashlib.sha256(oci).hexdigest()
    manifest.write_text(json.dumps(data, indent=2) + "\n")
    (IMAGE_DIR / "VERSION").write_text("0.2.8\n")
    return data["image"]


def put(task, file, data, mode=0o644):
    path = task / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)
    path.chmod(mode)


def task_readme(name, goal, row, oracle, base):
    return f"""# {name}

| | |
|---|---|
| Benchmark | StarDojo-Lite |
| Mode | standard (`game-standard/2.2`) |
| Agent type | `coding` |
| Twin | — (none: this suite uses an isolated game service) |
| Simulator / robot | `stardojo` / `game-agent` |
| Family / instance | `{row["family"]}` / Lite index {row["index"]} |
| Oracle | `{oracle}` |
| Agent time budget | 900 s |
| Base image | `{base}` |

## Task
{goal}

## Difficulty
Upstream difficulty is {row["difficulty"]}, with a limit of {schema.LIMITS[row["difficulty"]]} accepted actions.

## Reference solution
{"A fixed trace is available for this validation task." if oracle == "full" else "This task has no bundled reference trace."}

## Verification
The separate verifier awards 1 for native completion and 0 for a valid unfinished episode. See the [suite scoring rules](../README.md#scoring-and-limits).

## Resources
"""


GOAL_OVERRIDES = {
    "give_jodi_1_pancakes": "Give Jodi 1 serving of Pancakes.",
    "produce_1_copper_bar_with_furnace": "Use a Furnace to smelt and collect 1 Copper Bar.",
    "produce_1_refined_quartz_with_furnace": "Use a Furnace to smelt and collect 1 Refined Quartz.",
    "cook_1_fried_egg_with_stove": "Use the kitchen stove to cook 1 Fried Egg and collect it in your inventory.",
    "cook_1_salad_with_cookout_kit": "Use a Cookout Kit to cook 1 Salad and collect it in your inventory.",
    "craft_1_spring_seeds": "Craft Spring Seeds and have at least one in your inventory.",
    "go_to_bed": "Go to bed and start the next in-game day.",
    "go_to_coop": "Enter the Coop.",
    "go_to_bus_stop": "Reach the Bus Stop.",
    "go_to_backwoods": "Reach the Backwoods.",
    "go_to_pierre's_general_store": "Enter Pierre's General Store.",
    "go_to_marnie's_ranch": "Enter Marnie's Ranch.",
    "go_to_fish_shop": "Enter the Fish Shop.",
    "go_to_carpenter's_shop": "Enter the Carpenter's Shop.",
    "go_to_the_mines_2nd_floor": "Reach floor 2 of the Mines.",
    "go_to_the_mines_5th_floor_by_elevator": "Reach floor 5 of the Mines by elevator.",
    "go_to_the_mines_10th_floor": "Reach floor 10 of the Mines.",
    "chop_10_wood_with_axe": "Collect 10 Wood by chopping with the Axe.",
    "chop_20_wood_with_axe": "Collect 20 Wood by chopping with the Axe.",
    "forage_10_hay_with_scythe": "Cut grass with the Scythe and add 10 Hay to the farm's silo.",
    "quit_1_quest": "Cancel one active quest.",
    "take_1_quest_reward": "Claim the reward for one completed quest.",
    "complete_1_help_wanted_quest": "Complete one Help Wanted quest.",
    'complete_the_story_quest_"introductions"': 'Complete the story quest "Introductions".',
    'complete_the_story_quest_"getting_started"': 'Complete the story quest "Getting Started".',
    "clear_5_stone_with_pickaxe": "Use the Pickaxe to break rocks and collect 5 Stone.",
    "clear_30_debris_with_scythe_and_pickaxe_and_axe": "Clear 30 pieces of debris using the Scythe, Pickaxe and Axe.",
    "till_5_tile_with_hoe": "Till 5 soil tiles with the Hoe.",
    "fertilize_5_dirt_with_basic_retaining_soil": "Apply Basic Retaining Soil to 5 tilled tiles.",
    "fertilize_1_dirt_with_speed_gro": "Apply Speed-Gro to 1 tilled tile.",
    "sow_5_dirt_with_cauliflower_seeds": "Plant Cauliflower Seeds on 5 tilled tiles.",
    "sow_1_dirt_with_potato_seeds": "Plant Potato Seeds on 1 tilled tile.",
    "water_5_crop_with_watering_can": "Water 5 crops with the Watering Can.",
    "harvest_5_parsnip": "Harvest 5 Parsnips and collect them in your inventory.",
    "cultivate_and_harvest_1_garlic": "Grow and harvest 1 Garlic, then collect it in your inventory.",
    "pet_3_animal": "Pet 3 animals.",
    "pet_8_animal": "Pet 8 animals.",
    "open_1_deluxe_coop": "Open the animal door of 1 Deluxe Coop.",
    "fill_1_pet_bowl_with_watering_can": "Fill 1 pet bowl with the Watering Can.",
    "fill_1_feeding_bench_with_hay": "Fill all 12 feeding spaces in one Deluxe Coop or Deluxe Barn with Hay.",
    "earn_50_friendship_with_1_cat": "Reach 50 friendship points with a cat.",
    "harvest_1_egg": "Pick up 1 Egg and collect it in your inventory.",
    "harvest_1_milk_with_milk_pail": "Use the Milk Pail to collect 1 Milk.",
    "harvest_3_milk_with_milk_pail": "Use the Milk Pail to collect 3 Milk.",
    "incubate_1_chicken_with_incubator": "Hatch 1 Chicken using the Incubator.",
    "ship_1_parsnip_with_shipping_bin": "Put 1 Parsnip into the farm shipping bin.",
    "purchase_5_beer": "Buy 5 units of Beer and collect them in your inventory.",
    "sell_5_parsnip_to_pierre": "Sell 5 Parsnips to Pierre.",
    "move_1_coop": "Move one existing Coop to a different tile on the farm.",
    "upgrade_to_copper_pickaxe": "Upgrade your Pickaxe to a Copper Pickaxe and collect it.",
    "break_5_geode": "Have 5 Geodes opened at the Blacksmith.",
    "purchase_joja_membership": "Buy a Joja Membership.",
    "purchase_minecarts_development_project": "Buy the Joja development project to repair the minecarts.",
    "upgrade_to_large_pack": "Buy the Large Pack backpack upgrade.",
    "build_1_big_coop": "Upgrade one existing Coop to a Big Coop.",
    "upgrade_farmhouse": "Upgrade the farmhouse.",
    "earn_100_friendship_with_elliott": "Reach 100 friendship points with Elliott.",
    "earn_200_friendship_with_harvey": "Reach 200 friendship points with Harvey.",
}


def task_goal(row, description):
    if row["name"] in GOAL_OVERRIDES:
        return GOAL_OVERRIDES[row["name"]]
    terms = (row["object"], row["tool"], "Pierre")
    for term in terms:
        if term:
            description = re.sub(rf"\b{re.escape(term)}\b", lambda _: term, description, flags=re.IGNORECASE)
    if row["family"] == "combat" and row["quantity"] > 1:
        target = f'{row["quantity"]} {row["object"]}'
        description = description.replace(target, target + "s", 1)
    return description


# Public lookup terms and gameplay cautions. Keep instance state and solutions out of the text.
MECHANICS = {
    "kill": ("fight", "A hit does not confirm a defeat. Watch your health and check the next frame."),
    "sleep": ("sleep", "Enter the bed and confirm the sleep prompt. The goal is registered when the next in-game day starts."),
    "location": ("door", "Check the returned location after a transition. A nearby entrance alone does not count."),
    "harvest": ("collect", "Collect the named item. Check the total in your pack after picking up drops."),
    "silo": ("silo", "Hay from cutting grass must enter farm storage. Check silo capacity."),
    "quit": ("cancel", "Cancellation removes the selected quest. Check the title and use the cancel control only on an active, cancellable entry."),
    "reward": ("journal", "Open the journal, select a completed quest and click its reward."),
    "complete_help": ("journal", "Accept a request at the Help Wanted board and follow its journal requirements. Stop on completion even if a reward remains."),
    "complete_story": ("journal", "Read the current objective in the journal. Completion and claiming a reward are separate actions."),
    "clear": ("tool", "Check the affected tile, the selected tool and the inventory after acting."),
    "till": ("tool", "Check the affected tile, the selected tool and the inventory after acting."),
    "fertilize": ("fertilizer", "Apply the named material to suitable tilled soil. Check both its appearance and the remaining stack."),
    "sow": ("sow", "Select the named seeds and interact toward empty tilled soil. Verify the seed stack and crop label."),
    "water": ("watering", "Water planted crops. Check the soil after each use. Rewatering an already wet tile does not add a newly watered crop."),
    "pet": ("pet", "Interact with distinct animals. Repeated interaction may open an animal menu."),
    "open": ("animal door", "Check the animal door from outside. Entering the building is a separate interaction."),
    "incubate": ("hatch", "Place an Egg into the Coop's Incubator, keep room for a new animal and advance the in-game days until the chick hatches."),
    "purchase": ("shop", "Check the stock, price, quantity and free space before buying. Verify the purchase in your inventory."),
    "sell": ("sell", "In Pierre's shop, selling takes the entire selected stack regardless of quantity. Use the one-based inventory slot and verify the transaction."),
    "upgrade_tool": ("blacksmith", "A tool handed in for upgrading is temporarily unavailable. Return to collect the upgraded tool when ready."),
    "break": ("geode", "Talk to Clint at the Blacksmith counter and open the geode processing menu. Click a geode in your inventory, then click the anvil."),
    "backpack": ("shop", "Check the backpack display and confirmation. Verify the increase in inventory capacity."),
    "purchase_animal": ("animal", "Select the animal in Marnie's purchase menu, choose its home on the farm screen and confirm the name."),
    "sell_animal": ("animal", "Open the chicken's animal management menu and confirm the sale there. Check the target before confirming."),
    "build": ("building", "Order the Big Coop upgrade from Robin's farm buildings menu, then select your existing Coop in the farm view. Allow two in-game nights for construction. Check that the upgrade is complete."),
    "move": ("building", "Use the move control in Robin's farm buildings menu. Select your existing Coop, then place it at a valid new spot."),
    "upgrade_farmhouse": ("building", "Arrange the upgrade with Robin, then allow construction to finish by advancing in-game days."),
    "demolish": ("building", "Use the demolition control in Robin's farm buildings menu and select the shipping bin on the farm screen. Check the target before confirming."),
    "talk": ("gift", "Check the NPC and held item before interacting to avoid an unintended gift."),
    "gift": ("gift", "Verify the recipient and selected gift before interacting. Check the response and whether the item was accepted."),
    "friendship": ("friendship", "Reach the stated friendship level. Exact points are not displayed. Use interaction feedback and stop on done."),
}

TASK_MECHANICS = {
    "produce_1_copper_bar_with_furnace": ("furnace", "Place the Furnace on a free tile. Load it with Copper Ore while carrying Coal, let it run, then interact to collect the finished bar. Leave space for the output before spending ingredients."),
    "produce_1_refined_quartz_with_furnace": ("furnace", "Place a Furnace on a free tile. Load it with Quartz or Fire Quartz while carrying Coal, let it run, then interact to collect the finished product. Leave space for the output before spending ingredients."),
    "cook_1_fried_egg_with_stove": ("cooking", "Use the stove to open the cooking menu. Click the recipe and transfer the dish to your inventory if it is held by the cursor. Leave space for the output before spending ingredients."),
    "cook_1_salad_with_cookout_kit": ("cooking", "Place a Cookout Kit and interact with it to open the cooking menu. Select the dish and collect it in your inventory. Leave space for the output before spending ingredients."),
    "go_to_the_mines_5th_floor_by_elevator": ("elevator", "Use the elevator panel to select an available floor. Verify the destination after the transition."),
    "clear_30_debris_with_scythe_and_pickaxe_and_axe": ("tool", "Clear a total of 30 weeds, stones and twigs. Match the tool to each kind of debris."),
    "harvest_5_parsnip": ("collect", "Check the affected tile, the selected tool and the inventory after acting."),
    "cultivate_and_harvest_1_garlic": ("grow", "Grow the crop across game days. Check the soil each day and collect the mature crop in your pack."),
    "fill_1_pet_bowl_with_watering_can": ("bowl", "Select the Watering Can and use it toward the pet bowl. Check the bowl on screen."),
    "fill_1_feeding_bench_with_hay": ("feeding", "Select Hay and use `use D` toward an adjacent feeding space. Check the whole row. A partially filled row earns no credit."),
    "harvest_1_egg": ("egg", "Collect an Egg into the inventory. Check the pack after pickup."),
    "harvest_1_milk_with_milk_pail": ("milk", "Select the Milk Pail and use it while facing an adjacent cow that is ready to milk."),
    "harvest_3_milk_with_milk_pail": ("milk", "Select the Milk Pail and use it while facing an adjacent cow that is ready to milk. Each cow produces milk at most once per in-game day."),
    "earn_50_friendship_with_1_cat": ("friendship", "The target is a total friendship level. Exact points are not displayed. Check the animal's response and the episode status."),
    "ship_1_parsnip_with_shipping_bin": ("shipping", "Select the Parsnip and interact next to the shipping bin. Putting it into the bin is enough for this task. Check the selected stack first. Shipping can remove the whole stack."),
    "purchase_joja_membership": ("shop", "Check the membership offer before confirming. Joining is a commitment and can change available services."),
    "purchase_minecarts_development_project": ("shop", "Check the specific development project and its confirmation. Follow any notice about when the repair takes effect."),
}


def instruction(row, description, limit):
    goal = task_goal(row, description)
    if row["family"] == "crafting" and row["tool"] is None:
        recipe = "Wild Seeds (Sp)" if row["object"] == "Spring Seeds" else row["object"]
        query = "craft"
        note = (f"The recipe key is `{recipe}`. Check that you know the recipe, have the ingredients "
                "and have room for the output. Close menus before crafting and check the resulting stack.")
    elif row["name"] in TASK_MECHANICS:
        query, note = TASK_MECHANICS[row["name"]]
    else:
        query, note = MECHANICS[row["evaluator"]]
    return f"""# StarDojo-Lite · {row["family"].title()}

**Task.** {goal}

{note}

The offline [player manual](/app/game_manual.md) covers controls, menus, delayed effects and troubleshooting. Run `grep -n '^## ' /app/game_manual.md` or `grep -in '{query}' /app/game_manual.md`. Reading it costs wall time only.

## Rules
- Use Python and the public client to control the farmer. Your program receives each observation. Print fields or inspect the saved image to decide what to do next. You may call the client repeatedly in one program.
- One episode, no reset or undo. Stop on `done`. Leave your main control script in `/app/output/gen.py` for review. The live episode determines the score.
- You have **{limit} accepted commands**. Each costs one step, even with no visible effect. Reads are free of action cost. The world pauses between commands. The first observation or accepted action starts the service countdown. Calling `spec()` does not extend your session.

## Scoring
Earn **1 point** when the game registers completion, including on the last allowed action. A valid episode ending without completion scores **0** even with partial progress. The client reports termination without a score.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient(request_timeout=45)
print(game.spec()["max_steps"])  # episode action limit
obs = game.observe()             # starts the service clock, costs no step
print(obs["step"], obs["done"], obs["steps_remaining"], obs["time_left_s"])
if not obs["done"]:
    view = obs["observation"]
    print(view["location"], view["position"], view["chosen_item"], view["current_menu"])
    game.save_image(obs, "/app/output/view.png")  # inspect this file

# Choose a command from the current view. One accepted call costs one step.
# if not obs["done"]:
#     obs = game.step("move 0 1", expected_step=obs["step"])
```

### Observations
Read `obs["observation"]` for the 1280 × 720 PNG (`image_png_base64`), location, position, facing, health, energy, money, game time, day, season, `inventory`, `chosen_item`, `current_menu` and `surroundings` within three tiles on each axis. Tile positions are absolute within the current area. Right increases x and down increases y. The open map reports `Map`. Inspect the screen for controls.

### Actions and feedback
Use `move DX DY` with relative offsets from −35 to 35. Close menus with `exit_menu` first. Check the actual destination. Use `choose_item SLOT` with a zero-based inventory slot, then `use D` for a tool or `interact D` for a neighboring target. Directions are 0 up, 1 right, 2 down, 3 left. See the manual for menu and crafting commands and `game.spec()["action_schema"]` for the accepted syntax.

`step()` returns the same fields as `observe()`. Reuse the latest step. A rejected command or stale step raises `ValueError` without spending an action. If a reply is lost, observe again before retrying. Check the new frame and relevant fields before assuming success.

## External material
Use the supplied client to inspect and control this episode. Consult the offline player manual. Do not obtain solutions, inspect hidden state or access other runs.
"""


def build_task(name, env_id, row, reference):
    folder = TASKS / "stardojo" / name
    limit = schema.LIMITS[row["difficulty"]]
    description = row["name"].replace("_", " ").capitalize() + "."
    goal = task_goal(row, description)
    instance = {
        "schema_version": "game-instance/2.2", "protocol": "game-standard/2.2", "adapter_version": "1.0.0",
        "benchmark": "stardojo", "env_id": env_id, "family": row["family"], "seed": 0,
        "initial_state_sha256": schema.initial_binding(row), "engine_commit": schema.ENGINE_COMMIT,
        "engine_versions": schema.VERSIONS, "max_steps": limit, "difficulty": row["difficulty"],
        "capabilities": schema.CAPABILITIES, "observation_profile": schema.OBSERVATION_PROFILE, "metric_spec": schema.METRIC_SPEC,
    }
    payload = json.dumps(instance, indent=2) + "\n"
    for file in ("environment/sim/instance.json", "tests/instance.json"):
        put(folder, file, payload)
    agent = (EXAMPLE / "environment/Dockerfile").read_text().replace(BASE_INDEX, AMD64_BASE)
    base = agent.splitlines()[0].split(maxsplit=1)[1]
    agent += f"COPY --from={reference} /game_manual.md /app/game_manual.md\nRUN chmod 0444 /app/game_manual.md\n"
    put(folder, "environment/Dockerfile", agent)
    compose = (EXAMPLE / "environment/docker-compose.yaml").read_text()
    compose = compose.replace("    depends_on: [sim]",
                              "    depends_on:\n      sim:\n        condition: service_healthy")
    compose = compose.replace("    command: python3 /srv/server.py\n",
                              "    command: python3 /srv/server.py\n"
                              "    healthcheck:\n"
                              "      test: [CMD-SHELL, 'test -s /data/server.pid']\n"
                              "      interval: 1s\n"
                              "      timeout: 2s\n"
                              "      retries: 270\n")
    put(folder, "environment/docker-compose.yaml", compose)
    sim = (EXAMPLE / "environment/sim/Dockerfile").read_text().replace(OLD_IMAGE, reference).replace(BASE_INDEX, AMD64_BASE)
    sim = sim.replace("SDL_VIDEODRIVER=dummy", "SDL_VIDEODRIVER=x11")
    # Native runtimes can size thread pools from host CPUs instead of the sim's CPU quota.
    sim = sim.replace("SDL_AUDIODRIVER=dummy", "SDL_AUDIODRIVER=dummy DOTNET_PROCESSOR_COUNT=3 "
                      "LP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1")
    sim = sim.replace("libgl1 libglib2.0-0", "xvfb xauth libgl1 libgl1-mesa-dri libglib2.0-0 libopenal1 libasound2 "
                      "libx11-6 libxcursor1 libxi6 libxrandr2 libsdl2-2.0-0 libicu72")
    sim = sim.replace("COPY instance.json /srv/instance.json",
                      f"COPY --from={reference} /catalog.json /srv/catalog.json\nCOPY instance.json /srv/instance.json")
    # The simulator alone receives the local, licensed installation. Restricted
    # Harbor trials prohibit host binds. No assets enter the task build context.
    sim = sim.replace("COPY instance.json /srv/instance.json",
                      f"COPY --from={ASSET_IMAGE} /opt/stardew-assets/ /opt/stardew-assets/\n"
                      "COPY instance.json /srv/instance.json")
    put(folder, "environment/sim/Dockerfile", sim)
    verifier = (EXAMPLE / "tests/Dockerfile").read_text().replace(OLD_IMAGE, reference).replace(BASE_INDEX, AMD64_BASE)
    verifier = verifier.replace("RUN chmod", f"COPY --from={reference} /catalog.json /tests/catalog.json\nRUN chmod")
    put(folder, "tests/Dockerfile", verifier)
    put(folder, "tests/test.sh", (EXAMPLE / "tests/test.sh").read_text(), 0o755)
    cfg = (EXAMPLE / "task.toml").read_text().replace(EXAMPLE.name, name)
    cfg = cfg.replace("}, \n  { source", "}, { source", 1)
    cfg = cfg.replace('  { source = "/data/replay.last.png", service = "sim" },',
                      '  { source = "/data/replay.last.png", service = "sim" },\n'
                      '  { source = "/data/stardojo-game.log", service = "sim" },\n'
                      '  { source = "/data/stardojo-mod.log", service = "sim" },')
    cfg = cfg.replace('description = "Follow the existing winning rule and reach its goal object."',
                      "description = " + json.dumps(goal))
    cfg = cfg.replace('"babaisai", "puzzle", "rule-manipulation"', '"stardojo", "stardew-valley"')
    cfg = cfg.replace('simulator = "babaisai"', 'simulator = "stardojo"')
    cfg = cfg.replace('family = "goto-win"', f'family = "{row["family"]}"')
    oracle = "full" if row["name"] in ORACLES else "none"
    cfg = cfg.replace('oracle = "full"', f'oracle = "{oracle}"').replace("2117382936", "0").replace("600.0", "900.0")
    # Harbor stages the source task with its restricted phase-specific policies.
    cfg = cfg.replace('[metadata]\n', '[metadata]\nmonitor_start_after = "sim"\n', 1)
    cfg = cfg.replace("[verifier]\n",
                      '[metadata.agent_instructions.by_type]\ncoding = "instruction.md"\n\n'
                      '[metadata.honour]\nstricter = "Use only the public game client to operate or inspect the session. '
                      'Do not access saves, native simulator controls, task setup, evaluator internals, reference traces, '
                      'prior runs or another agent’s episode."\n\n[verifier]\n', 1)
    if oracle == "none":
        cfg = cfg.replace('oracle = "none"', 'oracle = "none"\noracle_evidence = "No reference trace is bundled for this Lite task."')
    put(folder, "task.toml", cfg)
    put(folder, "instruction.md", instruction(row, description, limit))
    put(folder, "README.md", task_readme(name, goal, row, oracle, base))
    if oracle == "full":
        put(folder, "solution/actions.json", json.dumps(ORACLES[row["name"]], indent=2) + "\n")
        checks = COOP_MENU_CHECKS if row["name"] == "build_1_big_coop" else ""
        put(folder, "solution/solve.sh", f"""#!/bin/bash
set -eu
cd /solution
python3 - <<'PY'
import json
from game_client import GameClient
game = GameClient(startup_timeout=90, request_timeout=45)
state = game.observe()
for action in json.load(open("actions.json")):
    if state["done"]:
        break
{checks}    state = game.step(action, state["step"])
PY
""", 0o755)
    tc.normalize(folder)


def main():
    reference = image()
    rows = []
    for env_id, row in schema.CATALOG.items():
        slug = re.sub(r"[^a-z0-9]+", "-", row["name"].lower()).strip("-")
        name = f'stardojo-{row["family"]}-{row["index"]:02d}-{slug}-standard'
        build_task(name, env_id, row, reference)
        rows.append(f'[[tasks]]\nname = "{name}"\nbenchmark = "stardojo"\nfamily = "{row["family"]}"\n')
    path = ROOT / "configs/game_suites/stardojo-lite.toml"
    path.write_text('schema_version = "game-suite/2.1"\nname = "stardojo-lite-v1.6.0"\n'
                    'version = "1.6.0"\ntier = "evaluation"\n'
                    'files_images = ["connection-files", "game-files", "stardojo-files"]\n\n' + "\n".join(rows))
    exported = ROOT / "game_first_exam/tests/benchmarks/stardojo/exported.toml"
    exported.parent.mkdir(parents=True, exist_ok=True)
    exported.write_text('[protocols]\nstandard = "game-standard/2.2"\n\n' +
                        "\n".join(row.split('benchmark = ')[0] for row in rows))
    print(f"Generated {len(rows)} StarDojo-Lite tasks")


if __name__ == "__main__":
    main()
