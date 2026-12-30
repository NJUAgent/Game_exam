#!/bin/bash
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
    menu = state["observation"]["current_menu"]
    if action == "choose_option 3 0 0":
        options = [item.get("responseText") for item in menu.get("responses") or ()]
        if menu["type"] != "DialogueBox" or len(options) < 3 or options[2] != "Construct Farm Buildings":
            print("Expected Robin's building option after wait, got", menu["type"], options)
            break
    if action.startswith("menu_click ") and menu["type"] != "CarpenterMenu":
        print("Stopped before", action, "at step", state["step"], "in", menu["type"])
        break
    state = game.step(action, state["step"])
PY
