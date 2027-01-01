"""Never reconstruct a map or expose the ASCII board in Vision mode."""
PROFILE = "ascii-v1"
MODES = ("text", "image")
KEEP_IMAGES = True


def window(state):
    return 6, 1


def fields(state, spec, memory):
    obs = state["observation"]
    keys = ("room", "camera", "game_status", "action_count", "gems_collected",
            "gems_total", "visited_rooms", "rooms_visited", "last", "error")
    if "image_png_base64" not in obs:
        keys += ("level", "player", "gems_remaining_in_room", "novel_state")
    return {k: obs[k] for k in keys}
