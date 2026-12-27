"""Frozen V-MAGE contract. The host and isolated verifier need only the standard library."""
import json

BENCHMARK = 'vmage'
SCHEMA_VERSION = '1.0.0'
METRICS = {'native_score'}
PROFILES = {'vmage-rgb-h360-v1'}
REDUCERS = {('family_macro', '1.0.0')}
FIELDS = {'archive_sha256',
 'dt',
 'engine_versions',
 'fps',
 'frame_ledger',
 'frames_per_decision',
 'initialization',
 'native_actions',
 'native_frame_limit',
 'native_game',
 'native_level',
 'native_level_sha256',
 'native_settings_sha256',
 'observation_size',
 'passive_action',
 'python_version',
 'sdl_version',
 'source_manifest_sha256',
 'surface_size',
 'upstream_commit'}

FROZEN_FIELDS = {'archive_sha256': '1047daa50004003eb9848205e1c420679e51d54d9a38acd3155da4aa8680e919',
 'dt': 0.033,
 'engine_versions': {'Pillow': '10.4.0',
                     'imageio': '2.36.0',
                     'numpy': '2.2.4',
                     'opencv-python': '4.11.0.86',
                     'pygame': '2.6.1',
                     'scipy': '1.15.1',
                     'tqdm': '4.67.1'},
 'fps': 30,
 'frame_ledger': 'pygame-base-capture-asymmetry-v1',
 'initialization': 'native-init_run-step-None-dt0-v1',
 'python_version': '3.10.12',
 'sdl_version': '2.28.4',
 'source_manifest_sha256': 'c78f261627da52a3a64a8381c66ad678553e015482d6c815db645d6df4a6da4d',
 'upstream_commit': '95d5d4a445bb0b75cce765c93107d87f84613e4d'}

GAMES = {
    'flappybird': {
        'frames_per_decision': 3,
        'native_settings_sha256': '6f411925aa489f791e77c02ab5628d9164272488806e6d34960988b35aec9f7a',
        'observation_size': [202, 360],
        'passive_action': None,
        'surface_size': [576, 1024],
        'env_prefix': 'V-MAGE-FlappyBird',
    },
    'pong': {
        'frames_per_decision': 3,
        'native_settings_sha256': '3a132049606e1d5f4c03db318b7b94a28b3aaec2e12183c487971c806f1d2609',
        'observation_size': [480, 360],
        'passive_action': None,
        'surface_size': [800, 600],
        'env_prefix': 'V-MAGE-Pong',
    },
    'race': {
        'frames_per_decision': 3,
        'native_settings_sha256': '49793fdafb10c9661dfa8c9b8219a0a84e17d2c4b922d29ed8c96e2d54328aed',
        'observation_size': [480, 360],
        'passive_action': None,
        'surface_size': [1024, 768],
        'env_prefix': 'V-MAGE-Race',
    },
    'supermario': {
        'frames_per_decision': 5,
        'native_settings_sha256': '738d0d85b36ee6e8a9ab3d6ad4cbb0396536ec1223e51129ba2ba4d4fbbbde97',
        'observation_size': [480, 360],
        'passive_action': None,
        'surface_size': [640, 480],
        'env_prefix': 'V-MAGE-SuperMario',
    },
    'tempestrun': {
        'frames_per_decision': 3,
        'native_settings_sha256': 'b624c083d02f7c66d6100c143263ac08f0c18a9c2ae89a9c7fa978b98e1e6949',
        'observation_size': [480, 360],
        'passive_action': 'NONE',
        'surface_size': [1024, 768],
        'env_prefix': 'V-MAGE-TempestRun',
    },
}

