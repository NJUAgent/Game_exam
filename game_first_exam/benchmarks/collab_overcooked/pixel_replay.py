"""Draw native Collab-Overcooked states with the pinned Overcooked-AI sprite sheets."""

import json
from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path("/bench/replay-assets")
TILE = 15
TERRAIN = {" ": "floor", "X": "counter", "D": "dishes", "S": "serve", "P": "pot"}
STATIONS = {"C": "chopping_board", "P": "pot", "O": "oven", "B": "blender"}
DIRECTIONS = {(0, -1): "NORTH", (0, 1): "SOUTH", (-1, 0): "WEST", (1, 0): "EAST"}

# Shape, highlight, and shadow for every raw ingredient added to the classic atlas.
RAW_ART = {
    "apple": ("fruit", "#e45b40", "#9a302c"),
    "carrot": ("root", "#ff993b", "#d85829"),
    "potato": ("tuber", "#dca65f", "#875536"),
    "tofu": ("block", "#fff2c7", "#cbb385"),
    "bell_pepper": ("fruit", "#69a33f", "#35632e"),
    "sweet_potato": ("tuber", "#c97963", "#7d3e4f"),
    "egg": ("egg", "#fff6df", "#d5ac7e"),
    "mushroom": ("cap", "#d8ac77", "#98643a"),
    "pumpkin": ("pumpkin", "#ffaa45", "#c85422"),
    "corn": ("corn", "#ffdc60", "#bd8c25"),
    "green_bean": ("pods", "#85bd56", "#467b35"),
    "lentil": ("seeds", "#d29657", "#8c5941"),
    "eggplant": ("long", "#9b6cbb", "#58356e"),
    "chickpea": ("seeds", "#e7be76", "#af7e48"),
    "zucchini": ("long", "#72a751", "#376143"),
    "beef": ("steak", "#dc6f62", "#a74144"),
    "peanut": ("pods", "#ddb474", "#947049"),
    "chicken": ("leg", "#efa098", "#b95853"),
    "spinach": ("leaf", "#64aa55", "#32684a"),
    "coconut": ("coconut", "#f8edce", "#875b40"),
    "broccoli": ("floret", "#64aa49", "#2d6a40"),
    "bean": ("seeds", "#af625a", "#704149"),
    "cauliflower": ("floret", "#f9e8c5", "#aab271"),
    "pea": ("seeds", "#a7cb63", "#65893e"),
    "romaine_lettuce": ("leaf", "#afc967", "#5d8d45"),
    "taro": ("tuber", "#bb9eb3", "#775e77"),
    "green_pea": ("seeds", "#67b052", "#367b45"),
}

