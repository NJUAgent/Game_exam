"""Trusted PTCG configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'ptcg'
FIELDS = {'opponent_policy', 'llm_harness', 'llm_warmup_games', 'engine_versions', 'engine_commit'}
METRICS = {'win', 'completion_score', 'native_return', 'native_steps'}
PROFILES = {'native-observation-v1'}
REDUCERS = {('family_macro', '1.0.0')}
DECKS = {'charizard_ex', 'gholdengo_ex', 'miraidon_ex', 'lugia_archeops', 'gardevori_ex'}
OPPONENT_POLICIES = {'random', 'greedy', 'first', 'llm'}
LLM_HARNESSES = {'basic', 'reasoning', 'react', 'reflexion', 'expel'}
ENGINE_COMMIT = '92c3cc4fe85a26f102d7bb6b3e8be7678512d2e5'
ENGINE_VERSIONS = {'ptcg-engine': '0.1.0'}


def validate(value):
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported ptcg-engine source')
    if value['opponent_policy'] not in OPPONENT_POLICIES:
        raise ValueError('unsupported opponent policy')
    if value["opponent_policy"] != "llm":
        if value.get("llm_harness") is not None or value.get("llm_warmup_games") is not None:
            raise ValueError("local opponent cannot configure inference")
        return
    harness = value.get("llm_harness")
    if harness not in LLM_HARNESSES:
        raise ValueError("unsupported llm harness")
    expected = 5 if harness in ("reflexion", "expel") else 0
    if type(value.get("llm_warmup_games")) is not int or value["llm_warmup_games"] != expected:
        raise ValueError("warm-up count does not match the frozen opponent")
