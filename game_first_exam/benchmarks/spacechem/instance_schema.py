"""Frozen SpaceChem configuration, independent of scientific dependencies."""
import hashlib
import json


SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'spacechem'
FIELDS = {'seconds', 'difficulty', 'kind', 'archive', 'engine_versions'}
METRICS = {'record_proximity'}
PROFILES = {'ce-text-v1'}
REDUCERS = {('family_macro', '1.0.0')}
FROZEN = {
  "bonding_2": "72f546bc08d86c6353d525f30b039b8ea6edd014ea0c9389eade5df0fe02007b",
  "bonding_3": "f50822bd677832ebe98da009c1e142d6d37299d1b16c80dec9919fc454ac136d",
  "bonding_4": "7736442435b268c9b441ff5315313d935ab5efb75e33fba0cfa25bea5cb1d3b7",
  "bonding_5": "a656cb45bcdb5a73b62f10685ce30142ddf4db7c0a60a5d3b2fc6137871b45bc",
  "bonding_6": "4e99a567fe30c955ff95022fed23e01a6c041d4643b21914a9d36f0d1eb7408b",
  "bonding_7": "1183887a4ba3561efccac7e65bb80055b4fe6f14879547ef0c1575dcd27b9a2b",
  "fusion_1": "ff31271a0f183328fc0e982cf85bfc52931afbd3029656a7d8871a865be13e6b",
  "fusion_2": "9c28953e1d45dd84f67b26e75cbebcac29ba8453ca1a4ae8a28e39f1b6814204",
  "fusion_3": "c950f6e4f4c7417cb0a7af3776c6bcfb02aaee06da20ff3d082fb000c5b967d0",
  "fusion_5": "7a741675d9339ada324d2a1653d58bf309941b263cdba207604014545865831f",
  "fusion_6": "22e6c1561d3a9d564182cc5f7a1ddc572925b90d2d901670cb38f9766162d357",
  "mining_1": "a3a691ace184478ab31aaa39a97eafc6b89f3f256b962e168f9deae4e9e1c23b",
  "mining_2": "4f7b7b6ea63ac129df77b50d7acba42cff45054c2513464f56670259369bb4ea",
  "mining_3": "c1f72dbbb13e19ad8bb64284754e37ba21762e9ce588b58209947a31577342b0",
  "mining_4": "9d3603e72516a9cb97475a637be288d5f2975e1bf35f301629df6d14d3e82a62",
  "mining_5": "8775b8200eeadfc865fa0b9a483dbc45e06561fc51d5d6754a413303055f3ea7",
  "mining_6": "a5b4a76d89fef0bce7855ce291f7314b564390456daab2fafdd841d95f3c5377",
  "mining_7": "d7303b94e46390c76d068a754c2dd6d67ee35bb308b12002892fecaad6dea955",
  "organic_1": "d70f42415f427494c2cd781ca9fa57a26b1175c149f805b534f34c6c4e084312",
  "organic_2": "a0fc647a3fd4c1c274e2b1af73fc2f9965367d1256c079799017c6b272ccfc1d",
  "organic_3": "7a4bef18269a11a5cbc758d3419b0e2f5128e61e2adf103b4c330cbab25228d7",
  "organic_5": "9e5de6501f4451bf16946e6e4898d4b290a61dd313d0de6d006869a1cbb45501",
  "organic_6": "851c5c385a30b3af47c283d08f3a89ac04c995127348c46abf482ab569d5c764",
  "production_tutorial_1": "2285be5b9dd38e74fb74d3c9b86bb3432b57519ea74d1f0b9743f37477b8e4f7",
  "production_tutorial_2": "86ea5ff82fa517c270f0621768012101962195a7e2a3c2703ae78b5dd314b65e",
  "production_tutorial_3": "26f6b44095617082e568a781dbcaaa23174cbe47059c3426ac5d880c8b8dfe93",
  "quantum_1": "f7b2008fa05618ca6f42a41bdeda275617ed135e3e39bd52b5051068b4e1d07b",
  "quantum_2": "c7078a927ce12dc780961ca78705a41877fd00ec769ab389822c3fd896348578",
  "quantum_3": "d3f4c222539d733bb169ccfdc1bfc7e9dd08055647af78b06a282c62dc768ef8",
  "quantum_4": "ca7bbcf3f6b998985cea668b5f534094efa355f4ac20b980887335237d860015",
  "quantum_5": "3fd4781d8c85721be9536be94a26a87581e81ebc442de85ed3f65451cffa3148",
  "quantum_6": "976f18fe99c183c235dea652a37ae6eee38a85d4ba2fa5fcb47ba738b924d946",
  "research_1": "975e4ef4da408d9d656a8e881a927bdeefceb16e2a9891b9aeedebf6ee0bef64",
  "research_2": "a7c9cd73931beda3526c257f7944b2d071e3955c87373cc6a41079130aa488aa",
  "research_3": "e75c4f19eb8e6b70b5bb2985abff8477634918495c7d2f54aff5887dd882b0b2",
  "research_5": "645cff123cc73aace0e568ed8331f9bbcf81300b355a959e7b9a738de2964fed",
  "research_6": "383b240cd4f01d00264247b8b200b8584a1089fcb54a90b08f6c190c5304563a",
  "research_example_1": "7933c80f104e2db277fde35e2b544bf1197a8c5b63199df4eeb9016ad8b2f677",
  "research_example_2": "a1135bc46d20380b1d81486b6241ee0e08a362040d145c7d27ad74b52938c0a8",
  "research_tutorial_1": "bde4bd9debc7da794e9bfe7cc1fb745cf4c08829ded4a9e96b24b18088affe55",
  "research_tutorial_1point5": "7df164cebea543c96c54e508e65363a65eefdd0561baf8085a844edcfc3798d9",
  "research_tutorial_2": "2b7da83d2a559e43eb22517339f9ae74613d56808ac0995f1bcc294564be02d5",
  "research_tutorial_3": "7e8c4b196c5cd167a19d8fca38b40940afbf78da86989756f91242c383ca4271",
  "research_tutorial_4": "d0dc865c620b0599f973ab63b661be98f4878abe6acd7f3b9a3d663dcb6753cc",
  "research_tutorial_5": "4b3e1753dc461085c934af0cf23296fd870662933db7bbf3c3973d75dd39f93e",
  "research_tutorial_6": "a9a9dbdf72d28f3c9f298e46fce439cec7367c049a52d8886d86d30b1b4e53b8",
  "sensing_1": "b6297939c1235d1129ef5a7aa709c222d6d3bfede842aa8cc6d391a1bc6f13d3",
  "sensing_2": "a7fd407921508e35a0824dc3f48e377a971880927f4b9d166cf2b7b7c77db517",
  "sensing_3": "41fa53010426bb10174b7e56d9fa476a9146d43439ba8dde772d740864f968dd",
  "sensing_4": "cda0fdcfbc39a2107f2d2a66fc6f66a5bf39e4dbcf263d7820b081fc5681aedb",
  "sensing_5": "7a3a2b5208f0775e1b6911f04b638047f8645c2f3f5a091e2a2d80eae7c11d5b",
  "sensing_6": "78c0732f3f437c9ae9c2860f74f5b67c581105c3b82b05a22d5e8cb82a76e213",
  "tf2_1": "adb704f25286aa7653f3fb8048b3b17067b6c966e19774d07324746fe3ec787d",
  "tf2_2": "a43edced5139a9096e95a7211a5f4def335498fa59f93ab5b62da0cedcc77d62",
  "tf2_3": "aef24107d240b300588f2ae6fedc9cc30895e459e64fa03f74dd3120f1f5c09d"
}


def validate(value):
    digest = hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()
    if FROZEN.get(value['family']) != digest:
        raise ValueError('Unknown or modified SpaceChem instance')
