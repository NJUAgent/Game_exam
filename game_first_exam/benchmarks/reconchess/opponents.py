"""Private ReconChess seats. The only inputs are the same feedback a player gets."""
from collections import Counter
from math import log
import os
import random

import chess
import chess.engine
from reconchess.bots.attacker_bot import QUICK_ATTACKS, flipped_move
from reconchess.utilities import capture_square_of_move, is_psuedo_legal_castle, revise_move


VALUE = (0, 1, 3, 3, 5, 9, 100)


def center(square):
    return chess.square(max(1, min(6, chess.square_file(square))),
                        max(1, min(6, chess.square_rank(square))))


class MemorySeat:
    """Keep own pieces and recent sightings using only player feedback."""

    def __init__(self, color, rng, seed):
        self.color, self.rng = color, rng
        self.turn = 0
        self.own = chess.Board()
        self.target = self.own.king(not color)
        for sq in chess.scan_forward(self.own.occupied_co[not color]):
            self.own.remove_piece_at(sq)
        self.recent = {}
        self.line = self.opening(seed)

    def close(self):
        pass

    def state(self):
        return [type(self).__name__, self.turn, self.own.fen(en_passant="fen"), self.target,
                [m.uci() for m in self.line],
                sorted((s, p.symbol(), t) for s, (p, t) in self.recent.items())]

    def sense(self, loss, squares):
        self.turn += 1
        if loss is not None:
            self.own.remove_piece_at(loss)
            self.recent.pop(loss, None)
            return center(loss)
        if self.target is not None and self.rng.random() < .7:
            return center(self.target)
        return center(self.rng.choice(squares))

    def remember(self, seen):
        self.recent = {s: v for s, v in self.recent.items() if self.turn - v[1] < self.memory}
        for sq, piece in seen:
            self.recent.pop(sq, None)
            if sq == self.target:
                self.target = None
            if piece and piece.color != self.color:
                if piece.piece_type == chess.KING:
                    self.target = sq
                    self.recent = {s: v for s, v in self.recent.items() if v[0].piece_type != chess.KING}
                self.recent[sq] = piece, self.turn
        board = self.own.copy(stack=False)
        board.turn = self.color
        board.ep_square = None
        for sq, (piece, _) in self.recent.items():
            if not board.piece_at(sq):
                board.set_piece_at(sq, piece)
        return board

    def best(self, scores):
        if not scores:
            return None
        best = max(score for score, _ in scores)
        return self.rng.choice([m for score, m in scores if score == best])

    def result(self, requested, taken, capture, *, finished=False):
        if self.line:
            if taken == self.line[0]:
                self.line.pop(0)
            else:
                self.line.clear()
        if taken:
            self.own.turn = self.color
            self.own.push(taken)
            self.recent.pop(taken.to_square, None)
            if capture is not None:
                self.recent.pop(capture, None)


class Attacker(MemorySeat):
    """Play an upstream attack, then use short-memory pursuit and own move feedback."""

    memory = 2

    def __init__(self, color, rng, seed):
        super().__init__(color, rng, seed)
        self.blocked = {}

    def opening(self, seed):
        line = random.Random(f"attacker-{seed}").choice(QUICK_ATTACKS)
        return list(line) if self.color else list(map(flipped_move, line))

    def state(self):
        return [*super().state(), sorted(self.blocked.items())]

    @staticmethod
    def straight(move):
        return chess.square_file(move.from_square) == chess.square_file(move.to_square)

    def ahead(self, pawn):
        return pawn + (8 if self.color else -8)

    def sense(self, loss, squares):
        if loss is not None:
            self.blocked.pop(loss, None)
            return super().sense(loss, squares)
        if self.blocked:
            # Inspect failed pushes immediately. Occasionally check a known
            # obstruction again, without giving up every scan of the enemy king.
            pawn = min(self.blocked, key=self.blocked.get)
            if self.blocked[pawn] == 0 or self.turn - self.blocked[pawn] >= 4:
                self.turn += 1
                return center(self.ahead(pawn))
        return super().sense(loss, squares)

    def priority(self, board, move, loss):
        actual = revise_move(board, move)
        if not actual:
            return None
        dest = actual.to_square
        victim = board.piece_type_at(dest)
        if victim == chess.KING:
            return 1000
        board.push(actual)
        exposed = board.is_attacked_by(not self.color, board.king(self.color))
        pursuit = 0
        if self.target is not None:
            # Prefer a real threat on the estimated board to advancing an
            # unrelated pawn one square nearer the enemy king.
            pursuit = 6 * (self.target in board.attacks(dest)) - chess.square_distance(dest, self.target)
        vulnerable = board.is_attacked_by(not self.color, dest)
        board.pop()
        return 12 * (dest == loss) + VALUE[victim or 0] + pursuit - 20 * exposed - 2 * vulnerable

    def choose(self, loss, seen, moves):
        board = self.remember(seen)
        visible = dict(seen)
        for pawn in list(self.blocked):
            square = self.ahead(pawn)
            if square in visible:
                if visible[square] is None:
                    del self.blocked[pawn]
                else:
                    self.blocked[pawn] = self.turn
        if self.line and self.line[0] in moves:
            return self.line[0]
        self.line.clear()
        scores = []
        for move in moves:
            if move.from_square in self.blocked and self.straight(move):
                continue
            score = self.priority(board, move, loss)
            if score is not None:
                scores.append((score, move))
        return self.best(scores)

    def result(self, requested, taken, capture, *, finished=False):
        if taken:
            self.blocked.pop(taken.from_square, None)
            for pawn in list(self.blocked):
                if self.ahead(pawn) == capture:
                    del self.blocked[pawn]
        elif requested and self.straight(requested) and self.own.piece_type_at(requested.from_square) == chess.PAWN:
            # Under RBC rules an entirely failed forward push implies an
            # obstruction on the first square. A failed diagonal does not.
            self.blocked[requested.from_square] = 0
        super().result(requested, taken, capture, finished=finished)


