"""Versioned, explicit aggregation policies. Changes require a new registry key."""
import math
from statistics import mean


def family_macro(rows, complete):
    return {}


def crafter_achievements(rows, complete):
    if not rows:
        return {"crafter_score": None, "observed_crafter_score": None, "achievement_success_rates": {}}
    keys = set(rows[0]["native_metrics"]["achievements"])
    if not keys or any(set(row["native_metrics"]["achievements"]) != keys for row in rows):
        raise ValueError("incompatible achievement vectors")
    for row in rows:
        if any(type(v) is not int or v not in (0, 1) for v in row["native_metrics"]["achievements"].values()):
            raise ValueError("invalid binary achievement vector")
    rates = {key: mean(row["native_metrics"]["achievements"][key] for row in rows) for key in sorted(keys)}
    score = math.expm1(mean(math.log1p(100 * rate) for rate in rates.values()))
    return {"achievement_success_rates": rates, "observed_crafter_score": score,
            "crafter_score": score if complete else None}


def card_match(rows, complete):
    scores = {}
    for row in rows:
        m = row['native_metrics']
        name = m['game'] + ('-' + m['role'] if m['game'] == 'doudizhu' else '')
        if name in scores:
            raise ValueError('duplicate card match profile')
        scores[name] = m['native_score'] if m['match_complete'] and m['hands_required'] == 500 else None
    landlord, farmer = scores.get('doudizhu-landlord'), scores.get('doudizhu-farmer')
    return {'paper_scores': {'doudizhu_landlord_win_rate': landlord,
                            'doudizhu_farmer_win_rate': farmer,
                            'doudizhu_balanced_win_rate': (landlord+farmer)/2 if landlord is not None and farmer is not None else None,
                            'uno_mean_native_reward': scores.get('uno')},
            'paper_protocol_complete': complete and len(scores) == 3 and all(v is not None for v in scores.values())}


# Poker/team win rates and UNO native rewards have no common overall scale.
card_match.aggregate_primary = False


def card_native_payoffs(rows, complete):
    """Keep incompatible poker and Rummy utility scales separate."""
    expected = {'leduc-holdem': 1000, 'limit-holdem': 1000,
                'no-limit-holdem': 1000, 'gin-rummy': 100}
    legacy = [row for row in rows if row['native_metrics']['game'] in {'uno', 'doudizhu'}]
    result = card_match(legacy, complete)
    scores = {}
    for row in rows:
        m = row['native_metrics']
        game = m['game']
        if game in {'uno', 'doudizhu'}:
            continue
        if game not in expected or game in scores:
            raise ValueError('unknown or duplicate native card profile')
        scores[game] = m['native_score'] if m['match_complete'] and m['hands_required'] == expected[game] else None
    return {**result, 'native_mean_payoffs': scores,
            'protocol_complete': complete and len(rows) == 7 and
                result['paper_protocol_complete'] and len(scores) == 4 and
                all(v is not None for v in scores.values())}


card_native_payoffs.aggregate_primary = False


REGISTRY = {("family_macro", "1.0.0"): family_macro,
            ("llm4cardgame_match", "1.0.0"): card_match,
            ("llm4cardgame_match", "1.1.0"): card_native_payoffs,
            ("crafter_achievements", "1.0.0"): crafter_achievements}


def resolve(name, version):
    try:
        return REGISTRY[(name, version)]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"unsupported reducer: {name!r}@{version!r}") from exc
