"""Small rule-based opponents and smoke-test submissions for the exams."""
import collections
import sys


def values():
    return list(map(int, input().split()))


def rows():
    return [values() for _ in range(int(input()))]


def ants(style):
    cells = rows()
    input()
    bases = values()
    input()
    distance = {}
    queue = collections.deque((base, base, 0) for base in bases)
    while queue:
        cell, base, cost = queue.popleft()
        if cell not in distance:
            distance[cell] = (cost, base)
            queue.extend((adjacent, base, cost + 1) for adjacent in cells[cell][2:] if adjacent >= 0)
    turn = 0
    while True:
        state = [values() for _ in cells]
        targets = [index for index in distance if state[index][0] > 0]
        if not targets:
            print("WAIT")
            continue
        prefer_eggs = style == "growth" and turn < 7
        targets.sort(key=lambda i: (cells[i][0] != (1 if prefer_eggs else 2), distance[i][0], -state[i][0]))
        destination = targets[0]
        print(f"LINE {distance[destination][1]} {destination} 1")
        turn += 1


def seabed(style):
    rows()
    while True:
        input()
        input()
        rows()
        rows()
        drones = rows()
        rows()
        scans = collections.Counter(drone for drone, fish in rows())
        rows()
        for _ in range(int(input())):
            input()
        for index, (drone, x, y, emergency, battery) in enumerate(drones):
            target = (2300, 7700)[index]
            if style == "wide":
                target = (900, 9100)[index]
            if emergency or scans[drone] >= 3:
                print(f"MOVE {x} 350 0")
            elif y >= 7500:
                print(f"MOVE {target} 350 0")
            else:
                print(f"MOVE {target} 7600 {int(battery >= 10 and y >= 2400)}")


def olymbits(style):
    player = int(input())
    sports = int(input())
    direction = style.upper()
    while True:
        for _ in range(3):
            input()
        game = [input().split() for _ in range(sports)]
        if style == "hurdles":
            track, *regs = game[0]
            if track != "GAME_OVER" and int(regs[3 + player]) == 0:
                position = int(regs[player])
                direction = "UP" if "#" in track[position + 1:position + 4] else "RIGHT"
            else:
                direction = "RIGHT"
        print(direction)


def selenia(_style):
    buildings = {}
    routes_created = set()
    while True:
        budget = int(input())
        rows()
        rows()
        for building_type, building, x, y, *types in rows():
            buildings[building] = (building_type, x, y, types[1:])
        actions = []
        for pad, (kind, px, py, passengers) in buildings.items():
            if kind or pad in routes_created or pad > 495:
                continue
            candidates = [
                ((px-x)**2 + (py-y)**2, target)
                for target, (kind, x, y, _) in buildings.items() if kind in passengers
            ]
            if not candidates:
                continue
            length, destination = min(candidates)
            cost = int(length ** .5 * 10) + 1000
            if cost <= budget:
                actions.extend([f"TUBE {pad} {destination}", f"POD {pad} {pad} {destination} {pad}"])
                routes_created.add(pad)
                budget -= cost
        print(";".join(actions) or "WAIT")


def snakebyte(style):
    input()
    width, height = int(input()), int(input())
    walls = {(x, y) for y in range(height) for x, tile in enumerate(input()) if tile == "#"}
    count = int(input())
    mine = [int(input()) for _ in range(count)]
    for _ in range(count):
        input()
    while True:
        food = [tuple(values()) for _ in range(int(input()))]
        snakes = {}
        for _ in range(int(input())):
            bird, body = input().split()
            snakes[int(bird)] = [tuple(map(int, p.split(","))) for p in body.split(":")]
        blocked = walls | {p for body in snakes.values() for p in body[:-1]}
        commands = []
        for bird in mine:
            if bird not in snakes:
                continue
            x, y = snakes[bird][0]
            choices = []
            for dx, dy, name in ((0,-1,"UP"),(-1,0,"LEFT"),(1,0,"RIGHT"),(0,1,"DOWN")):
                pos = x+dx, y+dy
                if pos in blocked or pos in snakes[bird][1:2] or not (0 <= pos[0] < width and 0 <= pos[1] < height):
                    continue
                dist = min((abs(a-pos[0])+abs(b-pos[1]) for a,b in food),default=0)
                choices.append((dist,name,pos))
            if choices:
                _,name,pos = min(choices)
                blocked.add(pos)
                commands.append(f"{bird} {name}")
        print(";".join(commands) or "WAIT", flush=True)


