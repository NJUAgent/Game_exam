"""Deterministic Ants reference policy using seat-local observations."""
from collections import deque
import sys


def paths_from(graph, start):
    paths = {start: (start,)}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for neighbor in graph[node]:
            if neighbor not in paths:
                paths[neighbor] = (*paths[node], neighbor)
                queue.append(neighbor)
    return paths


def run(profile):
    count = int(input())
    cells = [list(map(int, input().split())) for _ in range(count)]
    input()
    ours = list(map(int, input().split()))
    theirs = list(map(int, input().split()))
    graph = [tuple(x for x in cell[2:] if x >= 0) for cell in cells]
    paths = [paths_from(graph, i) for i in range(count)]
    opponent_distance = [min(len(paths[b].get(i, ())) or count for b in theirs)
                         for i in range(count)]
    base_paths = {i: min((paths[b][i] for b in ours if i in paths[b]),
                        key=len, default=()) for i in range(count)}
    turn = 0
    while True:
        state = [list(map(int, input().split())) for _ in range(count)]
        ants = sum(row[1] for row in state)
        enemy = sum(row[2] for row in state)
        network = set(ours)
        targets = {i for i, (amount, _, _) in enumerate(state) if amount and base_paths[i]}
        strengths = dict.fromkeys(ours, 1)
        max_targets, growth, contest = profile
        for step in range(max_targets):
            best = None
            for i in sorted(targets):
                amount, friendly, hostile = state[i]
                route = min((paths[v][i] for v in network if i in paths[v]),
                            key=lambda p: (len(p), -state[p[0]][1], p))
                extra = len(set(route) - network)
                area = len(network) + extra
                per_cell = ants / max(1, area)
                if step and per_cell < 1.7:
                    continue
                distance = len(base_paths[i])
                is_egg = cells[i][0] == 1
                if is_egg:
                    weight = growth * max(0.12, 1 - turn / 42)
                    weight *= min(1.3, max(0.35, (enemy + 12) / (ants + 12)))
                else:
                    weight = 1.0
                if hostile > max(friendly, per_cell * 0.85):
                    weight *= contest
                elif not is_egg and opponent_distance[i] >= distance:
                    weight *= 1.2
                harvest = min(amount, max(1, per_cell) * 3)
                cost = 1 + extra + 0.22 * distance
                score = weight * harvest / cost + 0.12 * min(friendly, 5)
                if best is None or score > best[0]:
                    best = (score, i, route)
            if best is None or best[0] <= 0:
                break
            _, i, route = best
            targets.remove(i)
            network.update(route)
            for cell in route:
                strengths[cell] = max(strengths.get(cell, 0), 3 if step == 0 else 2)
        print(";".join(f"BEACON {cell} {value}" for cell, value in sorted(strengths.items()))
              if len(network) > len(ours) else "WAIT", flush=True)
        turn += 1


if __name__ == "__main__":
    try:
        run(PROFILE)
    except EOFError:
        sys.exit(0)
