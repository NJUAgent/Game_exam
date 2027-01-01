"""Public tool calls into the pinned FM-Bench Solo engine."""
from copy import deepcopy
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from contracts import Transition
from encoding import state_hash
from engine.actions.commands import TOOLS, tool_schemas
from engine.game import Game
from engine.persist.snapshot import state_hash as world_hash
from instance_schema import CAPABILITIES, SCENARIOS, engine_options, validate


def _number(text):
    n = float(text)
    if not math.isfinite(n) or abs(n) > 1e100:
        raise ValueError("numeric argument outside the supported range")
    return n


def parse_call(action):
    """Reject malformed envelopes before the native dispatcher touches game state."""
    data = json.loads(action, parse_float=_number, parse_constant=_number)
    json.dumps(data, ensure_ascii=False).encode("utf-8")
    if (not isinstance(data, dict) or set(data) != {"tool", "args"}
            or not isinstance(data["tool"], str) or data["tool"] not in TOOLS
            or not isinstance(data["args"], dict)):
        raise ValueError("use a tool from spec and a JSON args object")
    args = data["args"]
    if data["tool"] == "advance" and args:
        raise ValueError("advance takes no arguments")
    if any(type(x) is int and abs(x) > 10**100 for x in args.values()):
        raise ValueError("numeric argument outside the supported range")
    return data["tool"], args


def _scenario_rules(case):
    """Keep the pinned manual's gameplay sections and describe the active Solo rules."""
    manual = Path("/opt/fm-bench/rules.md").read_text(encoding="utf-8")

    def section(start, end):
        # Fail if a new upstream manual moves the boundaries of a shared section.
        first = manual.index(start)
        return manual[first:manual.index(end, first)].strip()

    rivals = ("All 15 rivals use the hard policy." if case.opponents == "all-hard"
              else "The rivals include five easy, five medium and five hard managers.")
    if case.survival:
        losses = ("The board sets stricter targets and has less patience. "
                  "The first firing or administration ends your run. No revivals.")
    else:
        losses = manual[manual.index("## Deaths and revival"):].strip()

    return f"""{section("# FM Bench", "## 1. Score")}

## 1. Score

The game combines honors (league titles and top-four finishes), growth in real net worth
and real squad value. Each component has diminishing returns. The financial measures
use season snapshots. Excess cash is discounted. Ending early reduces positive scores.
Stopping before the game ends, including running out of time or submissions, settles
the club as abandoned.

## 2. The world

One division of 16 clubs plays a double round-robin season of 30 matches per club.
{rivals}

{section("- The season runs", "There is a **query budget")}

Each stop allows {case.queries} queries and {case.negotiations} transfer negotiations.
Offers and responses share the negotiation budget. A successful `advance` resets both
budgets. Rejected calls consume a submission and may also use a query or negotiation.

{section("Negotiation etiquette", "- Windows:")}

- The summer and winter transfer windows use sealed bids. `make_transfer_offer` queues
  a bid for resolution at day end. Check the inbox after advancing.
- {section("Sell by listing", "- Revenue:")}

- League position affects revenue. Wages, transfers, facility projects and severance
  affect cash. Sustained financial trouble can lead to administration.
{section("- The **board**", "- Getting fired")}

{losses}

## 7. Memory

The notebook persists across stops. Use `append_note` to add text or `rewrite_notes`
to replace it. The notebook has no separate character cap. Individual request limits
still apply. You can also store observations in your program.

{section("## 8. Standing orders", "Illegal actions")}

{section("Exact balance numbers", "## Deaths and revival")}
"""


class Adapter:
    def __init__(self, instance, assets=None):
        validate(instance)
        self.case = SCENARIOS[instance["family"]]
        self.game = Game(**engine_options(instance["family"]))
        self.packet = self.game.start()
        self.reply = None
        self.calls = 0
        self.rejected = 0
        self.result = None

    def spec(self):
        tools = tool_schemas()
        for tool in tools:
            if tool["name"] == "make_transfer_offer":
                tool["description"] = "Queue a sealed transfer bid. Bids resolve together at day end."
        return {"adapter_version": "1.0.0", "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "pattern": r"\{.*\}", "max_length": 3500},
                "tools": tools, "rules": _scenario_rules(self.case)}

    def observe(self):
        return deepcopy({"packet": self.packet, "reply": self.reply})

    def step(self, action):
        self.calls += 1
        try:
            name, args = parse_call(action)
        except (ValueError, RecursionError):
            self.rejected += 1
            self.reply = {"ok": False, "error": {"code": "bad_call", "hint": "Check tool and args in spec."}}
            return Transition(0.0)
        reply = self.game.call_tool(name, args)
        if not reply["ok"]:
            self.rejected += 1
        elif name == "advance":
            self.packet = reply["data"]
            # Keep terminal audit data (seed, chain and state hashes) off the public channel.
            if self.packet.get("game_over"):
                self.result = self.packet["result"]
                self.packet = {"game_over": True, "stop_id": self.packet["stop_id"],
                               "settle_reason": self.result["settle_reason"], "s_final": self.result["s_final"]}
            # The stop packet is already present in observe().
            reply = {key: value for key, value in reply.items() if key != "data"}
        self.reply = reply
        return Transition(self.result["s_final"] if self.result else 0.0, self.result is not None)

    def fingerprint(self):
        world = self.game.world
        return state_hash([world_hash(world), world.event_log.chain_hash(), self.calls,
                           self.game.queries_this_stop, self.game.offers_this_stop])

    def success(self):
        return self.result is not None and self.result["settle_reason"] == "completed"

    def metrics(self):
        # final_result settles an unfinished game. Keep read methods pure on the live world.
        result = self.result or deepcopy(self.game).final_result()
        return {**{k: result[k] for k in (
            "s_final", "channels", "score_version", "rho", "death_count", "death_discount", "settle_t",
            "settle_reason", "stops_total", "final_state_hash", "event_chain_hash", "years",
        )}, "calls": self.calls, "rejections": self.rejected,
            "reference_reward": min(1.0, max(0.0, result["s_final"] / self.case.reference))}

    def frame(self):
        image = Image.new("RGB", (640, 320), "#10241f")
        draw = ImageDraw.Draw(image)
        draw.text((24, 20), "FM-Bench    /    Solo     " + self.packet["stop_id"], fill="#85efbc")
        info = self.packet.get("digest", self.packet)
        if "date" in self.packet:
            date = self.packet["date"]
            draw.text((24, 52), f"Season {date['year']}  Day {date['day']}     "
                      + ", ".join(self.packet["stop_types"]), fill="#f1e7bb")
        for n, key in enumerate(("league_position", "points", "cash_m", "board_confidence", "squad_size",
                                 "wage_ratio", "settle_reason", "s_final")):
            if key in info:
                y = 84 + n * 26
                draw.text((24, y), key.replace("_", " ").title(), fill="#cddfd6")
                draw.text((248, y), str(info[key]), fill="#ffffff")
        return np.asarray(image)

    def close(self):
        pass
