"""Replay one order array per tick via the public player interface."""

from pathlib import Path

from game_client import GameClient

client = GameClient()
state = client.observe()
for orders in Path(__file__).with_name("orders.jsonl").read_text().splitlines():
    if state["done"]:
        break
    state = client.step(orders, expected_step=state["step"])

print("Ticks", state["step"], "winner", state["observation"]["winner"])
