"""Research openings and frozen opponents on top of the standard native Chess adapter."""
import hashlib
import time

from chess_native_adapter import Adapter as NativeAdapter
from contracts import Transition
from opponent_policy import choose, reply

WHITE, BLACK = "player_0", "player_1"
POLICY_DEADLINE_SECONDS = 2.5


class Adapter(NativeAdapter):
    def __init__(self, instance, assets=None):
        super().__init__(instance, assets)
        self.setup_plies = len(instance["opening_uci"])
        trace_path, self.trace_path = self.trace_path, None
        try:
            for uci in instance["opening_uci"]:
                actor = self.env.agent_selection
                mapping = self.legal_map(actor, self.env.observe(actor)["action_mask"])
                self.native_step(actor, reply(mapping, uci), mapping)
                if self.terminated or self.truncated:
                    raise ValueError("research opening terminated during setup")
            if self.env.agent_selection != WHITE:
                raise ValueError("research opening does not leave White to move")
            self.trace_digest = hashlib.sha256()
            self.refresh_observation([])
        except Exception:
            self.close()
            raise
        finally:
            self.trace_path = trace_path

    def step(self, action):
        if self.terminated or self.truncated:
            raise ValueError("episode closed")
        self.decisions += 1
        moves = [self.native_step(WHITE, action, self.white_legal)]
        reward = self.rewards[0]
        if not (self.terminated or self.truncated):
            legal = self.legal_map(BLACK, self.env.observe(BLACK)["action_mask"])
            started = time.monotonic()
            response = choose(self.instance, self.board, legal)
            if time.monotonic() - started >= POLICY_DEADLINE_SECONDS:
                raise RuntimeError("trusted Chess opponent exceeded its decision deadline")
            moves.append(self.native_step(BLACK, response, legal))
            reward += self.rewards[0]
        self.refresh_observation(moves)
        return Transition(float(reward), self.terminated, self.truncated)

    def metrics(self):
        m = super().metrics()
        plies = m["total_board_plies"] - self.setup_plies
        m.update(setup_plies=self.setup_plies, agent_legal_plies=(plies + 1) // 2, opponent_plies=plies // 2)
        return m