# Coordinates are drawn at sprite resolution and enlarged with nearest-neighbor sampling.
SHAPES = {
    "fruit": (((3, 4), (5, 3), (8, 4), (10, 3), (12, 5), (12, 9), (10, 12), (5, 12), (3, 9)), ((7, 3), (7, 1), (10, 1), (9, 3))),
    "root": (((2, 12), (4, 7), (8, 4), (11, 6), (9, 9)), ((8, 4), (9, 1), (11, 3), (13, 2), (12, 6))),
    "tuber": (((2, 8), (4, 4), (9, 3), (13, 6), (12, 10), (9, 12), (5, 11)), ()),
    "block": (((2, 5), (8, 2), (12, 5), (12, 10), (6, 12), (2, 9)), ()),
    "egg": (((6, 2), (8, 2), (11, 6), (11, 10), (9, 12), (5, 12), (3, 10), (3, 7)), ()),
    "cap": (((6, 7), (9, 7), (10, 12), (5, 12)), ((2, 7), (4, 4), (7, 3), (11, 4), (13, 7), (12, 8), (3, 8))),
    "pumpkin": (((2, 6), (4, 4), (10, 4), (12, 6), (12, 10), (10, 12), (4, 12), (2, 10)), ((7, 4), (7, 2), (10, 2), (9, 4))),
    "corn": (((4, 10), (5, 5), (9, 2), (12, 3), (11, 8), (7, 12)), ((3, 12), (3, 7), (6, 9), (9, 8), (7, 12))),
    "pods": (((2, 10), (4, 6), (7, 7), (10, 3), (13, 3), (12, 7), (8, 11), (4, 12)), ()),
    "long": (((2, 9), (3, 6), (9, 3), (12, 4), (12, 7), (8, 11), (4, 12)), ((9, 4), (11, 2), (13, 3), (12, 5))),
    "steak": (((2, 6), (5, 3), (10, 3), (13, 6), (12, 10), (8, 12), (4, 11), (2, 9)), ()),
    "leg": (((2, 7), (3, 4), (7, 3), (10, 6), (9, 9), (6, 11), (3, 10)), ((8, 8), (11, 10), (13, 10), (12, 12), (10, 12))),
    "leaf": (((3, 11), (3, 6), (7, 3), (12, 2), (12, 7), (10, 10), (6, 12)), ()),
    "coconut": (((2, 7), (4, 4), (10, 4), (12, 7), (11, 11), (7, 13), (3, 11)), ()),
    "floret": (((6, 6), (9, 6), (9, 12), (5, 12)), ((2, 5), (4, 3), (6, 3), (8, 2), (10, 3), (12, 5), (11, 8), (4, 8))),
}


def sprite():
    image = Image.new("RGBA", (TILE, TILE))
    return image, ImageDraw.Draw(image)


def raw_sprite(shape, light, dark):
    image, draw = sprite()
    if shape == "seeds":
        for x, y in ((4, 5), (8, 4), (3, 9), (8, 9)):
            draw.ellipse((x, y, x + 3, y + 3), fill=dark)
            draw.point((x + 1, y + 1), fill=light)
        return image
    body, extra = SHAPES[shape]
    draw.polygon(body, fill=light, outline=dark)
    if extra:
        detail = {"cap": dark, "leg": "#fff1d5", "floret": light}.get(shape, "#618849")
        draw.polygon(extra, fill=detail, outline=dark)
    if shape == "leaf":
        draw.line((3, 12, 9, 5), fill=dark)
    elif shape in {"coconut", "block", "pumpkin", "corn", "steak"}:
        draw.line((5, 8, 8, 9, 11, 7), fill=dark)
    else:
        draw.point((7, 7), fill=dark)
    return image


def atlas(path, name):
    metadata = json.loads((path / f"{name}.json").read_text(encoding="utf-8"))["frames"]
    with Image.open(path / f"{name}.png") as source:
        sheet = source.convert("RGBA")
    sprites = {}
    for filename, entry in metadata.items():
        x, y, width, height = (entry["frame"][key] for key in ("x", "y", "w", "h"))
        sprites[filename.removesuffix(".png")] = sheet.crop((x, y, x + width, y + height))
    return sprites


def station_tiles(terrain, raw):
    tiles = {key: terrain[name] for key, name in TERRAIN.items()}
    for key in "ICOB":
        tile = tiles["X"].copy()
        draw = ImageDraw.Draw(tile)
        if key == "I":
            draw.rectangle((1, 3, 13, 12), fill="#9c6333", outline="#634122")
            for name, xy in (("carrot", (1, 2)), ("apple", (6, 2)), ("egg", (4, 6))):
                tile.alpha_composite(raw[name].resize((8, 8), Image.Resampling.NEAREST), xy)
        elif key == "C":
            draw.rectangle((2, 3, 12, 11), fill="#e6ac68", outline="#986334")
            draw.polygon(((4, 8), (9, 4), (10, 6), (6, 9)), fill="#e9edf0")
            draw.line((3, 10, 5, 8), fill="#493137", width=2)
        elif key == "O":
            draw.rectangle((2, 2, 12, 12), fill="#68727f", outline="#303542")
            draw.rectangle((4, 5, 10, 10), fill="#383745", outline="#252531")
            draw.line((5, 6, 9, 6), fill="#bfc4cc")
            draw.point((10, 3), fill="#f09b60")
        else:
            draw.rectangle((4, 10, 10, 12), fill="#535565", outline="#333641")
            draw.polygon(((3, 3), (11, 3), (9, 9), (5, 9)), fill="#9ed1bc", outline="#4e817a")
            draw.line((4, 2, 10, 2), fill="#414a57", width=2)
            draw.line((5, 7, 9, 7), fill="#78aa8f")
        tiles[key] = tile
    return tiles


