from random import Random

MOVES = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]

class Policy:
    def __init__(self):
        self.rng = Random(1234)

    def act(self, obs):
        walls, agents, target = obs
        goal = [(r, c) for r in range(11) for c in range(11) if target[r][c]][0]
        seen = {(5, 5)}
        queue = [(5, 5, 0)]
        head = 0
        best = abs(5 - goal[0]) + abs(5 - goal[1])
        action = 0
        legal = [0]
        while head < len(queue):
            r, c, first = queue[head]
            head += 1
            for a in range(1, 5):
                dr, dc = MOVES[a]
                nr, nc = r + dr, c + dc
                if not (0 <= nr < 11 and 0 <= nc < 11) or (nr, nc) in seen:
                    continue
                if walls[nr][nc] or agents[nr][nc]:
                    continue
                if (r, c) == (5, 5):
                    legal.append(a)
                seen.add((nr, nc))
                queue.append((nr, nc, first or a))
                cost = abs(nr - goal[0]) + abs(nc - goal[1])
                if cost < best:
                    best, action = cost, first or a
        return self.rng.choice(legal) if action == 0 or self.rng.random() < 0.05 else action
