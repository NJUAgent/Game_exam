"""Mission ids and benchmark acceptance windows, all values in SI units."""

MISSIONS = {
    "firstlight": ("1-1", {}),
    "horizon": ("1-2", {"altitude": (160_000, 300_000), "speed": (7_550, 8_050)}),
    "carrier": ("1-3", {"periapsis": (145_000, 300_000), "apoapsis": (3_000_000, 5_500_000)}),
    "apex": ("2-1", {"periapsis": (150_000, 270_000), "apoapsis": (700_000, 2_500_000)}),
    "bridge": ("2-2", {"periapsis": (150_000, 400_000), "apoapsis": (32_000_000, 44_000_000)}),
    "sentinel": ("2-3", {"periapsis": (210_000, 280_000), "apoapsis": (34_000_000, 39_000_000)}),
    "artemis": ("3-2", {"periapsis": (200_000, 500_000), "fuel": (6_300, None)}),
    "eagle": ("3-3", {"periapsis": (100_000, 250_000), "fuel": (8_200, None)}),
    "ares": ("4-1", {"periapsis": (160_000, 230_000), "fuel": (3_300, None)}),
    "pathfinder": ("4-2", {"periapsis": (170_000, 240_000), "fuel": (10_000, None)}),
}
