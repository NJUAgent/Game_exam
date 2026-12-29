"""Deterministic opponents that search the native game's legal moves."""
from functools import lru_cache

from open_spiel.python.algorithms.minimax import alpha_beta_search


def oware_move(state, depth):
    seat = state.current_player()

    def value(position):
        board = position.observation_tensor(seat)
        houses = (len(board) - 2) // 2
        occupied = [sum(seeds > 0 for seeds in board[start:start + houses])
                    for start in (0, houses)]
        opponent = 1 - seat
        captures = board[2 * houses + seat] - board[2 * houses + opponent]
        return (40 * captures + 0.3 * (occupied[seat] - occupied[opponent])) / 99

    return alpha_beta_search(state.get_game(), state=state, value_function=value,
                             maximum_depth=depth, maximizing_player_id=seat)[1]


def dots_policy(rows, cols, depth):
    horizontal = (rows + 1) * cols
    edges = horizontal + rows * (cols + 1)
    full = (1 << edges) - 1
    boxes = []
    for row in range(rows):
        for col in range(cols):
            top = row * cols + col
            left = horizontal + row * (cols + 1) + col
            boxes.append((1 << top) | (1 << (top + cols)) | (1 << left) | (1 << (left + 1)))
    adjacent = [tuple(box for box in boxes if box & (1 << action)) for action in range(edges)]

    # Cache internal positions only. Depth seven can reach over 100,000
    # distinct internal positions from the empty 3×3 board.
    @lru_cache(maxsize=250_000)
    def search(board, remaining):
        if remaining == 0 or board == full:
            return 0
        return max(value(action, board, remaining) for action in range(edges) if not board & (1 << action))

    def value(action, board, remaining):
        next_board = board | (1 << action)
        claims = sum(next_board & box == box for box in adjacent[action])
        if remaining == 1:
            return claims
        future = search(next_board, remaining - 1)
        return claims + future if claims else -future

    def move(state):
        legal = state.legal_actions()
        board = full ^ sum(1 << action for action in legal)
        return max(legal, key=lambda action: value(action, board, min(depth, len(legal))))

    return move


def checker_counts(board, offset):
    # OpenSpiel 2.0.2 encodes [n == 1, n == 2, n == 3, max(n - 3, 0)].
    return [3 + board[i + 3] if board[i + 3] else board[i] + 2 * board[i + 1] + 3 * board[i + 2]
            for i in range(offset, offset + 96, 4)]


def backgammon_value(state, seat):
    if state.is_terminal():
        return state.player_return(seat) * 40
    board = state.observation_tensor(seat)

    def side(offset, bar, off, player):
        points = checker_counts(board, offset)
        if player == 1:
            points.reverse()
        pips = sum((24 - i) * count for i, count in enumerate(points)) + 25 * bar
        score = -pips / 12 + 0.6 * off - 1.25 * bar
        if any(points[:18]) or bar:
            score += sum(1.4 for count in points[18:] if count >= 2)
            score -= 0.7 * sum(count == 1 for count in points[6:])
        return score

    return side(0, board[192], board[193], seat) - side(96, board[195], board[196], 1 - seat)


def backgammon_move(state, candidates):
    seat = state.current_player()
    legal = state.legal_actions()
    if len(legal) == 1:
        return legal[0]
    ranked = [(backgammon_value(state.child(action), seat), action) for action in legal]
    if candidates == 1:
        return max(ranked)[1]

    def response(position):
        if position.is_terminal():
            return backgammon_value(position, seat)
        if position.is_chance_node():
            return sum(p * response(position.child(a)) for a, p in position.chance_outcomes())
        values = (backgammon_value(position.child(a), seat) for a in position.legal_actions())
        return max(values) if position.current_player() == seat else min(values)

    shortlist = sorted(ranked, reverse=True)[:candidates]
    return max((response(state.child(action)), action) for _, action in shortlist)[1]


def make_opponent(env_id, params, strength):
    if env_id == "oware":
        return lambda state: oware_move(state, strength)
    if env_id == "dots_and_boxes":
        return dots_policy(params["num_rows"], params["num_cols"], strength)
    if env_id == "backgammon":
        return lambda state: backgammon_move(state, strength)
    raise ValueError(f"no OpenSpiel opponent for {env_id}")