# Native level config SHA-256, capture ledger limit and ordered action set.
LEVELS = {
    'flappybird': {
        1: ('cd3d8ce00a3725c3113fc2c2efe4e54f7dec8cf05609b93c859b21d0cc0bbbe9', None, ['UP', 'DOWN', 'KEEP']),
        2: ('e1b0fd409cf18c5922248b04d2eeceb3c85cea78c7630daba38f5bcd6478be34', None, ['UP', 'DOWN', 'KEEP']),
        3: ('1eb93f5afd359a79cb6919da1ed2fb0d2f5f042a959b4a47a066a18bad093501', None, ['UP', 'DOWN', 'KEEP']),
        4: ('7298dff24e0453d3aa21f8b403ccdc94eb884124ea8b60880205bf64b374502a', None, ['UP', 'KEEP', 'NONE']),
        5: ('b3b94e27cc69d1bb41e4e8e55bb45fd445a3ddf116c822f04693d97f1433ca35', None, ['UP', 'KEEP', 'NONE']),
        6: ('2111389b57832815765dbba253bbb2a2ef2a21dfe22c8f3642ee10146d3abf8d', None, ['UP', 'KEEP', 'NONE']),
        7: ('3d600dbf9a777f900716949d4830ba2d521eb39cadc2d21cdae020b5c0055bb2', None, ['UP', 'NONE']),
    },
    'pong': {
        1: ('92198287e5fbfd1b89e9cd0cba5aae9a760974df3d638a3f92ac281ee5cf588e', None, ['LEFTUP', 'LEFTDOWN', 'RIGHTUP', 'RIGHTDOWN', 'NONE']),
        2: ('5c89c899526d1baac1d55c0be14a338666abbf877ce9b78cf4dc162a55a68a95', None, ['LEFTUP', 'LEFTDOWN', 'RIGHTUP', 'RIGHTDOWN', 'NONE']),
        3: ('e5184af55b1af04c56124d5f7da6535c36aa3383f1a561d1edd4f656ea56fc45', None, ['LEFTUP', 'LEFTDOWN', 'RIGHTUP', 'RIGHTDOWN', 'NONE']),
    },
    'race': {
        1: ('b921de201d2a84449b7cfea344ae355972e925d6cf4652e0949b6493ecdaeded', 100, ['LEFT', 'RIGHT', 'UP', 'DOWN']),
        2: ('0711e72387f300d4bd4b6a851e68e2fcaeb9f83c2fe1453f0df4ddb8e62d0699', 150, ['LEFT', 'RIGHT', 'UP', 'DOWN']),
        3: ('355cc29339fe4d9eea47dc998f2c420a70fda2c19edc5f82b4bda1e3071b9e1b', 150, ['LEFT', 'RIGHT', 'UP', 'DOWN']),
        4: ('1981bb851013ec64f6ac19feda5afaa12d52e713907e11c48c71b7d8ae9ddd69', 150, ['LEFT', 'RIGHT', 'FORWARD', 'BACKWARD']),
        5: ('875e730543be80e2c61977e7ce5fd876c21c5ea2d8467bfb3f5656259aae16b8', 150, ['LEFT', 'RIGHT', 'FORWARD', 'BACKWARD']),
        6: ('373fdc87aee0bd253bd8b4e3162902f3e2582170856f42d08bc1d3bdc4d4f0bb', 100, ['FORWARD', 'BACKWARD', 'LEFT', 'RIGHT']),
        7: ('36675492156bd1003c91f08a80bb179c70a17b0f8c60e80ff3bf9d5341c41b5e', 100, ['FORWARD', 'BACKWARD', 'LEFT', 'RIGHT']),
        8: ('fd90f6f1ac8a443645487a398fc371f5539cb26974946e7433b8016758e80f75', 300, ['FORWARD', 'BACKWARD', 'LEFT', 'RIGHT']),
        9: ('89373304d6b97c75396515eec9fd5271b021ed9c0cbc0a9764ce9dcdf23c8abc', 500, ['FORWARD', 'BACKWARD', 'LEFT', 'RIGHT']),
    },
    'supermario': {
        0: ('58852fd202ad042f99fd73d31c4f1d28e386abfc2f03b45d8cc13812aa751814', 5000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        1: ('3e6c984b50cc0f0115dd1e75fe692da15bb7d55acd43562d103e06170e478433', 400, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        2: ('9b8cf1291572591e67f49b3020cb036321e9f24ffedbdcd6484cd084506f0468', 1000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        3: ('8b462e92bf600b0dc24e7489155852b8e4caa30ba29ef63f0ff955f8f8e79bd4', 1000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        4: ('a98f5ce1601c4fa48ecbf2c2088bea837facf5d85316ad00e5307a8b0498d9c9', 1000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        5: ('7ae2ef5c7b2ecc7485f524ac24cba739212abdac88c14218a1c071d36abeb6e6', 300, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        6: ('ede21fc4c70bfff98980b5661f4e445b0bed30b3909a2a126ed6de47227b2f02', 300, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        7: ('7159d04f47a22b4e747940ee4bfffa1406260bc74784bbe62775b36c3dc1b466', 300, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        8: ('03160e5334e0efc194f625d9d813f83e56d15b731094e27996da78c2c56a603e', 1000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
        9: ('51160e3afff1090d8ea148ee40cc4a15ffbc3214a23b6b009367de711a09bf51', 1000, ['UP', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'NONE']),
    },
    'tempestrun': {
        1: ('92198287e5fbfd1b89e9cd0cba5aae9a760974df3d638a3f92ac281ee5cf588e', None, ['JUMP', 'LEFT', 'RIGHT', 'SLIDE', 'RISE', 'NONE']),
        2: ('5c89c899526d1baac1d55c0be14a338666abbf877ce9b78cf4dc162a55a68a95', None, ['JUMP', 'LEFT', 'RIGHT', 'SLIDE', 'RISE', 'NONE']),
        3: ('e5184af55b1af04c56124d5f7da6535c36aa3383f1a561d1edd4f656ea56fc45', None, ['JUMP', 'LEFT', 'RIGHT', 'SLIDE', 'RISE', 'NONE']),
        4: ('aa0266ca102f7ca43e963e1942b2ce67fd62af021cd5844ddf755b710b0af4b0', None, ['JUMP', 'LEFT', 'RIGHT', 'SLIDE', 'RISE', 'NONE']),
        5: ('b21b6c4c5d4833bc356cf9525f5b03568d19bd18575a47a9c16f4ee434477a7b', None, ['JUMP', 'LEFT', 'RIGHT', 'SLIDE', 'RISE', 'NONE']),
    },
}


def validate(value):
    game, level = value['native_game'], value['native_level']
    if (type(game) is not str or game not in GAMES or type(level) is not int
            or level not in LEVELS[game]):
        raise ValueError('unsupported native V-MAGE game or level')
    digest, limit, actions = LEVELS[game][level]
    info = GAMES[game].copy()
    prefix = info.pop('env_prefix')
    expected = FROZEN_FIELDS | info | {
        'benchmark': BENCHMARK, 'adapter_version': '1.0.0',
        'family': f'{game}-l{level:02}', 'env_id': f'{prefix}-L{level}-v2',
        'seed': 0, 'max_steps': None, 'native_level_sha256': digest,
        'native_frame_limit': limit, 'native_actions': actions,
        'observation_profile': 'vmage-rgb-h360-v1',
        'capabilities': {'images': True, 'action_mode': 'enum', 'timing': 'action-stepped',
                         'native_truncation': game in {'race', 'supermario'}},
        'metric_spec': {'primary': 'native_score', 'reducer': 'family_macro',
                        'reducer_version': '1.0.0', 'success_label': 'positive_score_auxiliary'},
    }
    for key, frozen in expected.items():
        if json.dumps(value[key], sort_keys=True, allow_nan=False) != json.dumps(frozen, sort_keys=True):
            raise ValueError('unsupported frozen V-MAGE field: ' + key)
