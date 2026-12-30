"""Public helpers derived exclusively from the observed tile IDs."""
import base64
import struct


def tiles(observation):
    return struct.unpack("<12000H", base64.b64decode(observation["map"]))


def buildable(observation, tool, limit=200):
    """Upstream buildable sampling. Clear terrain does not guarantee placement."""
    size = {"residential": 3, "commercial": 3, "industrial": 3, "police": 3, "fire": 3,
            "coal": 4, "nuclear": 4, "port": 4, "stadium": 4, "airport": 6}.get(tool, 1)
    grid = tiles(observation)
    offset = int(size > 1)
    clear = [v == 0 or 21 <= v <= 39 for v in grid]
    points = [(x + offset, y + offset) for y in range(101 - size) for x in range(121 - size)
              if all(clear[(y + dy) * 120 + x + dx] for dy in range(size) for dx in range(size))]
    if limit is None:
        return points
    if limit <= 0:
        raise ValueError("limit must be positive")
    return points[::max(1, len(points) // limit)][:limit]
