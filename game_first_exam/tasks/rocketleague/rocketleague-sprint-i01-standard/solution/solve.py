"""Read the opposing car in the public RGB screenshot, without third party packages."""
from base64 import b64decode
from struct import unpack_from
from zlib import decompress


def car_advancing(image_png_base64):
    data = b64decode(image_png_base64)
    width, height, depth, color = unpack_from(">IIBB", data, 16)
    assert (width, height, depth, color) == (1024, 384, 8, 2)
    parts = []
    offset = 8
    while offset < len(data):
        size, kind = unpack_from(">I4s", data, offset)
        if kind == b"IDAT":
            parts.append(data[offset + 8:offset + 8 + size])
        offset += size + 12
    raw = decompress(b"".join(parts))
    stride = width * 3 + 1
    above = bytearray(stride - 1)
    orange = 0
    for y in range(350):
        start = stride * y
        filt = raw[start]
        row = bytearray(raw[start + 1:start + stride])
        if filt:
            for i, v in enumerate(row):
                left = row[i-3] if i >= 3 else 0
                up = above[i]
                if filt == 1:
                    pred = left
                elif filt == 2:
                    pred = up
                elif filt == 3:
                    pred = (left + up) // 2
                else:
                    diag = above[i-3] if i >= 3 else 0
                    p = left + up - diag
                    a, b, c = abs(p-left), abs(p-up), abs(p-diag)
                    pred = left if a <= b and a <= c else up if b <= c else diag
                row[i] = (v + pred) & 255
        if y >= 320:
            for x in range(470, 825):
                r, g, b = row[3*x:3*x+3]
                orange += r > 175 and 75 < g < 170 and b < 84
        above = row
    return orange > 80


def solve(game):
    # Press the car into an advancing opponent. When it waits at its goal,
    # change the speed profile to line up a different touch on the ball.
    moves = ["boost_right"] * 16
    state = game.observe()
    while not state["done"]:
        step = state["observation"]["period_step"]
        if step == 0:
            moves = ["boost_right"] * 16
        if step == 11:
            screenshot = state["observation"]["image_png_base64"]
            if not car_advancing(screenshot):
                moves = ["boost_right"] * 11 + ["right"] * 3 + ["boost_right"] * 5
        action = moves[step] if step < len(moves) else "right"
        state = game.step(action, expected_step=state["step"])


if __name__ == "__main__":
    from game_client import GameClient

    solve(GameClient())
