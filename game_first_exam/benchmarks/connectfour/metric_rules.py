"""Replay each game to check the opponent's moves and count wins across the series."""

from opponent import opponents, reply, winning_move


def validate_metrics(final, instance):
    metrics = final["metrics"]
    opponent_lineup = opponents(instance)
    completed = metrics["completed"]
    if not isinstance(completed, list) or len(completed) >= len(opponent_lineup):
        raise ValueError("Invalid match history")
    steps = wins = total = 0
    for i, match in enumerate([*completed, metrics]):
        verdict = validate_match(match, {**instance, "game_index": i})
        steps += match["agent_decisions"]
        wins += int(verdict == "win")
        total += match["native_rewards"][0]
        if i < len(completed) and verdict == "playing":
            raise ValueError("An unfinished match cannot advance the series")
    if steps != final["steps"] or (
        verdict != "playing" and len(completed) + 1 != len(opponent_lineup)
    ):
        raise ValueError("Invalid series progress")
    if metrics["wins"] != wins or metrics["win_rate"] != wins / len(opponent_lineup):
        raise ValueError("Win rate disagrees with public move replay")
    if (
        final["success"] != (wins == len(opponent_lineup))
        or metrics["success"] != int(final["success"])
        or final["terminated"] != (verdict != "playing")
        or final["truncated"] != (verdict == "illegal")
        or final["return"] != total
    ):
        raise ValueError("Series outcome disagrees with native replay")


def validate_match(metrics, instance):
    board = [0] * 42
    moves = metrics["moves"]
    if not isinstance(moves, list) or len(moves) > 42:
        raise ValueError("Invalid Connect Four move count")

    outcome = "playing"
    for index, move in enumerate(moves):
        actor = "player_0" if index % 2 == 0 else "player_1"
        player = 1 if index % 2 == 0 else 2
        column = move["column"]
        legal = [c for c in range(7) if board[c] == 0]
        if (
            outcome != "playing"
            or move["actor"] != actor
            or type(column) is not int
            or not 0 <= column < 7
            or move["board_before"] != board
        ):
            raise ValueError("Connect Four move order or board is inconsistent")
        if actor == "player_1" and column != reply(board, legal, instance):
            raise ValueError("Connect Four opponent did not follow its frozen policy")

        if column not in legal:
            outcome = "illegal"
            rewards = [-1, 0]
        else:
            won = winning_move(board, column, player)
            row = next(r for r in range(5, -1, -1) if board[r * 7 + column] == 0)
            board[row * 7 + column] = player
            if won:
                outcome = "win" if player == 1 else "loss"
            elif all(board[:7]):
                outcome = "draw"
            rewards = [1, -1] if outcome == "win" else [-1, 1] if outcome == "loss" else [0, 0]
        if move["board_after"] != board or move["rewards"] != rewards:
            raise ValueError("Connect Four board or native reward disagrees with replay")

    decisions = (len(moves) + 1) // 2
    if (
        type(metrics["agent_decisions"]) is not int
        or metrics["agent_decisions"] != decisions
        or metrics["total_plies"] != len(moves)
        or metrics["final_board"] != board
        or metrics["outcome"] != outcome
        or metrics["native_rewards"] != (rewards if moves else [0, 0])
    ):
        raise ValueError("Connect Four final metrics disagree with move replay")
    if metrics["match_win"] != int(outcome == "win"):
        raise ValueError("Match win disagrees with native replay")
    return outcome
