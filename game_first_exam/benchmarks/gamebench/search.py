"""Bounded negamax over ranked native successors. Scores are from the mover's perspective."""


def choose(children, position, depth, rng, width, terminal):
    def value(node, remaining, alpha, beta):
        if (score := terminal(node)) is not None:
            return score
        best = -1001
        for score, _, child in children(node)[:width]:
            if remaining > 1 and abs(score) < 1000:
                score = -value(child, remaining - 1, -beta, -alpha)
            best = max(best, score)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best

    candidates = children(position)
    if depth > 1:
        candidates = [(-value(child, depth - 1, -1001, 1001) if abs(score) < 1000 else score, action, child)
                      for score, action, child in candidates[:width]]
    best = max(score for score, _, _ in candidates)
    return rng.choice([action for score, action, _ in candidates if score == best])
