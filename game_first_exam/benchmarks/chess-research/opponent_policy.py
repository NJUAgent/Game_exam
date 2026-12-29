"""Trusted reply dispatch. Only registered policies are available to the simulator and verifier."""
from opponent import choose as hash_legal
from repetition_guard import choose_guarded
from search import SearchLimits, choose_move


def reply(legal, uci):
    for action, move in legal.items():
        if move == uci:
            return action
    raise ValueError("trusted Chess move is absent from the native legal map")


def choose(instance, board, legal):
    seed = instance["opponent_seed"]
    name = instance["opponent_policy"]
    if name == "hash-legal-v1":
        return hash_legal(legal, seed, [move.uci() for move in board.move_stack])
    if name == "material-v1":
        decision = choose_move("M", board, seed)
    elif name == "negamax-ab-2000-v1":
        decision = choose_guarded(board, seed, SearchLimits(max_depth=4, node_budget=2000))
    else:
        raise ValueError("unsupported research Chess opponent")
    return reply(legal, decision.uci)
