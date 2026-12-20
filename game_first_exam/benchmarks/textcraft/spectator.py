"""Full-map replay only. The player receives the native fog-of-war text."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLORS = ("#4be3d1", "#ff9876")
TERRAIN = {"impassable": "#101a25", "high_ground": "#345154", "ramp": "#52756b",
           "resource_low": "#765f32", "resource_high": "#897531", "open": "#203447"}


def draw_match(state, opponent):
    image = Image.new("RGB", (896, 576), "#0c1420")
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size=16, color="#f5fafb"):
        draw.text((x, y), text, fill=color, font=ImageFont.load_default(size=size))

    for y, row in enumerate(state.map.terrain):
        for x, tile in enumerate(row):
            left, top = 32 + 16*x, 32 + 16*y
            draw.rectangle((left, top, left+14, top+14), TERRAIN[tile])
    for node in state.map.resource_nodes:
        if node.reserve:
            x, y = node.position
            draw.regular_polygon((40+16*x, 40+16*y, 7), 4, rotation=45, fill="#ffdc71")

    label(574, 32, "TEXTCRAFT", 31)
    label(574, 75, state.map.name.upper() + "   /   1v1", 16, "#98b5ca")
    for player, color, top in zip(state.players, COLORS, (129, 281)):
        base = next((s for s in player.structures if s.structure_type == "command_center"), None)
        hp = base.hp if base else 0
        name = "P1    PLAYER" if player.id == 1 else "P2    " + opponent.upper()
        label(574, top, name, 21, color)
        label(574, top+36, f"BASE   {hp} HP")
        draw.rectangle((574, top+64, 860, top+71), "#243746")
        if hp > 0:
            draw.rectangle((574, top+64, 574+round(286*hp/base.max_hp), top+71), color)
        label(574, top+86, f"{len(player.units)} units     /     {player.resources} resources", 16, "#c1d3e0")
        for s in player.structures:
            x, y = (40 + 16*i for i in s.position)
            r = 12 if s is base else 7
            draw.rectangle((x-r, y-r, x+r, y+r), "#13202a", color, 2)
            if s is base:
                draw.rectangle((x-5, y-5, x+5, y+5), color)
        for unit in player.units:
            x, y = (40 + 16*i for i in unit.position)
            r = 4 if unit.unit_type == "worker" else 6
            draw.ellipse((x-r, y-r, x+r, y+r), color, "#0c1420")
            if unit.id in state.fired_unit_ids:
                draw.ellipse((x-3, y-3, x+3, y+3), "white")
    draw.line((574, 423, 860, 423), "#314352")
    label(574, 444, f"TICK   {state.tick:03d} / 500", 19, "#98b5ca")
    status = "IN PLAY"
    if state.game_over:
        status = f"P{state.winner} WINS" if state.winner else "DRAW"
    label(574, 482, status, 30, COLORS[state.winner-1] if state.winner else "#ffffff")
    return np.asarray(image)