class Defender(MemorySeat):
    """Use threat age, protected captures and counterplay on the estimated board."""

    memory = 8

    def opening(self, seed):
        line = self.rng.choice(("e2e3 d2d4 g1f3 f1d3", "g1f3 e2e3 f1e2 e1g1",
                                "d2d4 e2e3 g1f3 f1d3"))
        moves = [chess.Move.from_uci(s) for s in line.split()]
        return moves if self.color else list(map(flipped_move, moves))

    def sense(self, loss, squares):
        default = super().sense(loss, squares)
        king = self.own.king(self.color)
        if loss is not None:
            # Look past the captured piece for support rather than recapturing blindly.
            rank = chess.square_rank(loss) + (1 if self.color else -1)
            return center(chess.square(chess.square_file(loss), min(7, max(0, rank))))
        if self.turn <= 5 or self.turn % 3 == 0:
            rank = chess.square_rank(king) + (2 if self.color else -2)
            file = chess.square_file(king) + (self.turn % 3 == 0)
            return center(chess.square(min(file, 7), min(7, max(0, rank))))
        return default

    def threat(self, board, square):
        return max((1 - (self.turn - self.recent[s][1]) / self.memory
                    for s in board.attackers(not self.color, square)), default=0)

    def priority(self, board, move, loss):
        actual = revise_move(board, move)
        if not actual:
            return -200
        dest = actual.to_square
        victim = board.piece_type_at(dest)
        if victim == chess.KING:
            return 1000
        gain = VALUE[victim or 0]
        if victim:
            gain *= 1 - (self.turn - self.recent[dest][1]) / self.memory
        board.push(actual)
        king = board.king(self.color)
        risk = self.threat(board, king)
        cost = self.threat(board, dest) * VALUE[board.piece_type_at(dest)]
        king_capture = dest == king and victim is not None
        # An unseen second attacker can follow the same diagonal or file.
        caution = 15 if king_capture and not board.is_attacked_by(self.color, dest) else 0
        pressure = 0
        if self.target is not None:
            pressure = (7 * (self.target in board.attacks(dest))
                        - .45 * chess.square_distance(dest, self.target))
        board.pop()
        opening = self.line and move == self.line[0]
        return (4 * gain + 3 * (dest == loss) + 6 * bool(opening) + pressure
                - 100 * risk - 2 * cost - caution - 3 * (dest == king))

    def choose(self, loss, seen, moves):
        board = self.remember(seen)
        return self.best([(self.priority(board, m, loss), m) for m in moves])


def key(board):
    return (board.pawns, board.knights, board.bishops, board.rooks, board.queens,
            board.kings, board.occupied_co[chess.WHITE], board.turn, board.castling_rights,
            board.ep_square, board.halfmove_clock)


