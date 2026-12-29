"""Expose native Hive placement and movement directly as complete turns."""
from copy import copy

import numpy as np

from api.classes import Action, Agent
from games.hive.board import Hex
from games.hive.game import HiveGame
from match_adapter import MatchAdapter
from search import choose


def legal(game):
    # Native legality probes can reorder the dictionary as they temporarily remove pieces.
    side = game.current_player_index
    actions = {}
    for piece_type in sorted({p.type for p in game.pieces_remaining if p.owner == side}):
        actions.update(game.process_list_placement_action(f"list_place_{piece_type}", game.players[side]))
    if game.board.queen_bee_placed[side]:
        for hexagon, piece in list(game.board.board.items()):
            if piece.owner == side:
                actions.update(game.list_possible_moves_for_placed_piece(piece, hexagon))
    return dict(sorted(actions.items())) or {"pass": "Pass the turn"}


def apply(game, action):
    if action != "pass":
        game.update(Action(action), game.players[game.current_player_index])
    game.next_player()


def terminal(game):
    if not game.is_game_over():
        return None
    side = game.current_player_index
    scores = game.play()
    return 1000 * (scores[side] - scores[1 - side])


def evaluate(game, side):
    def queen_pressure(team):
        queen = game.board.get_queen_bee(team)
        if queen is None:
            return 0
        neighbors = game.board.get_surrounding_pieces(team, queen)
        return 3 * len(neighbors) ** 2 + sum(p.owner != team for p in neighbors)

    def development(team):
        weights = {"Queen": 4, "Ant": 7, "Hopper": 5, "Spider": 2}
        return sum(weights[p.type] for p in game.board.board.values() if p.owner == team)

    return queen_pressure(1 - side) - queen_pressure(side) + development(side) - development(1 - side)


def child_after(game, action):
    child = copy(game)
    child.board = copy(game.board)
    child.board.board = game.board.board.copy()
    child.board.queen_bee_placed = game.board.queen_bee_placed.copy()
    child.turn_count = game.turn_count.copy()
    child.pieces_remaining = game.pieces_remaining.copy()
    # Every search edge comes from legal(). Skip the native action parser's second
    # move-generation pass, but use the same native board mutation.
    if action.startswith("move_"):
        _, source, target = action.split("_")
        start, end = (Hex(*map(int, coords[1:-1].split(","))) for coords in (source, target))
        child.board.move_piece(start, end)
        child.next_player()
    else:
        apply(child, action)
    return child


def children(game):
    rows = []
    for action in legal(game):
        child = child_after(game, action)
        score = terminal(child)
        rows.append((-score if score is not None else evaluate(child, game.current_player_index), action, child))
    return sorted(rows, key=lambda row: (-row[0], row[1]))


class Adapter(MatchAdapter):
    def setup(self):
        self.native = HiveGame(image_mode=False)
        self.native.agent_1_kwargs = self.native.agent_2_kwargs = {"agent_type_id": "game-exam"}
        self.native.init_game(Agent, Agent)

    def turn(self):
        return self.native.current_player_index

    def legal(self):
        return legal(self.native)

    def apply(self, action):
        apply(self.native, action)

    def result(self):
        return self.native.play() if self.native.is_game_over() else None

    def choose(self, depth, rng):
        return choose(children, self.native, depth, rng, width=3, terminal=terminal)

    def public_board(self):
        return {"pieces": sorted([hexagon.x, hexagon.y, piece.owner, piece.type]
                                 for hexagon, piece in self.native.board.board.items()),
                "turns": list(self.native.turn_count),
                "reserve": [{piece_type: sum(p.owner == side and p.type == piece_type
                                            for p in self.native.pieces_remaining)
                             for piece_type in ("Queen", "Ant", "Hopper", "Spider")} for side in (0, 1)]}

    def frame(self):
        return np.asarray(self.native.board.display_board())
