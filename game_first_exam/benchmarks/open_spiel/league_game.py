"""Native OpenSpiel rules and the public view shared by practice and matches."""
from importlib.metadata import version
from random import Random

import pyspiel


class ControllerFailure(Exception):
    pass


def start(case):
    if version("open-spiel") != "2.0.2":
        raise ValueError("install OpenSpiel 2.0.2 from requirements.txt")
    game = pyspiel.load_game(case["game"], case["parameters"])
    state = game.new_initial_state()
    for action in case["opening"]:
        if state.is_terminal() or state.is_chance_node() or action not in state.legal_actions():
            raise ValueError("invalid native opening")
        state.apply_action(action)
    if state.is_terminal():
        raise ValueError("opening is already over")
    return game, state, Random(case["seed"])


def view(game, state):
    seat = state.current_player()
    return {
        "game": game.get_type().short_name,
        "parameters": game.get_parameters(),
        "seat": seat,
        "board": state.observation_string(seat),
        "history": state.history(),
        "legal_actions": [
            {"id": str(action), "label": state.action_to_string(seat, action)}
            for action in state.legal_actions()
        ],
    }


def play(case, choose, record=lambda *_: None):
    game, state, dice = start(case)
    record(state, {"event": "initial", "opening": case["opening"]})
    while not state.is_terminal():
        # The advertised native bound counts gameplay moves. Chance nodes have their own bound.
        if state.move_number() >= game.max_game_length() + game.max_chance_nodes_in_history():
            raise RuntimeError("OpenSpiel did not terminate within its advertised bound")
        seat = state.current_player()
        if state.is_chance_node():
            actions, weights = zip(*state.chance_outcomes())
            action = dice.choices(actions, weights)[0]
        else:
            observation = view(game, state)
            try:
                choice = choose(seat, observation)
            except ControllerFailure as exc:
                return {"outcome": "forfeit", "seat": seat, "reason": str(exc)}
            legal = {item["id"]: int(item["id"]) for item in observation["legal_actions"]}
            if not isinstance(choice, str) or choice not in legal:
                return {"outcome": "forfeit", "seat": seat, "reason": "illegal_action"}
            action = legal[choice]
        state.apply_action(action)
        record(state, {"event": "action", "seat": seat, "action": action, "ply": state.move_number()})
    return {"outcome": "native", "returns": state.returns()}
