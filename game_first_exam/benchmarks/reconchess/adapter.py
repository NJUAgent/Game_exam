"""Action-stepped seat in the upstream ReconChess LocalGame."""
from copy import deepcopy
from importlib.metadata import version
import os
import random

import chess
from reconchess import LocalGame
from reconchess.utilities import add_pawn_queen_promotion

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES
from opponents import Attacker, Defender, Strategist


def square_name(square):
    return None if square is None else chess.square_name(square)


def move_name(move):
    return None if move is None else move.uci()


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        for package, expected in instance["engine_versions"].items():
            if version(package) != expected:
                raise ValueError(f"unexpected {package} version")
        self._color = instance["color"] == "white"
        self._rng = random.Random(instance["seed"])
        opponent = {"seek": Attacker, "shield": Defender, "belief": Strategist}[instance["family"]]
        self._enemy = opponent(not self._color, self._rng, instance["seed"])
        self._game = LocalGame(seconds_per_player=None, full_turn_limit=120)
        self._game.start()
        self._phase = "sense"
        self._sensed = []
        self._last_move = None
        self._captured_by_opponent = None
        self._winner = None
        self._reason = None
        self._closed = False
        if not self._color:
            self._opponent_turn()

    def _move(self, requested):
        result = self._game.move(requested)
        self._game.end_turn()
        if self._game.is_over():
            self._game.end()
            self._winner = self._game.get_winner_color()
            self._reason = self._game.get_win_reason().name
            self._phase = "finished"
        return result

    def _opponent_turn(self):
        loss = self._game.opponent_move_results()
        sense = self._enemy.sense(loss, self._game.sense_actions())
        seen = self._game.sense(sense)
        request = self._enemy.choose(loss, seen, self._game.move_actions())
        _, taken, capture = self._move(request)
        self._enemy.result(request, taken, capture, finished=self._phase == "finished")
        self._captured_by_opponent = square_name(capture)

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
            "action_schema": {
                "type": "string", "pattern": r"pass|[a-h][1-8](?:[a-h][1-8][qrbn]?)?", "max_length": 5,
            },
            "actions": "Sense a square, request a UCI move, or pass in either phase.",
            "observation": "Only the controlled seat's native player feedback and candidate actions.",
        }

    def observe(self):
        return {
            "color": "white" if self._color else "black",
            "phase": self._phase,
            "starting_fen": chess.STARTING_FEN,
            "opponent_capture": self._captured_by_opponent,
            "sense_result": deepcopy(self._sensed),
            "last_move": deepcopy(self._last_move),
            "sense_actions": list(chess.SQUARE_NAMES) if self._phase == "sense" else [],
            "move_actions": [move.uci() for move in self._game.move_actions()] if self._phase != "finished" else [],
            "winner": self._winner_name(),
            "win_reason": self._reason,
        }

    def step(self, action):
        if self._closed or self._phase == "finished":
            raise ValueError("ReconChess episode closed")
        # A token outside the current phase's native actions leaves the game unchanged.
        if self._phase == "sense":
            if action != "pass" and action not in chess.SQUARE_NAMES:
                return Transition(0.0)
            square = None if action == "pass" else chess.parse_square(action)
            self._sensed = [[square_name(pos), None if piece is None else piece.symbol()]
                            for pos, piece in self._game.sense(square)]
            self._phase = "move"
            return Transition(0.0)

        try:
            move = None if action == "pass" else chess.Move.from_uci(action)
        except (TypeError, ValueError):
            return Transition(0.0)
        if move is not None and add_pawn_queen_promotion(self._game.board, move) not in self._game.move_actions():
            return Transition(0.0)
        requested, taken, captured = self._move(move)
        self._last_move = {
            "requested": move_name(requested), "taken": move_name(taken), "capture": square_name(captured),
        }
        if self._phase != "finished":
            self._phase = "sense"
            self._sensed = []
            self._opponent_turn()
        return Transition(float(self.success()), terminated=self._phase == "finished")

    def _winner_name(self):
        if self._winner is None:
            return None
        return "white" if self._winner else "black"

    def success(self):
        return self._winner is self._color

    def metrics(self):
        return {
            "success": int(self.success()), "winner": self._winner_name(), "win_reason": self._reason,
            "native_plies": len(self._game.board.move_stack),
        }

    def fingerprint(self):
        return state_hash({
            "opponent": self._enemy.state(),
            "board": self._game.board.fen(en_passant="fen"), "public": self.observe(),
            "metrics": self.metrics(), "rng": self._rng.getstate(),
        })

    video_fps = 4

    def frame(self):
        # The upstream replay board is a separate, verifier-only view of the truth FEN.
        if not hasattr(self, "_view"):
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
            from reconchess import GameHistory
            from reconchess.scripts.rc_replay import ReplayWindow
            self._view = ReplayWindow(GameHistory())
            self._view.perspective = self._color
            self._view.action_index = 0
        import pygame
        view = self._view
        view.actions = [{"fen": self._game.board.fen()}]
        view.draw_board()
        board = view.background.subsurface((0, 0, view.width, view.width))
        return pygame.surfarray.array3d(board).transpose(1, 0, 2)

    def close(self):
        self._enemy.close()
        self._closed = True