def locm(style):
    for turn in range(1000):
        mana = values()[1]
        input()
        for _ in range(values()[1]):
            input()
        cards = [input().split() for _ in range(int(input()))]
        if turn < 30:
            best = max(range(len(cards)), key=lambda i: (int(cards[i][3]) == 0, int(cards[i][5])+int(cards[i][6])-int(cards[i][4])))
            print("PICK", best, flush=True)
            continue
        actions = []
        own = [c for c in cards if c[2] == "1"]
        guards = [c for c in cards if c[2] == "-1" and "G" in c[7]]
        for c in cards:
            if c[2:4] == ["0","0"] and int(c[4]) <= mana and len(own) < 6:
                actions.append("SUMMON "+c[1])
                mana -= int(c[4])
                own.append(c)
        for c in own:
            if c[2] == "1" or "C" in c[7]:
                target = guards[0][1] if guards else "-1"
                actions.append(f"ATTACK {c[1]} {target}")
        print(";".join(actions) or "PASS", flush=True)


def bender(style):
    width,height = values()
    grid = [input() for _ in range(height)]
    start, goal = tuple(values()),tuple(values())
    switches, gates, mask = {}, {}, 0
    for i in range(int(input())):
        x,y,a,b,on = values()
        switches[x,y] = 1 << i
        gates[a,b] = 1 << i
        mask |= on << i
    queue = collections.deque([(start,mask,"")])
    seen = {(start,mask)}
    while queue:
        (x,y),mask,path = queue.popleft()
        if (x,y) == goal:
            print(path,flush=True)
            return
        for dx,dy,ch in ((0,-1,"U"),(0,1,"D"),(-1,0,"L"),(1,0,"R")):
            a,b = pos = x+dx,y+dy
            if not (0 <= a < width and 0 <= b < height) or grid[b][a] != "." or (gates.get(pos,0) & mask):
                continue
            state = pos, mask ^ switches.get(pos,0)
            if state not in seen:
                seen.add(state)
                queue.append((*state,path+ch))
    print("U",flush=True)


def knights(style):
    input()
    while True:
        for _ in range(11):
            input()
        moves=[input() for _ in range(int(input()))]
        print(moves[-1] if style=="last" else moves[0], flush=True)


def poker(style):
    header=[int(input()) for _ in range(8)]
    while True:
        input()
        input()
        for _ in range(header[6]):
            input()
        input()
        input()
        for _ in range(int(input())): input()
        for _ in range(int(input())): input()
        legal=[input() for _ in range(int(input()))]
        priority=("CHECK","CALL","FOLD") if style=="call" else ("CHECK","FOLD","CALL")
        print(next((a for a in priority if a in legal),legal[0]),flush=True)


def blockout(_style):
    while True:
        width, height, depth, cells = input().split()
        w, h, d = map(int, (width, height, depth))
        rotations = [input().split() for _ in range(int(input()))]
        tops = [[max((y + 1 for y in range(h) if cells[x + w * (y + h * z)] == "#"), default=0)
                 for z in range(d)] for x in range(w)]
        options = []
        for ident, bw, bh, bd, voxels in rotations:
            bw, bh, bd = map(int, (bw, bh, bd))
            bottom = [(x, z, min(y for y in range(bh) if voxels[x + bw * (y + bh * z)] == "#"))
                      for x in range(bw) for z in range(bd)
                      if any(voxels[x + bw * (y + bh * z)] == "#" for y in range(bh))]
            for x in range(w - bw + 1):
                for z in range(d - bd + 1):
                    supports = [tops[x + dx][z + dz] - y for dx, dz, y in bottom]
                    floor = max(0, *supports)
                    options.append(((floor + bh, sum(floor - y for y in supports)), ident, x, z))
        _, ident, x, z = min(options)
        print(ident, x, z, flush=True)


