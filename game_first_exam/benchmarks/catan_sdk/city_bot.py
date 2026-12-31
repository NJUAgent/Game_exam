"""CityBot 1.0.0. Uses the SDK player view, its own hand and public board information."""

from collections import Counter
from submissions.dev_card_bot import DevCardBot
from catan.engine.validator import (
    CITY_COST,
    ROAD_COST,
    SETTLEMENT_COST,
    DEV_CARD_COST,
    _distance_rule_ok,
    get_port_ratio,
    validate_post_roll,
)
from catan.engine.longest_road import compute_longest_road
from catan.models.enums import ResourceType as R, DevCardType as DC, BuildingType as T
from catan.models.actions import (
    BankTrade,
    Build,
    City,
    DevCard,
    Pass,
    PlaceRoad,
    PlayDevCard,
    PlayKnight,
    RespondToTrade,
    Road,
    RollDice,
    Settlement,
)
from catan.players.helpers import PIPS, valid_settlement_spots, valid_road_edges

WEIGHT = {R.ORE: 1.5, R.WHEAT: 1.48, R.SHEEP: 0.95, R.WOOD: 0.8, R.BRICK: 0.8}
RES = tuple(WEIGHT)
COST = {"city": CITY_COST, "road": ROAD_COST, "settlement": SETTLEMENT_COST, "dev_card": DEV_CARD_COST}


def yield_at(b, v):
    c = Counter()
    for hid in b.vertices[v].adjacent_hex_ids:
        h = b.hexes[hid]
        if h.resource in WEIGHT:
            c[h.resource] += PIPS.get(h.number, 0)
    return c


def value(c):
    return sum(n * WEIGHT[r] for r, n in c.items())


def desirability(c):
    return (
        value(c)
        + sum(min(c[r], 3) * w for r, w in zip(RES, (0.98, 1.02, 0.55, 0.30, 0.30)))
        + 1.3 * min(c[R.WHEAT], c[R.ORE], 5)
        + 0.8 * min(c[R.BRICK], c[R.WOOD], 4)
    )


def production(b, pid):
    out = Counter()
    for v, x in b.vertices.items():
        if x.building and x.building.player_id == pid:
            c = yield_at(b, v)
            out.update(c)
            if x.building.building_type == T.CITY:
                out.update(c)
    return out


def port(b, v, c):
    p = b.vertices[v].port
    if not p:
        return 0
    if p.value.startswith("GENERIC"):
        return 2.5
    return min(6, max(0, c[R(p.value.split("_")[0])] - 2) * 0.82)


