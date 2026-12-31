"""Run the frozen Catan schedule against an isolated submitted player."""
import hashlib
from pathlib import Path

from instance_schema import MAX_TURNS, TARGET, schedule, validate_exam


class InvalidCallback(Exception):
    """The submitted program failed to provide an SDK action."""


def play(group, seed, seat, order, call, evidence):
    from catan.engine.engine import CatanEngine, true_vp
    from catan.engine.logger import GameLogger
    from catan.models import actions
    from city_bot import CityBot
    from submissions.dev_card_bot import DevCardBot
    from submissions.heuristic_bot import HeuristicBot
    from match_evidence import NAMES, check_replay, folder

    class ExamEngine(CatanEngine):
        def _run_setup(self, state, players):
            super()._run_setup(state, players)
            self.start_vp = true_vp(state, seat)

    class Remote:
        def __getattr__(self, method):
            def answer(state, *args):
                obj = call(method, state.model_dump(mode="json"),
                           *[v if isinstance(v, int) else v.model_dump(mode="json") for v in args])
                if not isinstance(obj, dict) or not isinstance(obj.get("action"), str):
                    raise InvalidCallback("invalid_reply")
                try:
                    return types[obj["action"]].model_validate(obj)
                except (KeyError, ValueError) as exc:
                    raise InvalidCallback("invalid_reply") from exc
            return answer

    types = {cls.model_fields["action"].default: cls for cls in vars(actions).values()
             if isinstance(cls, type) and "action" in getattr(cls, "model_fields", {})}
    bots = dict(C=CityBot, D=DevCardBot, H=HeuristicBot)
    players = [Remote() if ch == "X" else bots[ch](i, seed) for i, ch in enumerate(order)]
    engine = ExamEngine(seed=seed)
    if engine._max_turns != MAX_TURNS:
        raise RuntimeError("Unexpected native turn limit")
    logger = GameLogger(log_dir=str(folder(evidence, group, seed, seat)))
    try:
        result = engine.run_game(players, logger=logger, player_names=[NAMES[ch] for ch in order])
    finally:
        logger.close()
    final = result.final_vp[seat]
    row = dict(group=group, seat=seat, seed=seed, order=order, win=result.winner_id == seat,
               vp=final, setup=engine.start_vp, limit=TARGET,
               place=1 + sum(v > final for v in result.final_vp.values()),
               turns=result.turn_number, turn_limit=result.hit_turn_limit)
    row["game_id"], row["replay_sha256"] = check_replay(evidence, row)
    return row


def run(cfg, connect, evidence):
    validate_exam(cfg)
    path = Path(__file__).with_name("city_bot.py")
    if hashlib.sha256(path.read_bytes()).hexdigest() != cfg["citybot_sha256"]:
        raise RuntimeError("The installed CityBot differs from the frozen policy")
    for group, seed, seat, order in schedule(cfg):
        with connect() as ask:
            def call(*args):
                try:
                    return ask(*args)
                except TimeoutError as exc:
                    raise InvalidCallback("callback_timeout") from exc

            try:
                if call("init", seat) is not True:
                    raise InvalidCallback("invalid_init")
                row = play(group, seed, seat, order, call, evidence)
            except InvalidCallback as exc:
                row = dict(group=group, seed=seed, seat=seat, order=order,
                           invalid=True, failure=str(exc))
        yield row