def minesweeper(_style):
    while True:
        board = [input().split() for _ in range(16)]
        hidden = {(x, y) for y, row in enumerate(board) for x, cell in enumerate(row) if cell == "?"}
        clues = []
        for y, row in enumerate(board):
            for x, cell in enumerate(row):
                if cell.isdigit():
                    neighbors = {(nx, ny) for nx in range(x - 1, x + 2) for ny in range(y - 1, y + 2)}
                    clues.append((int(cell), hidden & neighbors))
        mines = set()
        for _ in range(2):
            for count, cells in clues:
                if len(cells) == count:
                    mines.update(cells)
        risk = {cell: (99 - len(mines)) / max(1, len(hidden - mines)) for cell in hidden - mines}
        for count, cells in clues:
            unknown = cells - mines
            if not unknown:
                continue
            remaining = count - len(cells & mines)
            for cell in unknown:
                if remaining == 0:
                    risk[cell] = 0
                elif risk[cell] > 0:
                    risk[cell] = max(risk[cell], remaining / len(unknown))
        x, y = min(risk, key=lambda c: (risk[c], abs(c[0] - 14) + abs(c[1] - 7), c))
        print(x, y, flush=True)


def kitchen(style):
    for _ in range(int(input())):
        input()
    grid = [input() for _ in range(7)]
    stations = {kind: (x, y) for y, row in enumerate(grid) for x, kind in enumerate(row)
                if kind in "DBIW"}
    while True:
        input()
        _, _, item = input().split()
        input()
        for _ in range(int(input())):
            input()
        input()
        orders = [input().split()[0] for _ in range(int(input()))]
        if style == "wait":
            print("WAIT", flush=True)
            continue
        basic = [order for order in orders if set(order.split("-")) <= {"DISH", "BLUEBERRIES", "ICE_CREAM"}]
        dish = set(item.split("-"))
        target = next((order for order in basic if dish <= set(order.split("-"))), None)
        if item == "NONE":
            station = "D"
        elif target is None:
            print("WAIT", flush=True)
            continue
        else:
            missing = set(target.split("-")) - dish
            station = "B" if "BLUEBERRIES" in missing else ("I" if "ICE_CREAM" in missing else "W")
        print("USE", *stations[station], flush=True)


def potions(style):
    while True:
        actions = [input().split() for _ in range(int(input()))]
        inventory = values()[:4]
        input()
        def allowed(action):
            new = [v + int(d) for v, d in zip(inventory, action[2:6])]
            return min(new) >= 0 and sum(new) <= 10
        brew = [a for a in actions if a[1] == "BREW" and allowed(a)]
        cast = [a for a in actions if a[1] == "CAST" and int(a[9]) and allowed(a)]
        if brew:
            print("BREW", max(brew, key=lambda a: int(a[6]))[0], flush=True)
        elif style != "wait" and cast:
            print("CAST", max(cast, key=lambda a: sum((i + 1) * int(d) for i, d in enumerate(a[2:6])))[0], flush=True)
        elif any(a[1] == "CAST" and not int(a[9]) for a in actions):
            print("REST", flush=True)
        else:
            print("WAIT", flush=True)


def ocean(style):
    w, h, seat = values()
    grid = [input() for _ in range(h)]
    water = {(x, y) for y, row in enumerate(grid) for x, char in enumerate(row) if char == "."}
    x, y = min(water, key=lambda p: (abs(p[0] - (2 if seat == 0 else w - 3)) + abs(p[1] - h // 2), p))
    print(x, y, flush=True)
    visited = set()
    while True:
        x, y, *_ = values()
        input()
        input()
        visited.add((x, y))
        directions = (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))
        if style == "reverse":
            directions = tuple(reversed(directions))
        move = next((d for d, dx, dy in directions if (x + dx, y + dy) in water - visited), None)
        if move:
            print("MOVE", move, "TORPEDO", flush=True)
        else:
            print("SURFACE", flush=True)
            visited.clear()


def meanmax(style):
    while True:
        for _ in range(6):
            input()
        units = [input().split() for _ in range(int(input()))]
        for role in range(3):
            own = next((u for u in units if u[1:3] == [str(role), "0"]), None)
            target_type = "4" if role == 0 else ("3" if role == 1 else "0")
            targets = [u for u in units if u[1] == target_type and u[2] != "0"]
            if style == "ram" and role == 0 and not targets:
                targets = [u for u in units if u[1] == "3"]
            if own and targets:
                target = min(targets, key=lambda u: (int(u[5])-int(own[5]))**2 + (int(u[6])-int(own[6]))**2)
                print(target[5], target[6], 300)
            else:
                print("WAIT")
        sys.stdout.flush()


if __name__ == "__main__":
    try:
        globals()[sys.argv[1]](sys.argv[2])
    except EOFError:
        pass
