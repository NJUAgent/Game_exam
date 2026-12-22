"""Vendored ReAct LLM opponent for PTCG, ported from zjunet/PTCG-Bench.

The upstream ReAct agent (react_agent.py + the observer/executor/tools) is adapted to
run inside the game sim: the OpenAI SDK is replaced by urllib, the Pydantic models by
plain dicts, the toon_format encoding by a JSON dump, and the profile/trace bookkeeping
is dropped. The system prompt is the upstream `prompts/system/react.md`, inlined below.
"""
import json
import os
import random
import re
import urllib.request

# ---------------------------------------------------------------------------
# The upstream system prompt (ptcgbench/agents/prompts/system/react.md)
# ---------------------------------------------------------------------------
REACT_SYSTEM_PROMPT = """You are a Pokémon TCG battle agent using the ReAct (Reasoning + Acting) pattern.

## How to Win

1. Take all of your Prize cards.
2. Knock Out all of your opponent's Pokémon in play.
3. If your opponent has no cards in their deck at the beginning of their turn.

## Turn Structure

### 1. Draw a Card
Draw 1 card from the deck. If unable, the game ends and the opponent wins.

### 2. Actions (Any Order)
- **A. Put Basic Pokémon on Bench**: As many as desired (up to Bench limit of 5).
- **B. Evolve Pokémon**: Play a Stage 1 on a Basic, or Stage 2 on a Stage 1. Pokémon keep damage counters and attached cards. Cannot evolve a Pokémon on the first turn it is played; neither player may evolve on their first turn unless a card states otherwise.
- **C. Attach Energy**: Attach 1 Energy card from hand to a Pokémon (Active or Benched). Once per turn.
- **D. Play Trainer Cards**: Item/Pokémon Tool unlimited; Supporter limit 1 per turn (cannot be played on the first player's first turn); Stadium limit 1 per turn (the new one discards the old one).
- **E. Retreat Active Pokémon**: Discard Energy equal to Retreat Cost, switch with a Benched Pokémon. Once per turn; Asleep/Paralyzed cannot retreat.
- **F. Use Abilities**: As many as desired.

### 3. Attack
- First player skips this step on their first turn. Must have required Energy attached.
- Damage: base -> attacker effects -> Weakness -> Resistance -> defender effects -> place damage counters (1 counter = 10 damage).
- Knock Out: damage >= HP moves the Pokémon and all attached cards to the discard pile; the opponent takes a Prize card.

## Decision Pattern

On every decision step, reason about the state and then use a tool.
1. Analyze the current game state (HP, energy, prizes, threats, win conditions).
2. Call the appropriate tool based on that reasoning.
3. After the tool result or next decision step, observe the updated game state and repeat.

## Reading the Observation

- `available_actions` is authoritative. You MUST choose game actions only from the actions listed there.
- If `choosing_card` is true, respond to that prompt before doing anything else (use `choosing_tips`, then call `choose_card`).
- Use `opponent_last_turn_actions` to understand what changed during the opponent's previous turn.
- Your hand is visible; the opponent's hand is hidden.
- Use exact names copied from the observation or `available_actions`.
- When a target Pokémon shows `index=N` after the card name, include that value in `target_index`.
- Do not invent actions, targets, attack names, or card names.
- After an action fails, inspect the new observation and query relevant cards if needed before trying again.

## Tool Calling

You have access to tools for querying card information and executing game actions. Call at most one game action tool in each response; query tools can be called and then the loop continues.

### query_card
Query detailed information about a specific card from the database.
- `card_id`: card identifier in format "{SET}-{NUMBER}" (e.g., "PAF-001")

### query_discard
View the contents of a player's discard pile.
- `player`: "me" or "opponent"

## Game Actions

### attack
Use your active Pokémon's attack against the opponent's active Pokémon.
- `source_card`: name of your active Pokémon performing the attack
- `attack_name`: exact name of the attack to use

### play_pokemon
Play a Basic Pokémon from your hand onto the field.
- `source_card`: name of the Basic Pokémon card to play
- `position`: "ACTIVE" (only if your active slot is empty) or "BENCH"

### evolve_pokemon
Evolve a Pokémon already on the field using an Evolution card from your hand.
- `source_card`: name of the Evolution card
- `target_card`: name of the Pokémon on field that will be evolved
- `target_index`: optional field index shown in `available_actions`

### attach_energy
Attach one energy card from your hand to any of your Pokémon (active or bench).
- `source_card`: name of the energy card
- `target_card`: name of the Pokémon to attach the energy to
- `target_index`: optional field index

### use_supporter
Play a Supporter card from your hand.
- `source_card`: name of the Supporter card

### use_item
Play an Item card from your hand.
- `source_card`: name of the Item card

### use_tool
Attach a Pokémon Tool card from your hand to one of your Pokémon.
- `source_card`: name of the Tool card
- `target_card`: name of the Pokémon to attach the Tool to
- `target_index`: optional field index

### put_stadium
Play a Stadium card from your hand, replacing any existing stadium.
- `source_card`: name of the Stadium card

### discard_stadium
Discard the stadium currently in play.
- `source_card`: name of the Stadium card to discard

### retreat
Switch your active Pokémon with one from your bench.
- `source_card`: name of your active Pokémon to retreat

### use_ability
Activate a Pokémon's ability (if it has one that requires manual activation).
- `source_card`: name of the Pokémon whose ability you are using
- `ability_name`: name of the ability (optional if only one)

### choose_card
Respond to a card-selection prompt triggered by an effect (e.g., searching your deck).
- `chosen_cards`: list of card names you are selecting
- `chosen_indices`: optional list of field indices

### pass_turn
End your turn without taking further action.
"""

