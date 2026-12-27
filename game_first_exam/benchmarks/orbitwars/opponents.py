"""Public-board opponents. No access to submissions or future maps."""
from math import atan2, cos, hypot, sin, log, ceil

from kaggle_environments.envs.orbit_wars import orbit_wars as native


def future(p, omega, dt):
    x, y = p[2] - 50, p[3] - 50
    if hypot(x, y) + p[4] >= 50:
        return p[2], p[3]
    angle = omega * dt
    c, s = cos(angle), sin(angle)
    return 50 + x*c - y*s, 50 + x*s + y*c


def speed(count):
    return min(6, 1 + 5 * (log(count) / log(1000)) ** 1.5)


def lead(home, target, omega, ships, initial):
    """Estimate time to the near edge of a moving planet."""
    x, y = home[2:4]
    tx, ty = target[2:4]
    pace = speed(ships)
    for _ in range(5):
        distance = hypot(tx - x, ty - y) - home[4] - target[4] - 0.1
        eta = max(1, ceil(distance / pace))
        tx, ty = future(target, omega, max(0, eta - 0.35 - initial))
    return eta, tx, ty


def incoming(home, obs, seat):
    """Estimate near-term threats from fleets visible to every player."""
    reserve = 0
    for _, owner, x, y, angle, _, ships in obs["fleets"]:
        if owner == seat:
            continue
        dx, dy = cos(angle), sin(angle)
        d = (home[2] - x) * dx + (home[3] - y) * dy
        if d <= 0 or d > 30:
            continue
        eta = d / speed(ships)
        if eta > 7:
            continue
        tx, ty = future(home, obs["angular_velocity"], eta)
        if abs((tx - x) * dy - (ty - y) * dx) <= home[4]:
            reserve += max(0, ships - int(eta) * home[6])
    return reserve


def moves(obs, seat, style, targets, turns):
    if style == "starter":
        return native.starter_agent(dict(obs, player=seat))
    # Resource acquisition, rival pressure, or retention of local reserves.
    growth, pressure, buffer = {
        "navigator": (1.45, 1.15, 0),
        "vanguard": (1.05, 0.5, 0),
        "sentinel": (1.25, 0.85, 2),
    }[style]
    tick = obs["step"]
    clock = turns - tick
    omega = obs["angular_velocity"]
    actions = []
    homes = [p for p in obs["planets"] if p[1] == seat]
    for home in sorted(homes, key=lambda p: -p[5]):
        stock = home[5] - max(buffer * home[6], incoming(home, obs, seat))
        if stock < 1:
            continue
        offers = []
        for p in obs["planets"]:
            pid, rival, _, _, _, guard, production = p
            if rival == seat or guard >= stock or pid in obs["comet_planet_ids"]:
                continue
            if targets.get(pid, -1) > tick:
                continue
            ships = guard + 1 if rival < 0 else stock
            eta, tx, ty = lead(home, p, omega, ships, tick == 0)
            if eta >= clock or native.point_to_segment_distance((50, 50), home[2:4], (tx, ty)) < 10.3:
                continue
            if rival >= 0 and ships <= guard + eta * production:
                continue
            if rival < 0 and production * (clock - eta) <= guard:
                continue
            cost = (eta + 0.55 * guard + 1) / production ** growth
            if rival >= 0:
                cost *= pressure
            offers.append((cost, pid, atan2(ty - home[3], tx - home[2]), ships, eta))
        if offers:
            _, target, angle, ships, eta = min(offers)
            targets[target] = tick + eta
            actions.append([home[0], angle, ships])
    return actions
