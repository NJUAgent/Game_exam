"""Deterministic, trusted-side opponents for the offline Chess pilot."""
import hashlib
import json
from dataclasses import dataclass

import chess

from opponent import choose as hash_legal

POLICIES = frozenset(("H", "M", "S"))
MATERIAL = {
    chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
    chess.ROOK: 500, chess.QUEEN: 900,
}
MATE = 100_000
INFINITY = MATE + 1


@dataclass(frozen=True)
class SearchLimits:
    max_depth: int = 4
    node_budget: int = 2_000

    def __post_init__(self):
        if type(self.max_depth) is not int or not 1 <= self.max_depth <= 4:
            raise ValueError("max_depth must be an integer in [1, 4]")
        if type(self.node_budget) is not int or self.node_budget < 1:
            raise ValueError("node_budget must be a positive integer")


@dataclass(frozen=True)
class Decision:
    uci: str
    value: int | None
    nodes: int = 0
    fallback_evaluations: int = 0
    completed_depth: int = 0
    budget_exhausted: bool = False


def material_score(board):
    return sum(
        value * ((board.pieces_mask(piece, board.turn)).bit_count()
                 - (board.pieces_mask(piece, not board.turn)).bit_count())
        for piece, value in MATERIAL.items()
    )


def terminal_score(outcome, root_distance):
    if outcome.winner is None:
        return 0
    return -MATE + root_distance


def leaf_score(board, root_distance):
    outcome = board.outcome(claim_draw=True)
    if outcome is not None:
        return terminal_score(outcome, root_distance)
    return material_score(board)


def ordered_root_moves(board, seed, history):
    def key(move):
        uci = move.uci()
        payload = json.dumps([seed, history, uci], separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).digest(), uci

    return sorted(board.legal_moves, key=key)


def ordered_internal_moves(board):
    def key(move):
        if board.is_en_passant(move):
            return 0, -MATERIAL[chess.PAWN], move.uci()
        if board.is_capture(move):
            return 0, -MATERIAL[board.piece_type_at(move.to_square)], move.uci()
        return 1, 0, move.uci()

    return sorted(board.legal_moves, key=key)


def best_material_move(board, root_moves):
    best_move, best_score = None, -INFINITY
    for move in root_moves:
        board.push(move)
        try:
            score = -leaf_score(board, 1)
        finally:
            board.pop()
        if score > best_score:
            best_move, best_score = move, score
    return best_move, best_score


class NodeBudgetExhausted(Exception):
    pass


class Search:
    def __init__(self, limit):
        self.limit = limit
        self.nodes = 0

    def enter(self):
        if self.nodes == self.limit:
            raise NodeBudgetExhausted
        self.nodes += 1

    def negamax(self, board, depth, distance, alpha, beta):
        self.enter()
        if depth == 0:
            return leaf_score(board, distance)
        outcome = board.outcome(claim_draw=True)
        if outcome is not None:
            return terminal_score(outcome, distance)

        best_score = -INFINITY
        for move in ordered_internal_moves(board):
            board.push(move)
            try:
                score = -self.negamax(board, depth - 1, distance + 1, -beta, -alpha)
            finally:
                board.pop()
            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
            if alpha >= beta:
                break
        return best_score

    def root(self, board, root_moves, depth):
        self.enter()
        best_move, best_score = None, -INFINITY
        for move in root_moves:
            board.push(move)
            try:
                score = -self.negamax(board, depth - 1, 1, -INFINITY, -best_score)
            finally:
                board.pop()
            if score > best_score:
                best_move, best_score = move, score
        return best_move, best_score


def choose_move(policy, board, seed, limits=SearchLimits()):
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy}")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if board.outcome(claim_draw=True) is not None:
        raise ValueError("cannot select a move in a terminal position")
    history = [move.uci() for move in board.move_stack]

    if policy == "H":
        # With UCI as both key and value, the native policy sorts/selects the
        # same UCI regardless of how its opaque action IDs are assigned.
        legal = {move.uci(): move.uci() for move in board.legal_moves}
        return Decision(hash_legal(legal, seed, history), None)

    root_moves = ordered_root_moves(board, seed, history)
    if policy == "M":
        move, value = best_material_move(board, root_moves)
        return Decision(move.uci(), value)

    search = Search(limits.node_budget)
    best = None
    for depth in range(1, limits.max_depth + 1):
        try:
            move, value = search.root(board, root_moves, depth)
        except NodeBudgetExhausted:
            if best is None:
                move, value = best_material_move(board, root_moves)
                return Decision(move.uci(), value, search.nodes, len(root_moves),
                                budget_exhausted=True)
            return Decision(best.uci, best.value, search.nodes, completed_depth=best.completed_depth,
                            budget_exhausted=True)
        best = Decision(move.uci(), value, search.nodes, completed_depth=depth)
    return best
