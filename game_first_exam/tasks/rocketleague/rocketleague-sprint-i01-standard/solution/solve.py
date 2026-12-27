"""Make the first touch, then defend the left goal after the native restart."""


def solve(game):
    # Release boost briefly just before contact to keep the ball low.
    opening = ["boost_right"] * 11 + ["right"] * 3 + ["boost_right"] * 5
    state = game.observe()
    while not state["done"]:
        step = state["step"]
        score = state["observation"]
        if step < len(opening):
            action = opening[step]
        elif score["goals_for"] > score["goals_against"]:
            action = "wait"
        else:
            action = "right"
        state = game.step(action, expected_step=step)


if __name__ == "__main__":
    from game_client import GameClient

    solve(GameClient())