def readable(name):
    return name.replace("_", " ")


class KitchenRenderer:
    def __init__(self, mdp, assets=ASSETS):
        self.chefs = atlas(assets, "chefs")
        originals = atlas(assets, "objects")
        self.food = {name: originals[name] for name in ("onion", "tomato", "dish")}
        self.food.update({name: raw_sprite(*art) for name, art in RAW_ART.items()})
        self.tiles = station_tiles(atlas(assets, "terrain"), self.food)
        self.recipes = mdp.Recipe.recipe_list
        self.methods = {name: method for method, recipes in mdp.recipes.items() for name in recipes}
        self.grid = mdp.terrain_mtx
        self.exam_order = mdp.start_order_list[0] if mdp.one_task_mode else None
        self.labels = {20: ImageFont.load_default(size=20), 15: ImageFont.load_default(size=15)}
        self.board = Image.new("RGBA", (TILE * len(self.grid[0]), TILE * len(self.grid)))
        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                self.board.alpha_composite(self.tiles[tile], (x * TILE, y * TILE))
        for name in (*mdp.default_ingredients, *self.recipes):
            self.food_sprite(name)

    def food_sprite(self, name):
        if name in self.food:
            return self.food[name]
        recipe = self.recipes[name]
        components = [self.food_sprite(child) for child in recipe["recipe"]]
        image, draw = sprite()
        if self.methods[name] == "chopping_board" or name.endswith("_slices"):
            positions, size = ((1, 7), (5, 5), (8, 3)), 6
            if self.methods[name] != "chopping_board":
                draw.ellipse((2, 5, 13, 12), fill="#9d5e40", outline="#603c31")
        elif self.methods[name] == "blender":
            draw.ellipse((2, 6, 12, 12), fill="#c7ad70", outline="#746257")
            positions, size = ((3, 5), (7, 5)), 6
        elif name.endswith(("_stew", "_soup")):
            draw.ellipse((1, 4, 13, 12), fill="#efe0b4", outline="#8f745b")
            draw.ellipse((2, 5, 12, 9), fill="#bd864a")
            positions, size = ((2, 4), (6, 4), (8, 5)), 5
        elif name.endswith("_patty"):
            draw.ellipse((1, 5, 13, 12), fill="#b07449", outline="#6d4233")
            positions, size = ((2, 5), (5, 5), (8, 5)), 5
        else:
            draw.ellipse((1, 9, 13, 12), fill="#c99965", outline="#86583d")
            positions, size = ((2, 1),), 11
        for index, xy in enumerate(positions):
            image.alpha_composite(components[index % len(components)].resize((size, size), Image.Resampling.NEAREST), xy)
        self.food[name] = image
        return image

    def object_sprite(self, obj):
        if obj.catagory == "with_dish":
            image = self.food["dish"].copy()
            image.alpha_composite(self.food_sprite(obj.name).resize((11, 11), Image.Resampling.NEAREST), (2, 1))
            return image
        return self.food_sprite(obj.name)

    def batch(self, obj):
        target, _, elapsed = obj.state
        if isinstance(target, str):
            recipe = self.recipes[target]
            total = recipe["cook_time"]
            if elapsed >= total:
                return [target], "Ready", 1
            return recipe["recipe"], f"Processing {elapsed}/{total}", elapsed / total
        return target, "Loaded", 0

    def frame(self, env):
        state = env.state
        board = self.board.copy()
        stations = []
        for obj in state.objects.values():
            x, y = obj.position
            tile = self.grid[y][x]
            pos = (x * TILE, y * TILE)
            if tile in STATIONS and obj.state:
                items, status, progress = self.batch(obj)
                for index, item in enumerate(items):
                    icon = self.food_sprite(item).resize((7, 7), Image.Resampling.NEAREST)
                    board.alpha_composite(icon, (pos[0] + 2 + 3 * index, pos[1] + 4))
                draw = ImageDraw.Draw(board)
                draw.rectangle((pos[0] + 2, pos[1] + 11, pos[0] + 12, pos[1] + 13), fill="#322e32")
                color = "#6eb678" if status == "Ready" else "#ffcc75"
                draw.line((pos[0] + 3, pos[1] + 12, pos[0] + 3 + round(8 * progress), pos[1] + 12), fill=color)
                stations.append((f"{readable(STATIONS[tile]).title()}  /  {status}",
                                 ", ".join(map(readable, items)), "#ffdc9d"))
            else:
                board.alpha_composite(self.object_sprite(obj), pos)
                if tile == "X":
                    stations.append((f"Counter ({x + 1}, {y + 1})", readable(obj.name), "#e8baa2"))
        for player, hat in zip(state.players, ("blue", "green"), strict=True):
            x, y = (coordinate * TILE for coordinate in player.position)
            direction = DIRECTIONS[player.orientation]
            board.alpha_composite(self.chefs[direction], (x, y))
            board.alpha_composite(self.chefs[f"{direction}-{hat}hat"], (x, y))
            if player.held_object:
                icon = self.object_sprite(player.held_object).resize((8, 8), Image.Resampling.NEAREST)
                dx, dy = player.orientation
                board.alpha_composite(icon, (x + 4 + dx * 3, y + 4 + dy * 3))

        width, height = board.width * 7, board.height * 7
        frame = Image.new("RGB", (width + 282, max(height + 144, 680)), "#252326")
        frame.paste(board.resize((width, height), Image.Resampling.NEAREST).convert("RGB"), (20, 114))
        draw = ImageDraw.Draw(frame)
        draw.text((20, 16), "Collab-Overcooked", font=self.labels[20], fill="#ffdc9d")
        order = ", ".join(map(readable, state.order_list)) or "Order complete"
        if self.exam_order and env.cumulative_sparse_rewards > 0:
            order = f"Served: {readable(self.exam_order)}"
        draw.text((20, 48), order, font=self.labels[20], fill="#f8ead5")
        draw.text((20, 80), f"Score {env.cumulative_sparse_rewards}   |   Step {env.t}/{env.horizon}",
                  font=self.labels[15], fill="#e8baa2")
        text_x, text_y = width + 40, 116
        rows = [(role, readable(p.held_object.name) if p.held_object else "Empty hands", color)
                for p, role, color in zip(state.players, ("Chef", "Assistant"), ("#98c4ff", "#98dca3"), strict=True)]
        for title, value, color in rows + stations:
            lines = wrap(value, 28)
            if text_y + 22 + 17 * len(lines) > frame.height - 16:
                break
            draw.text((text_x, text_y), title, font=self.labels[15], fill=color)
            draw.multiline_text((text_x, text_y + 22), "\n".join(lines), font=self.labels[15], fill="#f8ead5")
            text_y += 38 + 17 * len(lines)
        errors = getattr(state, "error_message", ())
        if errors:
            draw.multiline_text((20, height + 120), "\n".join(wrap(errors[-1], 100)[:2]),
                                font=self.labels[15], fill="#ffa597")
        elif env.is_done() and state.order_list:
            draw.text((20, height + 120), "Time limit reached", font=self.labels[15], fill="#ffa597")
        # H.264 with YUV420P requires even dimensions.
        return frame.crop((0, 0, frame.width - frame.width % 2, frame.height - frame.height % 2))