class CityBot(DevCardBot):
    def _setup_score(self, b, v, owned):
        p = production(b, self.player_id)
        y = yield_at(b, v)
        return desirability(p + y) + port(b, v, p + y) + 0.15 * value(y)

    def setup_place_road(self, state, settlement_vertex_id):
        b = state.board
        vid = settlement_vertex_id

        def step(e):
            other = next(v for v in b.edges[e].vertex_ids if v != vid)
            options = [x for x in b.vertices[other].adjacent_vertex_ids if x != vid and self._free(b, x)]
            return max(
                (value(yield_at(b, x)) + (2 if b.vertices[x].port else 0) for x in options), default=0
            )

        return PlaceRoad(
            edge_id=max(
                (e for e in b.vertices[vid].adjacent_edge_ids if b.edges[e].road_owner is None), key=step
            )
        )

    def _free(self, b, v):
        return b.vertices[v].building is None and _distance_rule_ok(b, v)

    def _best_robber_target(self, state):
        b = state.board
        pid = self.player_id
        best = (-1e9, None, None)
        for hid, h in b.hexes.items():
            if hid == b.robber_hex_id:
                continue
            pressure = 0
            victims = {}
            for v in h.vertex_ids:
                obj = b.vertices[v].building
                if not obj:
                    continue
                p = state.players[obj.player_id]
                strength = 1 + 0.25 * p.public_vp + 0.10 * p.dev_cards_count + 0.13 * p.knights_played
                if p.player_id != pid and p.resource_count:
                    victims[p.player_id] = strength + 0.04 * p.resource_count
                pressure += (2 if obj.building_type == T.CITY else 1) * (
                    -7 if p.player_id == pid else strength
                )
            target = max(victims, key=victims.get, default=None)
            val = pressure * WEIGHT.get(h.resource, 0) * PIPS.get(h.number, 0)
            if target is not None:
                val += 20 + 7 * victims[target]
            if val > best[0]:
                best = (val, hid, target)
        return best[1:]

    def pre_roll_action(self, state):
        p = state.players[self.player_id]
        if getattr(self, "_turn", None) != state.turn_number:
            self._turn = state.turn_number
            self._played_dev_card = False
            if DC.KNIGHT in p.dev_cards:
                h, t = self._best_robber_target(state)
                self._played_dev_card = True
                return PlayKnight(target_hex_id=h, steal_from_player_id=t)
        return RollDice()

    def respond_to_trade(self, state, proposal):
        p = state.players[self.player_id]
        receive = sum(WEIGHT[r] * n for r, n in proposal.offering.items())
        give = sum(WEIGHT[r] * n for r, n in proposal.requesting.items())
        ok = receive > 1.25 * give and all(
            p.resources.get(r, 0) >= n + 1 for r, n in proposal.requesting.items()
        )
        return RespondToTrade(proposal_id=proposal.proposal_id, accept=ok)

    def _road(self, b, pid, spots, state):
        existing = set(spots)
        prior = compute_longest_road(b, pid)
        lead = state.longest_road_player
        target = max(5, 1 + compute_longest_road(b, lead)) if lead is not None else 5
        best = (-1, None, 0, False)
        for e in valid_road_edges(b, pid):
            edge = b.edges[e]
            spot = max(
                (
                    value(yield_at(b, v)) + (3 if b.vertices[v].port else 0)
                    for v in edge.vertex_ids
                    if v not in existing and self._free(b, v)
                ),
                default=0,
            )
            edge.road_owner = pid
            try:
                after = compute_longest_road(b, pid)
            finally:
                edge.road_owner = None
            trophy = lead != pid and after >= target
            val = spot + 4 * (after - prior) + 50 * trophy
            if val > best[0]:
                best = (val, e, spot, trophy)
        return best

    def take_turn(self, state):
        pid = self.player_id
        b = state.board
        p = state.players[pid]
        vp = self._effective_vp(state)
        cards = Counter(p.resources)
        own = [v for v, x in b.vertices.items() if x.building and x.building.player_id == pid]
        cities = (
            [v for v in own if b.vertices[v].building.building_type == T.SETTLEMENT]
            if p.cities_remaining
            else []
        )
        spots = valid_settlement_spots(b, pid) if p.settlements_remaining else []
        prod = production(b, pid)
        ratio = {r: get_port_ratio(b, pid, r) for r in RES}

        def plan(cost):
            missing = [r for r, n in cost.items() for _ in range(max(0, n - cards[r]))]
            missing.sort(key=lambda r: prod[r] / WEIGHT[r])
            spare = [r for r in RES for _ in range(max(0, cards[r] - cost.get(r, 0)) // ratio[r])]
            spare.sort(key=lambda r: ratio[r] * WEIGHT[r] / (prod[r] + 5))
            return missing, spare

        options = []

        def offer(goal, priority, action):
            missing, spare = plan(COST[goal])
            remaining = max(0, len(missing) - len(spare))
            options.append(
                (priority - remaining * 4 - 0.85 * len(missing), goal, action, missing, spare, remaining)
            )

        if cities:
            vid = max(cities, key=lambda v: value(yield_at(b, v)))
            offer("city", 13.2 if vp < 8 else 15, Build(target=City(vertex_id=vid)))
        if spots:
            vid = max(spots, key=lambda v: desirability(prod + yield_at(b, v)) + port(b, v, prod))
            offer(
                "settlement",
                12.5 + min(2, value(yield_at(b, vid)) * 0.15) + (3 if vp >= 9 else 0),
                Build(target=Settlement(vertex_id=vid)),
            )
        if state.dev_cards_remaining:
            offer("dev_card", 8.4 + (1.2 if vp >= 7 else 0), Build(target=DevCard()))
        if p.roads_remaining and (
            cards[R.WOOD] and cards[R.BRICK] or DC.ROAD_BUILDING in p.dev_cards or vp >= 7 or not options
        ):
            _, e, spot, trophy = self._road(b, pid, spots, state)
            if e is not None:
                roadvalue = (
                    25
                    if trophy
                    else (
                        9.1
                        if not spots and spot >= 5 and p.settlements_remaining
                        else 5
                        if vp >= 6
                        else 1
                    )
                )
                offer("road", roadvalue, Build(target=Road(edge_id=e)))
        if not options:
            return Pass()
        options.sort(key=lambda x: x[0], reverse=True)
        top = options[0]
        ready = [o for o in options if o[-1] == 0]
        if not self._played_dev_card:

            def allowed(card):
                return p.dev_cards.count(card) > state.dev_cards_bought_this_turn.count(card)

            act = None
            goal = top[1]
            if allowed(DC.ROAD_BUILDING) and p.roads_remaining >= 2:
                act = self._try_road_building(state)
            if act is None and allowed(DC.YEAR_OF_PLENTY):
                cost = COST[goal]
                if top[3]:
                    desired = top[3][:2]
                    if len(desired) < 2:
                        desired.append(R.WHEAT if desired[0] == R.ORE else R.ORE)
                    act = PlayDevCard(card=DC.YEAR_OF_PLENTY, params={"resources": desired})
            if act is None and allowed(DC.MONOPOLY):
                act = self._try_monopoly(state, p, COST[goal])
            if act is not None and validate_post_roll(state, pid, act, False)[0]:
                self._played_dev_card = True
                return act
        if not ready:
            return Pass()
        val, goal, act, missing, spare, _ = ready[0]
        if goal == "road" and val < 3 and sum(cards.values()) <= 6:
            return Pass()
        if (
            goal == "dev_card"
            and top[1] == "city"
            and top[-1] <= 1
            and len(own) < 3
            and vp < 6
            and sum(cards.values()) <= 6
        ):
            return Pass()
        if missing:
            act = BankTrade(offering={spare[0]: ratio[spare[0]]}, requesting={missing[0]: 1})
        return act if validate_post_roll(state, pid, act, self._played_dev_card)[0] else Pass()
