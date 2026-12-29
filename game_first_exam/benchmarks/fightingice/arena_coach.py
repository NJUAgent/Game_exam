"""Two fixed GARNET sparring policies. The third coach is native MctsAi23i."""
from pathlib import Path

from pyftg import CommandCenter, Key


class AI:
    def initialize(self, game_data, player_number):
        self.side = player_number
        self.level = int(Path(__file__).with_name("level.txt").read_text())
        self.commands = CommandCenter()
        self.key = Key()

    def get_information(self, frame, can_act):
        self.frame = frame
        self.can_act = can_act

    def processing(self):
        self.key = Key()
        if self.frame.empty_flag or self.frame.current_frame_number <= 0:
            return
        self.commands.set_frame_data(self.frame, self.side)
        if self.can_act and not self.commands.get_skill_flag():
            me = self.frame.get_character(self.side)
            opponent = self.frame.get_character(not self.side)
            gap = abs(me.x - opponent.x)
            if self.level == 1:
                action = "6" if gap > 80 else "B"
            elif gap > 155:
                action = "DASH"
            elif not opponent.attack_data.empty_flag and gap < 115:
                action = "1"
            elif gap > 90:
                action = "STAND_FB"
            else:
                action = "2 B"
            self.commands.command_call(action)
        if self.commands.get_skill_flag():
            self.key = self.commands.get_skill_key()

    def input(self):
        return self.key

    def round_end(self, result):
        self.commands.skill_cancel()

    def game_end(self):
        pass

    def close(self):
        pass