# ---------------------------------------------------------------------------
# Tool schemas (OpenAI function-calling definitions)
# ---------------------------------------------------------------------------
TOOL_TO_ACTION_TYPE = {
    "attack": "ATTACK_ACTION",
    "use_ability": "USE_ABILITY_ACTION",
    "use_stadium": "USE_STADIUM_ACTION",
    "retreat": "RETREAT_ACTION",
    "play_pokemon": "PLAY_POKEMON_ACTION",
    "evolve_pokemon": "EVOLVE_POKEMON_ACTION",
    "attach_energy": "ATTACH_ENERGY_ACTION",
    "use_supporter": "USE_SUPPORTER_ACTION",
    "use_item": "USE_ITEM_ACTION",
    "use_tool": "USE_TOOL_ACTION",
    "put_stadium": "PUT_STADIUM_ACTION",
    "discard_stadium": "DISCARD_STADIUM_ACTION",
    "pass_turn": "PASS_TURN",
    "choose_card": "CHOOSE_CARD_ACTION",
}

GAME_ACTION_TOOLS = set(TOOL_TO_ACTION_TYPE)
GENERAL_TOOLS = {"query_card", "query_discard"}


def _fn(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


def get_tool_schemas():
    return [
        _fn("attack", "Use your active Pokémon's attack against the opponent's active Pokémon.",
            {"source_card": {"type": "string"}, "attack_name": {"type": "string"}},
            ["source_card", "attack_name"]),
        _fn("use_ability", "Activate a Pokémon's ability (if it requires manual activation).",
            {"source_card": {"type": "string"}, "ability_name": {"type": "string"}},
            ["source_card"]),
        _fn("retreat", "Switch your active Pokémon with one from your bench.",
            {"source_card": {"type": "string"}}, ["source_card"]),
        _fn("play_pokemon", "Play a Basic Pokémon from your hand onto the field.",
            {"source_card": {"type": "string"},
             "position": {"type": "string", "enum": ["ACTIVE", "BENCH"]}},
            ["source_card", "position"]),
        _fn("evolve_pokemon", "Evolve a Pokémon on the field using an Evolution card from your hand.",
            {"source_card": {"type": "string"}, "target_card": {"type": "string"},
             "target_index": {"type": "integer"}},
            ["source_card", "target_card"]),
        _fn("attach_energy", "Attach one energy card from your hand to any of your Pokémon.",
            {"source_card": {"type": "string"}, "target_card": {"type": "string"},
             "target_index": {"type": "integer"}},
            ["source_card", "target_card"]),
        _fn("use_supporter", "Play a Supporter card from your hand.",
            {"source_card": {"type": "string"}}, ["source_card"]),
        _fn("use_item", "Play an Item card from your hand.",
            {"source_card": {"type": "string"}}, ["source_card"]),
        _fn("use_tool", "Attach a Pokémon Tool card from your hand to one of your Pokémon.",
            {"source_card": {"type": "string"}, "target_card": {"type": "string"},
             "target_index": {"type": "integer"}},
            ["source_card", "target_card"]),
        _fn("put_stadium", "Play a Stadium card from your hand, replacing any existing stadium.",
            {"source_card": {"type": "string"}}, ["source_card"]),
        _fn("discard_stadium", "Discard the stadium currently in play.",
            {"source_card": {"type": "string"}}, ["source_card"]),
        _fn("pass_turn", "End your turn without taking further action.", {}, []),
        _fn("choose_card", "Respond to a card-selection prompt triggered by an effect.",
            {"chosen_cards": {"type": "array", "items": {"type": "string"}},
             "chosen_indices": {"type": "array", "items": {"type": "integer"}}},
            ["chosen_cards"]),
        _fn("query_card", "Query detailed information about a specific card from the database.",
            {"card_id": {"type": "string"}}, ["card_id"]),
        _fn("query_discard", "View the contents of a player's discard pile.",
            {"player": {"type": "string", "enum": ["me", "opponent"]}}, ["player"]),
    ]


def parse_tool_call_arguments(tool_call):
    if isinstance(tool_call, dict):
        fn = tool_call.get("function", tool_call)
        name = fn.get("name", "")
        args = fn.get("arguments", {})
    else:
        name = tool_call.function.name
        args = tool_call.function.arguments
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = {}
    return name, args or {}


# ---------------------------------------------------------------------------
# Observation builder (plain dicts; upstream interfaces/observer.py)
# ---------------------------------------------------------------------------
def _pokemon_obs(card):
    energy = [e.name for e in (card.energy or [])]
    tools = [c.name for c in (card.attachment or []) if getattr(c, "cardType", None) and c.cardType.name == "TOOL"]
    damage = getattr(card, "damage_counters", 0)
    attacks = []
    if getattr(card, "attacks", None):
        for atk in card.attacks:
            attacks.append({
                "name": atk.name or "",
                "damage": atk.damage if atk.damage is not None else 0,
                "cost": [c.name for c in (atk.cost or [])],
                "text": atk.text or "",
            })
    abilities = []
    if getattr(card, "ability", None):
        for ab in card.ability:
            abilities.append({
                "name": ab.name or "",
                "ability_type": ab.abilityType.name if ab.abilityType else "",
                "text": ab.text or "",
            })
    return {
        "id": getattr(card, "id", "?"),
        "name": card.name,
        "hp": card.hp,
        "damage_counters": damage,
        "card_type": card.cardType.name if getattr(card, "cardType", None) else "",
        "stage": card.stage.name if getattr(card, "stage", None) else "",
        "pokemon_type": card.pokemonType.name if getattr(card, "pokemonType", None) else "",
        "retreat_cost": [c.name for c in (card.retreat or [])],
        "energy": energy,
        "tools": tools,
        "attacks": attacks,
        "abilities": abilities,
        "prize": getattr(card, "prize", 0),
    }


def _player_obs(player, reveal_hand):
    hand = [{"id": c.id, "name": c.name} for c in (player.hand or [])] if reveal_hand else []
    return {
        "active": [_pokemon_obs(p) for p in (player.active or [])],
        "bench": [_pokemon_obs(p) for p in (player.bench or [])],
        "hand": hand,
        "hand_count": len(player.hand or []),
        "deck_count": len(player.left or []),
        "prize_count": len(player.prize or []),
        "discard": [{"id": c.id, "name": c.name} for c in (player.discard or [])],
        "discard_count": len(player.discard or []),
        "energy_played": bool(getattr(player, "energyPlayedTurn", False)),
        "supporter_played": bool(getattr(player, "supporterPlayedTurn", False)),
        "retreated": bool(getattr(player, "retreatTurn", False)),
    }


def _target_action_to_nl(action):
    target = action.target
    extra = f" index={target.index}" if _needs_target_index(action) else ""
    if action.actionType.name == "EVOLVE_POKEMON_ACTION":
        return f"evolved [{target.name}{extra}] into [{action.source.name}]"
    return f"attached [{action.source.name}] to [{target.name}{extra}]"


def _needs_target_index(action):
    # Disambiguate same-name targets; the upstream logic compares the full action
    # list, which the adapter passes in via `available_actions`.
    return getattr(getattr(action, "target", None), "index", None) is not None


def build_observation(state, info, available_actions, action_list):
    from ptcg.core.action import AttachEnergyAction, EvolvePokemonAction, UseToolAction
    my_player, opp_player = (state.player1, state.player2) if state.turn.name == "PLAYER1" else (state.player2, state.player1)
    actions = []
    for a in action_list or available_actions or []:
        if isinstance(a, (EvolvePokemonAction, AttachEnergyAction, UseToolAction)):
            actions.append(_target_action_to_nl(a))
        else:
            actions.append(a.to_nl())
    tips = ""
    prompt = info.get("prompt")
    if info.get("is_choosing_card", False) and prompt is not None:
        tips = getattr(prompt, "tips", "") or "Choose a card from the candidates."
    last_actions = []
    for a in (getattr(state, "last_turn_opponent_actions", None) or []):
        last_actions.append(a.to_nl())
    return {
        "turn": state.turn.name.lower() if state.turn else "none",
        "turn_number": state.turn_number,
        "timestep": state.timestep,
        "my": _player_obs(my_player, reveal_hand=True),
        "opponent": _player_obs(opp_player, reveal_hand=False),
        "stadium": state.stadium[0].name if state.stadium else None,
        "choosing_card": info.get("is_choosing_card", False),
        "choosing_tips": tips,
        "opponent_last_turn_actions": last_actions,
        "available_actions": actions,
    }


# ---------------------------------------------------------------------------
# Executor (upstream interfaces/executor.py): tool call -> native Action
# ---------------------------------------------------------------------------
def _match_action(tool_name, arguments, available):
    """Return (action, level, reason)."""
    from ptcg.core.action import (
        AttackAction, ChooseCardAction, PlayPokemonAction, RetreatAction,
    )

    action_type = TOOL_TO_ACTION_TYPE.get(tool_name)
    if not action_type:
        return None, "NONE", f"Unknown tool name: {tool_name}"
    filtered = [a for a in available if a.actionType.name == action_type]
    if not filtered:
        return None, "NONE", f"Action type {action_type!r} is not available."

    if action_type == "CHOOSE_CARD_ACTION":
        chosen = arguments.get("chosen_cards", [])
        matched = [a for a in filtered if isinstance(a, ChooseCardAction)
                   and sorted(c.name for c in a.chosen) == sorted(chosen)]
        if matched:
            return matched[0], "FULL", ""
        if chosen:
            return None, "PARTIAL", f"Requested cards {chosen!r} did not match any available choice."
        return filtered[0], "FULL", ""  # hidden/any choice

    if action_type == "PASS_TURN":
        return filtered[0], "FULL", ""

    source = arguments.get("source_card", "")
    if source:
        src = []
        for a in filtered:
            if isinstance(a, RetreatAction):
                if getattr(getattr(a, "active_pokemon", None), "name", "") == source:
                    src.append(a)
            elif getattr(getattr(a, "source", None), "name", "") == source:
                src.append(a)
        filtered = src if src else filtered

    attack_name = arguments.get("attack_name", "")
    if tool_name == "attack" and attack_name:
        hits = [a for a in filtered if isinstance(a, AttackAction) and a.attack.name == attack_name]
        filtered = hits if hits else filtered

    position = arguments.get("position", "")
    if tool_name == "play_pokemon" and position:
        hits = [a for a in filtered if isinstance(a, PlayPokemonAction) and a.position.name == position]
        filtered = hits if hits else filtered

    target = arguments.get("target_card", "")
    if tool_name in ("evolve_pokemon", "attach_energy", "use_tool") and target:
        hits = [a for a in filtered if getattr(getattr(a, "target", None), "name", "") == target]
        idx = arguments.get("target_index")
        if idx is not None and isinstance(idx, int):
            hits = [a for a in hits if getattr(getattr(a, "target", None), "index", None) == idx]
        filtered = hits if hits else filtered

    if filtered:
        return filtered[0], "FULL", ""
    return None, "NONE", f"{tool_name} did not match any available action."


# ---------------------------------------------------------------------------
# Card query (upstream tools/card_query.py, served from card_images.json)
# ---------------------------------------------------------------------------
def _format_card(card):
    lines = [f"Name: {card.get('name', 'Unknown')}", f"Type: {card.get('card_type', 'Unknown')}"]
    if card.get("stage"):
        lines.append(f"Stage: {card['stage']}")
    if card.get("hp") is not None:
        lines.append(f"HP: {card['hp']}")
    if card.get("types"):
        lines.append(f"Pokemon Type: {', '.join(card['types'])}")
    if card.get("evolve_from"):
        lines.append(f"Evolves From: {card['evolve_from']}")
    for ab in card.get("abilities") or []:
        lines.append(f"- Ability {ab.get('name', '?')}: {ab.get('effect', '')}")
    for atk in card.get("attacks") or []:
        dmg = atk.get("damage")
        if isinstance(dmg, dict):
            dmg = f"{dmg.get('amount', '?')}{dmg.get('suffix', '')}"
        lines.append(f"- Attack [{', '.join(atk.get('cost', []))}] {atk.get('name', '?')}: {dmg} damage")
        if atk.get("effect"):
            lines.append(f"  Effect: {atk['effect']}")
    if card.get("weakness"):
        lines.append(f"Weakness: {', '.join(card['weakness'].get('type', []))} {card['weakness'].get('value', '')}")
    if card.get("resistance"):
        lines.append(f"Resistance: {', '.join(card['resistance'].get('type', []))} {card['resistance'].get('value', '')}")
    if card.get("retreat") is not None:
        lines.append(f"Retreat Cost: {card['retreat']}")
    if card.get("effect"):
        lines.append(f"Effect: {card['effect']}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Memory layer (simplified port of the ExpeL/Reflexion reflection + skills)
# ---------------------------------------------------------------------------
REFLECTION_PROMPT = """You are a Pokemon TCG reflection coach. Read the game history and extract reusable lessons.

Output valid JSON only, no markdown:
{
  "summary": "short summary of the game and turning points",
  "lessons": [
    {"lesson": "reusable lesson learned (what went wrong and what to do differently)", "card_names": ["cards involved"]}
  ],
  "heuristics": [
    {"heuristic": "one-sentence decision rule to reuse later", "card_names": ["cards involved"]}
  ]
}

Requirements: be grounded in the history; at most 2 lessons and 2 heuristics; zero is fine;
output valid JSON only.

## History

{{ history_text }}"""


# ---------------------------------------------------------------------------
# The ReAct opponent
# ---------------------------------------------------------------------------
class ReActOpponent:
    """One ReAct loop per decision step, with a persistent conversation history.

    harness: "react" (no memory), "reflexion" (post-game reflection injected as
    lessons), "expel" (reflection plus heuristics as a reusable skill list).
    """

    def __init__(self, provider="deepseek", model="deepseek-chat", cache_path=None,
                 temperature=0.7, max_retries=3, max_messages=40, harness="react"):
        self.provider = provider
        self.model = model
        self.cache_path = cache_path
        self.temperature = temperature
        self.max_retries = max_retries
        self.max_messages = max_messages
        self.harness = harness
        self._skills = []  # accumulated lessons/heuristics across games
        self._cards = {}
        if cache_path and os.path.exists(cache_path):
            self._cards = json.loads(open(cache_path, encoding="utf-8").read())
        self._tool_schemas = get_tool_schemas()
        self.reset()

    def reset(self):
        prompt = REACT_SYSTEM_PROMPT
        if self.harness in ("reflexion", "expel") and self._skills:
            prompt += "\n\n## Skills learned from previous games\n\n" + self._skills_text()
        self._messages = [{"role": "system", "content": prompt}]

    def _skills_text(self):
        lines = []
        for skill in self._skills[-8:]:
            for key in ("heuristic", "lesson"):
                if skill.get(key):
                    cards = ", ".join(skill.get("card_names") or [])
                    lines.append(f"- {skill[key]}" + (f" (cards: {cards})" if cards else ""))
        return "\n".join(lines) or "(none yet)"

    def reflect(self, history_text):
        """Post-game reflection (ExpeL/Reflexion): extract lessons and heuristics."""
        if self.harness not in ("reflexion", "expel"):
            return None
        prompt = REFLECTION_PROMPT.replace("{{ history_text }}", history_text)
        try:
            resp = self._chat(
                [{"role": "user", "content": prompt}], tools=None)
            text = resp["content"] or ""
            m = re.search(r"\{.*\}", text, re.DOTALL)
            if m:
                data = json.loads(m.group(0))
                for lesson in data.get("lessons") or []:
                    self._skills.append(lesson)
                for heuristic in data.get("heuristics") or []:
                    self._skills.append(heuristic)
                return data
        except Exception:
            pass
        return None

    # -- LLM client (urllib, provider-routed, function calling) --------------
    def _chat(self, messages, tools=None):
        key = os.environ.get("OPENAI_API_KEY") or os.environ.get("DEEPSEEK_API_KEY", "")
        if self.provider == "gemini":
            return self._chat_gemini(messages, tools)
        if self.provider == "claude":
            return self._chat_claude(messages, tools)
        url = os.environ.get("LLM_API_URL", "https://api.deepseek.com/chat/completions")
        payload = {"model": self.model, "messages": messages, "temperature": self.temperature}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        return {"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or []}

    def _chat_gemini(self, messages, tools):
        key = os.environ.get("GEMINI_API_KEY", "")
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
               f":generateContent?key={key}")
        parts = [{"text": messages[0]["content"] + "\n\n" + messages[-1]["content"]}]
        payload = {"contents": [{"role": "user", "parts": parts}],
                   "generationConfig": {"temperature": self.temperature}}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return {"content": text, "tool_calls": []}

    def _chat_claude(self, messages, tools):
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        url = "https://api.anthropic.com/v1/messages"
        system = messages[0]["content"]
        convo = [{"role": m["role"], "content": m["content"]} for m in messages[1:]
        ]
        payload = {"model": self.model, "max_tokens": 1024, "system": system,
                   "messages": convo, "temperature": self.temperature}
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["content"][0]["text"]
        return {"content": text, "tool_calls": []}

    # -- the ReAct loop ------------------------------------------------------
    def predict(self, state, info):
        available = info.get("raw_available_actions") or []
        if not available:
            raise ValueError("No available actions")
        obs = build_observation(state, info, available, available)

        prompt = info.get("prompt")
        if info.get("is_choosing_card") and prompt is not None and getattr(prompt, "hidden", False):
            return random.choice(available)

        user_msg = json.dumps(obs, ensure_ascii=False, default=str)
        self._messages.append({"role": "user", "content": user_msg})
        while len(self._messages) > self.max_messages:
            self._messages.pop(1)

        attempt = 0
        while attempt < self.max_retries:
            resp = self._chat(self._messages, tools=self._tool_schemas)
            thought = resp["content"]
            tool_calls = resp["tool_calls"]

            if not tool_calls:
                attempt += 1
                self._messages.append({"role": "assistant", "content": thought or ""})
                self._messages.append({"role": "user", "content":
                    f"Please select an action using one of the available tools. Attempt {attempt}/{self.max_retries}."})
                continue

            history_assistant = {"role": "assistant", "content": thought or "", "tool_calls": tool_calls}
            self._messages.append(history_assistant)

            for tool_call in tool_calls:
                tool_name, arguments = parse_tool_call_arguments(tool_call)
                call_id = tool_call.get("id", "") if isinstance(tool_call, dict) else getattr(tool_call, "id", "")

                if tool_name in GENERAL_TOOLS:
                    result_text = self._dispatch_general(tool_name, arguments, state)
                    self._messages.append({"role": "tool", "tool_call_id": call_id, "content": result_text})
                    continue

                action, level, reason = _match_action(tool_name, arguments, available)
                if action is not None:
                    self._messages.append({"role": "tool", "tool_call_id": call_id, "content": f"OK: {action.to_nl()}"})
                    return action
                attempt += 1
                self._messages.append({"role": "tool", "tool_call_id": call_id,
                                       "content": f"Action failed: {reason}\nAttempt {attempt}/{self.max_retries}. Try a different action."})

        return random.choice(available)

    def _dispatch_general(self, tool_name, arguments, state):
        if tool_name == "query_card":
            card = self._cards.get(arguments.get("card_id", ""))
            if card:
                return "Card Query Result:\n" + _format_card(card)
            return f"Card not found: {arguments.get('card_id', '')}"
        if tool_name == "query_discard":
            target = arguments.get("player", "me")
            player = (state.player1 if state.turn.name == "PLAYER1" else state.player2)
            if target == "me":
                player = (state.player1 if state.turn.name == "PLAYER1" else state.player2)
            else:
                player = (state.player2 if state.turn.name == "PLAYER1" else state.player1)
            cards = [f"{c.name} ({getattr(c, 'id', '?')})" for c in (player.discard or [])]
            if cards:
                return f"{target.title()} discard pile ({len(cards)} cards):\n" + "\n".join(f"  - {c}" for c in cards)
            return f"{target.title()} discard pile is empty."
        return f"Unknown tool: {tool_name}"
