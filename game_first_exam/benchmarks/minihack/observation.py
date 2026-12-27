"""Public text representation of MiniHack's 9×9 player crop. No engine imports."""


def text_fields(observation: dict) -> dict:
    rows = observation["chars_crop"]
    if len(rows) != 9 or any(len(row) != 9 for row in rows):
        raise ValueError("expected a 9x9 player crop")
    fields = {k: observation[k] for k in ("blstats", "glyphs_crop", "colors_crop", "specials_crop")}
    fields["message"] = bytes(observation["message"]).split(b"\0", 1)[0].decode("utf-8", "replace")
    fields["map"] = ["".join(map(chr, row)) for row in rows]
    return fields
