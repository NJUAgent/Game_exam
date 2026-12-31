"""Bounded read-only context for explicitly migrated Harbor ablations.

This is historical reference retrieval, never a model gateway or a live engine.
"""
import hashlib
import json
from pathlib import Path

CONDITIONS = {'baseline-strict', 'prompt-only', 'mode-a', 'mode-b-frozen', 'full-frozen'}
FILES = {'skills-hand.json', 'skills-filled.json', 'memory-frozen.json'}

class FrozenContext:
    def __init__(self, condition, directory, digests):
        if condition not in CONDITIONS:
            raise ValueError('unknown migrated ablation condition')
        self.condition = condition
        self.data = {}
        if condition in {'baseline-strict', 'prompt-only'}:
            return
        if set(digests) != FILES:
            raise ValueError('missing frozen context digests')
        for name in sorted(FILES):
            raw = (Path(directory) / 'assets' / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digests[name]:
                raise ValueError('frozen historical context checksum mismatch')
            self.data[name] = json.loads(raw)

    def retrieve(self, state):
        if self.condition == 'baseline-strict':
            return None
        result = {'condition': self.condition,
                  'decision_frame': 'Check immediate threats and resources, compare legal action sequences, and maintain a compact strategic note when it helps. Native observed facts override historical examples.',
                  'skills': [], 'historical_episodes': []}
        if self.condition == 'prompt-only':
            return result
        screen = state.get('screen')
        categories = {'COMBAT': {'combat', 'boss'}, 'MAP': {'map'},
            'EVENT': {'rest'}, 'REST': {'rest'}, 'SHOP': {'deck_building'},
            'REWARD': {'deck_building'}, 'CARD_SELECTION': {'deck_building'}}.get(screen, set())
        if screen == 'COMBAT' and state.get('combat_type') != 'boss':
            categories = {'combat'}
        name = 'skills-filled.json' if self.condition == 'mode-b-frozen' else 'skills-hand.json'
        skills = [x for x in self.data[name] if x.get('category') in categories]
        skills.sort(key=lambda x: (-x.get('priority', 0), x['skill_id']))
        for skill in skills[:2]:
            result['skills'].append({'id': skill['skill_id'], 'name': skill['name'], 'text': skill.get('content', '')[:2500]})
        if self.condition == 'full-frozen':
            enemies = [(x.get('name') or '').lower() for x in (state.get('combat') or {}).get('enemies', [])]
            event_id = (state.get('event') or {}).get('event_id')
            matches = []
            for memory in self.data['memory-frozen.json']:
                kind, key = memory['kind'], str(memory.get('key', ''))
                match = (screen == 'COMBAT' and kind == 'combat' and any(n and n in key.lower() for n in enemies))
                match |= screen == 'EVENT' and kind == 'event' and event_id == key
                match |= screen == 'MAP' and kind == 'map' and memory.get('act') == state.get('act')
                if match: matches.append(memory)
            for memory in sorted(matches, key=lambda x: x['id'])[:2]:
                result['historical_episodes'].append({'id': memory['id'], 'kind': memory['kind'], 'text': memory['text'][:1400]})
        return result
