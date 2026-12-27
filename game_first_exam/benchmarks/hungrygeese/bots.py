"""Public-state opponents on the native 11 by 7 wrapping board."""
from collections import deque

DIRECTIONS = ("NORTH", "EAST", "SOUTH", "WEST")


def neighbours(cell):
    row, col = divmod(cell, 11)
    return (((row - 1) % 7) * 11 + col, row * 11 + (col + 1) % 11,
            ((row + 1) % 7) * 11 + col, row * 11 + (col - 1) % 11)


ADJ = [neighbours(p) for p in range(77)]


def distance(p, q):
    dx = abs(p % 11 - q % 11)
    dy = abs(p // 11 - q // 11)
    return min(dx, 11 - dx) + min(dy, 7 - dy)


DIST = [[distance(p, q) for q in range(77)] for p in range(77)]


def flood(sources, blocked):
    """Shortest accessible distance from any unblocked source."""
    wave = {p for p in sources if p not in blocked}
    seen = {p: 0 for p in wave}
    depth = 0
    while wave:
        wave = {q for p in wave for q in ADJ[p] if q not in seen and q not in blocked}
        depth += 1
        seen.update(dict.fromkeys(wave, depth))
    return seen


def timed_paths(starts, delay):
    """Earliest reach under a no-growth tail-release forecast."""
    seen = {p: 1 for p in starts if delay.get(p, 0) <= 1}
    queue = deque(seen)
    while queue:
        p = queue.popleft()
        next_turn = seen[p] + 1
        for q in ADJ[p]:
            if q not in seen and delay.get(q, 0) <= next_turn:
                seen[q] = next_turn
                queue.append(q)
    return seen


class Controller:
    """One public-state controller per seat. No access to other players' decisions."""

    def __init__(self, tier, config):
        if tier not in ("basic", "greedy", "space", "search", "pressure", "probe"):
            raise ValueError("Unknown opponent")
        self.tier = tier
        self.last = None
        self.previous = {}

    def __call__(self, obs, seat):
        bodies = obs["geese"]
        us = bodies[seat]
        food = set(obs["food"])
        rivals = [(i, body) for i, body in enumerate(bodies) if i != seat and body]
        # Distinct preferred headings break ties without consuming engine randomness.
        options = [((seat + k) % 4, ADJ[us[0]][(seat + k) % 4]) for k in range(4)]
        options = [(i, p) for i, p in options if DIRECTIONS[(i + 2) % 4] != self.last]
        if self.tier in ("pressure", "probe"):
            self.last = advanced(obs, seat, self.previous, options, self.tier)
            self.previous = {i: body[0] for i, body in enumerate(bodies) if body}
            return self.last
        occupied = {cell for body in bodies for cell in body}
        avoid = {p for _, body in rivals for p in ADJ[body[0]]}
        hungry = (obs["step"] + 1) % 40 == 0
        if self.tier != "basic":
            # Leaving a tail square is certain unless the goose could eat.
            for i, body in enumerate(bodies):
                if body and (i == seat or hungry or not food.intersection(ADJ[body[0]])):
                    occupied.discard(body[-1])
        if self.tier in ("space", "search"):
            # A legal move cannot reverse onto the previous head.
            avoid = {p for i, body in rivals for p in ADJ[body[0]]
                     if p != self.previous.get(i) and p not in occupied}
            if self.tier == "search":
                delay = {p: j + int(bool(food.intersection(ADJ[body[0]]))) - int(hungry)
                         for body in bodies if body for j, p in enumerate(reversed(body), 1)}
                pressure = timed_paths(avoid, delay)
            else:
                pressure = flood(avoid, occupied)
        self.previous = {i: body[0] for i, body in enumerate(bodies) if body}

        def evaluate(move):
            _, dest = move
            near = min((DIST[dest][p] for p in food), default=77)
            if self.tier == "basic":
                return (dest in occupied, dest in avoid, near)
            free = set(ADJ[dest]) - occupied - {us[0]}
            safe = free - avoid
            eat = dest in food
            reach = flood([dest], occupied)
            route = min((reach[p] for p in food if p in reach), default=near + 5)
            if self.tier == "greedy":
                return (dest in occupied, dest in avoid, not free, len(reach) <= len(us),
                        not eat, route, -len(safe))
            if self.tier == "space":
                owned = sum(d < pressure.get(q, 80) for q, d in reach.items())
                exits = sum(pressure.get(q, 80) > 1 for q in free)
                fast = [d for q, d in reach.items() if q in food and d < pressure.get(q, 80)]
                priority = min(fast, default=route + 4)
                space = owned + 3 * exits + len(safe)
                return (dest in occupied, dest in avoid, not free, len(reach) <= len(us),
                        not eat, priority - space * 0.085, -len(reach))

            # Account for growing this turn when predicting release times.
            own_delay = dict(delay)
            for i, p in enumerate(reversed(us), 1):
                own_delay[p] = i + int(eat) - int(hungry)
            future = timed_paths([dest], own_delay)
            territory = sum(d < pressure.get(p, 80) for p, d in future.items())
            routes = [d for p, d in future.items() if p in food and d < pressure.get(p, 80)]
            goal = min(routes, default=route + 4)
            # A second move must be possible even if an opponent closes an exit.
            next_moves = [q for q in ADJ[dest] if q != us[0] and own_delay.get(q, 0) <= 2]
            clear = [q for q in next_moves if pressure.get(q, 80) > 2]
            space = territory + len(clear) * 3 + len(safe)
            trapped = len(future) <= len(us) or not next_moves
            return (dest in occupied, dest in avoid, trapped, not eat,
                    goal - space * 0.11, -len(future), -space)

        self.last = DIRECTIONS[min(options, key=evaluate)[0]]
        return self.last


def race(starts, release):
    """Predict earliest cell arrival with moving obstacles and a trailing body."""
    queue = []
    cost = [90] * 77
    for p in starts:
        if release[p] <= 1:
            cost[p] = 1
            queue.append(p)
    for p in queue:
        turn = cost[p] + 1
        for q in ADJ[p]:
            if release[q] <= turn < cost[q]:
                queue.append(q)
                cost[q] = turn
    return cost


def _route_value(cell, parent, body, remaining, turn, *, delay, rival, hunger, depth):
    """Score the best escape route after moving tails, eating food and applying hunger."""
    best = -80
    exits = 0
    for q in ADJ[cell]:
        if q == parent or delay[q] > turn:
            continue
        grow = q in remaining
        next_body = body if grow else body[:-1]
        if q in next_body:
            continue
        next_body = (q,) + next_body
        if hunger == turn:
            next_body = next_body[:-1]
        if not next_body:
            continue
        exits += 1
        lead = rival[q] - turn
        benefit = 3.5 * (lead > 0) - 5.0 * (lead == 0) + grow * (7 if lead > 0 else 2)
        if turn < depth:
            then = _route_value(
                q,
                cell,
                next_body,
                remaining - {q} if grow else remaining,
                turn + 1,
                delay=delay,
                rival=rival,
                hunger=hunger,
                depth=depth,
            )
            benefit += then * 0.60
        if benefit > best:
            best = benefit
    return best + exits * 0.7


def advanced(obs, seat, previous, options, tier):
    """Compare food races and territory with three- or four-turn survival routes."""
    bodies = obs["geese"]
    head, *rest = bodies[seat]
    length = len(rest) + 1
    food = set(obs["food"])
    step = obs["step"]
    hunger = 40 - step % 40
    # A rival that can eat may keep its tail for an extra turn. The nearest
    # known hunger event can shorten this occupancy forecast.
    delay = [0] * 77
    opponents = []
    maximum = 0
    for i, body in enumerate(bodies):
        if not body:
            continue
        choices = [q for q in ADJ[body[0]] if q != previous.get(i)]
        if i != seat:
            maximum = max(maximum, len(body))
            opponents.append(choices)
        can_grow = i != seat and any(q in food for q in choices)
        for t, cell in enumerate(reversed(body), 1):
            delay[cell] = max(1, t + can_grow - int(t + can_grow > hunger))
    rival = race([p for choices in opponents for p in choices], delay)
    # When the last two geese die together, the previous turn's longer
    # surviving body outranks the other one under the native scoring rule.
    duel_ahead = len(opponents) == 1 and length > maximum
    depth = min(199 - step, 4 if tier == "probe" else 3)
    urgent = length <= 2 or length + 2 < maximum

    def choose(option):
        _, dest = option
        if delay[dest] > 1:
            return -5000 - delay[dest]
        eat = dest in food
        release = delay.copy()
        for t, cell in enumerate(reversed(bodies[seat]), 1):
            release[cell] = max(1, t + eat - int(t + eat > hunger))
        distance = race([dest], release)
        own = sum(u < v for u, v in zip(distance, rival))
        space = sum(d < 90 for d in distance)
        access = sum(u == v and u < 90 for u, v in zip(distance, rival))
        goal = min((distance[p] + 3 * (distance[p] >= rival[p]) for p in food), default=12)
        value = own + 0.35 * access + min(0, space - length) * 1.5
        collision = rival[dest] == 1

        body = tuple(bodies[seat])
        tail = body if eat else body[:-1]
        projected = (dest,) + tail
        if hunger == 1:
            projected = projected[:-1]
        if not projected:
            return -4000
        future = (
            _route_value(dest, head, projected, food - {dest}, 2,
                         delay=delay, rival=rival, hunger=hunger, depth=depth)
            if depth >= 2 else 0
        )
        if collision and not duel_ahead:
            value -= 180
        if urgent:
            value -= 5 * min(goal, 12)
        else:
            value -= 2.4 * min(goal, 12)
        value += eat * (24 if urgent else 15)
        value += future * (2 if tier == "probe" else 1)
        if duel_ahead:
            value += collision * 5
        return value

    return DIRECTIONS[max(options, key=choose)[0]]
