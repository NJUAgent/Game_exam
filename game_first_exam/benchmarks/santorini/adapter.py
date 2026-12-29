"""Preserve GameBench's alternating-worker Santorini using its native Board."""
import ast

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from api.classes import Action, Agent
from games.santorini.santorini import Santorini
from match_adapter import MatchAdapter
from santorini_search import choose, choose_one_ply

SEARCH_NODES = {7: 13000, 8: 22000}


def terminal(board):
    pawn = board.get_playing_pawn()
    if board.winner_player_number is not None:
        return 1000 if board.winner_player_number == pawn.player_number else -1000
    if not board.get_possible_movement_positions(pawn):
        return -1000
    return None


class Adapter(MatchAdapter):
    def setup(self):
        self.native = Santorini(colored_output=False)
        self.native.agent_1_kwargs = self.native.agent_2_kwargs = {"agent_type_id": "game-exam"}
        self.native.init_game(Agent, Agent)
        self.board = self.native.board

    def placing(self):
        return self.board.turn_number <= self.board.nb_pawns

    def turn(self):
        return self.board.get_playing_pawn().player_number - 1

    def result(self):
        winner = self.board.winner_player_number
        if winner is None and terminal(self.board) == -1000:
            winner = 2 - self.turn()
        return None if winner is None else [int(winner == 1), int(winner == 2)]

    def legal(self):
        agent = self.native.agents[self.turn()]
        if self.placing():
            _, self.actions = self.native.get_pawn_placement_observation(agent)
        else:
            _, self.actions, self.plays = self.native.get_move_build_observation(agent)
        return self.actions.predefined

    def apply(self, action):
        if self.placing():
            self.native.place_pawn(Action(action), self.actions)
        else:
            self.native.play_turn(Action(action), self.actions, self.plays)

    def choose(self, depth, rng):
        if self.placing():
            return min(self.options, key=lambda action: (
                sum(abs(n - 2) for n in ast.literal_eval(action)), rng.random()))
        if depth == 1:
            move, build = choose_one_ply(self.board, rng)
        else:
            move, build = choose(self.board, depth, SEARCH_NODES[depth], rng)
        play = divmod(move, 5), divmod(build, 5)
        return next(action for action, coords in self.plays.items() if coords == play)

    def public_board(self):
        return {"board": self.native.board_string_for_agent(), "phase": "place" if self.placing() else "move-build",
                "ply": self.board.turn_number - 1,
                "worker": None if self.returns is not None else self.native.pawn_letter(self.board.get_playing_pawn())}

    def frame(self):
        image = Image.new("RGB", (512, 512), "#1f2d3b")
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=30)
        draw.text((40, 26), "Santorini", font=font, fill="white")
        draw.text((40, 453), f"Ply {self.board.turn_number - 1}  |  {self.observe()['outcome'] or 'in play'}",
                  font=font, fill="white")
        for r, row in enumerate(self.native.get_board_matrix()):
            for c, cell in enumerate(row):
                x, y = 51 + c * 82, 65 + r * 73
                color = ("#dae6eb", "#adcdd9", "#87b8c8", "#60a0b6", "#536a77")[cell.level]
                draw.rectangle((x, y, x + 75, y + 66), fill=color)
                draw.text((x + 37, y + 33), f"{cell.level}{cell.pawn_letter}", anchor="mm", font=font,
                          fill="#ab2929" if cell.pawn_letter in "XY" else "#0d3757")
        return np.asarray(image)
