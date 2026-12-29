"""A development-only exact shortcut for python-chess 1.11.2 draw checks."""
from collections import Counter

import chess
from search import SearchLimits, choose_move


class RepetitionGuard(chess.Board):
    """Search-local board. The frozen policy only mutates it through push/pop."""

    def __init__(self, fen=chess.STARTING_FEN, *, chess960=False):
        super().__init__(fen, chess960=chess960)
        key = self._transposition_key()
        self.keys = [key]
        self.counts = Counter({key: 1})
        self.repeated_keys = 0

    @classmethod
    def from_board(cls, board):
        # Preserve pre-search history, including en-passant and castling rights.
        fresh = cls(board.root().fen(en_passant="fen"), chess960=board.chess960)
        for move in board.move_stack:
            fresh.push(move)
        return fresh

    def push(self, move):
        super().push(move)
        key = self._transposition_key()
        if self.counts[key] == 1:
            self.repeated_keys += 1
        self.counts[key] += 1
        self.keys.append(key)

    def pop(self):
        move = super().pop()
        key = self.keys.pop()
        if self.counts[key] == 2:
            self.repeated_keys -= 1
        self.counts[key] -= 1
        if not self.counts[key]:
            del self.counts[key]
        return move

    def can_claim_threefold_repetition(self):
        # Both a present and a next-move claim require a past key with >=2
        # occurrences. A full-history count is a safe superset of the base
        # implementation's window. Delegate every possible positive.
        return self.repeated_keys > 0 and super().can_claim_threefold_repetition()


def choose_guarded(board, seed, limits=SearchLimits()):
    if chess.__version__ != "1.11.2" or type(board) is not chess.Board or board.chess960:
        raise ValueError("prototype is restricted to the pinned standard Chess rules")
    return choose_move("S", RepetitionGuard.from_board(board), seed, limits)