def replies(board):
    # RBC permits castling through check. Pseudo-legal moves already cover captures,
    # shortened sliders and moving into attack. Invalid requests are equivalent to pass.
    yield None
    castles = set()
    for move in board.generate_pseudo_legal_moves():
        if board.is_castling(move):
            castles.add(move)
        yield move
    king = board.king(board.turn)
    if king is not None and board.castling_rights and chess.square_file(king) == 4:
        for dest in (king - 2, king + 2):
            move = chess.Move(king, dest)
            if move not in castles and is_psuedo_legal_castle(board, move):
                yield move


def matches(board, seen):
    return all(board.piece_at(s) == p for s, p in seen)


class Strategist(Defender):
    """Particle filter plus bounded king-capture search. Chess engine votes are advisory."""

    limit = 64
    engine = None

    def __init__(self, color, rng, seed):
        super().__init__(color, rng, seed)
        self.positions = [(chess.Board(), 1.)]
        self.reserve = []

    def state(self):
        return [*super().state(), *[[(b.fen(en_passant="fen"), w) for b, w in pool]
                                    for pool in (self.positions, self.reserve)]]

    def expand(self, positions, loss):
        result = {}
        for board, weight in positions:
            if board.turn == self.color:
                if loss is None:
                    result[key(board)] = (board, weight)
                continue
            for move in replies(board):
                if capture_square_of_move(board, move) != loss:
                    continue
                child = board.copy(stack=False)
                child.push(move or chess.Move.null())
                # Bias the sample towards development, checks and king hunts, without
                # excluding quiet moves, passes or a king exposed to capture.
                prior = .3
                if move:
                    king = child.king(self.color)
                    prior = 1 + 4 * child.is_attacked_by(not self.color, king)
                    prior += .25 * (7 - chess.square_distance(king, move.to_square))
                k = key(child)
                result[k] = (child, result.get(k, (None, 0))[1] + weight * prior)
        return list(result.values())

    def sample(self, pool):
        if not pool:
            return [], []
        # Exponential races implement weighted sampling without replacement.
        if len(pool) > self.limit:
            pool = sorted(pool, key=lambda bw: -log(1 - self.rng.random()) / bw[1])
        peak = max(w for _, w in pool)
        scaled = [(b, max(.02, w / peak)) for b, w in pool[:2 * self.limit]]
        return scaled[:self.limit], scaled[self.limit:]

    def sense(self, loss, squares):
        default = super().sense(loss, squares)
        self.candidates = self.expand(self.positions, loss)
        if len(self.candidates) < 2 or (loss is not None and
                                        chess.square_distance(loss, self.own.king(self.color)) <= 2):
            return default

        # Expected reduction in uncertainty from each 3x3 scan. Estimate the
        # distribution on a subsample, but keep the full pool for the actual scan.
        pool = self.candidates
        subset = self.rng.sample(pool, 128) if len(pool) > 128 else pool
        total = sum(w for _, w in subset)
        king = self.own.king(self.color)

        def information(square):
            mask = chess.BB_KING_ATTACKS[square] | chess.BB_SQUARES[square]
            groups = Counter()
            danger = 0
            for board, weight in subset:
                group = (board.pawns & mask, board.knights & mask, board.bishops & mask,
                         board.rooks & mask, board.queens & mask, board.kings & mask)
                groups[group] += weight
                if board.attackers_mask(not self.color, king) & mask:
                    danger += weight
            entropy = sum(w * log(total / w) for w in groups.values())
            return (entropy + 4 * danger) / total + .2 * (square == default)

        return max(squares, key=information)

    def recover(self, parents, seen, loss):
        # Particle depletion: repair hypotheses using known own pieces and exact
        # observations. Preserve a plausible unseen king, never read the referee.
        visible = dict(seen)
        other = not self.color
        found = next((s for s, p in seen if p == chess.Piece(chess.KING, other)), None)
        recovered = {}
        for parent, _ in parents:
            board = self.own.copy(stack=False)
            board.turn = self.color
            board.ep_square = None
            board.castling_rights |= parent.castling_rights & parent.occupied_co[other]
            for s in chess.scan_forward(parent.occupied_co[other] & ~parent.kings):
                if s not in visible and not board.piece_at(s):
                    board.set_piece_at(s, parent.piece_at(s))
            for s, piece in seen:
                board.set_piece_at(s, piece)
            if found is None:
                last = parent.king(other)
                cells = [s for s in chess.SQUARES if s not in visible and not board.piece_at(s)]
                if not cells:
                    continue
                sq = min(cells, key=lambda s: chess.square_distance(s, last))
                board.set_piece_at(sq, chess.Piece(chess.KING, other))
            # For an unseen loss, allow several possible capturers. En passant
            # can also leave the lost pawn's square empty.
            if loss is not None and loss not in visible and not board.piece_at(loss):
                for kind in (chess.KNIGHT, chess.BISHOP, chess.QUEEN, chess.ROOK, chess.PAWN):
                    child = board.copy(stack=False)
                    child.set_piece_at(loss, chess.Piece(kind, other))
                    recovered[key(child)] = (child, 1.)
            recovered[key(board)] = (board, 1.)
        return list(recovered.values())

    def votes(self, moves):
        counts = Counter()
        probes = 0
        for board, _ in sorted(self.positions, key=lambda pair: -pair[1]):
            if not board.is_valid():
                continue
            if self.engine is None:
                self.engine = chess.engine.SimpleEngine.popen_uci(os.environ["STOCKFISH_EXECUTABLE"])
                self.engine.configure({"Threads": 1, "Hash": 16})
            # Clear all history between sampled boards, including the first.
            vote = self.engine.play(board.copy(stack=False), chess.engine.Limit(nodes=500), game=object()).move
            if vote in moves:
                counts[vote] += 1
            probes += 1
            if probes == 3:
                break
        return counts

    def evaluate(self, request):
        score = 0
        for board, weight in self.positions:
            move = revise_move(board, request)
            target = board.king(not self.color)
            if move and move.to_square == target:
                score += 1500 * weight
                continue
            capture = capture_square_of_move(board, move)
            gain = VALUE[board.piece_type_at(capture)] if capture is not None else 0
            board.push(move or chess.Move.null())
            # Immediate opposing captures, including the RBC king capture.
            king = board.king(self.color)
            danger = board.is_attacked_by(not self.color, king)
            cost = 0
            if move and board.is_attacked_by(not self.color, move.to_square):
                cost = VALUE[board.piece_type_at(move.to_square)]
            pressure = board.is_attacked_by(self.color, target)
            distance = chess.square_distance(move.to_square, target) if move else 8
            score += weight * (4 * gain - 300 * danger + 16 * pressure - 3 * cost
                               - .5 * distance - 10 * (not move))
            board.pop()
        return score

    def choose(self, loss, seen, moves):
        estimate = self.remember(seen)
        consistent = [(b, w) for b, w in self.candidates if matches(b, seen)]
        if not consistent:
            backup = self.expand(self.reserve, loss)
            consistent = [(b, w) for b, w in backup if matches(b, seen)]
        if not consistent:
            consistent = self.recover(self.candidates or self.positions, seen, loss)
        self.candidates = []
        self.positions, self.reserve = self.sample(consistent)
        votes = self.votes(moves)
        total = sum(w for _, w in self.positions)
        scores = []
        for move in moves:
            risk = self.priority(estimate, move, loss)
            advice = 8 * votes[move] / max(1, votes.total())
            development = 10 if self.line and self.line[0] == move else 0
            scores.append((self.evaluate(move) / total + .35 * risk + advice + development, move))
        return self.best(scores)

    def result(self, requested, taken, capture, *, finished=False):
        def compatible(pool):
            for board, weight in pool:
                expected = revise_move(board, requested) if requested else None
                if expected == taken and capture_square_of_move(board, expected) == capture:
                    child = board.copy(stack=False)
                    child.push(taken or chess.Move.null())
                    # A continuing game rules out a hypothetical king capture.
                    if finished or child.king(not self.color) is not None:
                        yield child, weight

        accepted = list(compatible(self.positions + self.reserve))
        if not accepted:
            # The result itself can disprove every sampled board. Keep exactly the
            # observed transition and remove obstructions along the confirmed path.
            for before, _ in self.positions:
                target = before.king(not self.color)
                board = before.copy(stack=False)
                if taken:
                    for sq in chess.scan_forward(chess.between(taken.from_square, taken.to_square)):
                        board.remove_piece_at(sq)
                    if capture is not None:
                        board.remove_piece_at(capture)
                    board.push(taken)
                else:
                    board.push(chess.Move.null())
                if board.king(not self.color) is None:
                    free = [s for s in chess.SQUARES if not board.piece_at(s)]
                    sq = min(free, key=lambda s: chess.square_distance(s, target))
                    board.set_piece_at(sq, chess.Piece(chess.KING, not self.color))
                accepted.append((board, 1.))
        super().result(requested, taken, capture, finished=finished)
        self.positions, self.reserve = self.sample(accepted)

    def close(self):
        if self.engine is not None:
            self.engine.quit()
            self.engine = None
