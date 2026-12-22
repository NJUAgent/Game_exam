"""Trusted environment options for the published GTAVBench catalog."""
import json
import re

BENCHMARK = "gtagym"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "gtagym/mcp-stdio"
SOURCE_COMMIT = "0d8f0fd7396caa4ccbbab9fe50ab382db717f773"
FIELDS = {"source_commit", "task_id", "renderer"}
METRICS = {"score_100"}
PROFILES = {"gtavbench-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": True, "action_mode": "text", "timing": "action-stepped", "native_truncation": True}
FAMILIES = {"c01": "outdoor-road", "c03": "follow", "c04": "chase", "c05": "escape",
            "c08": "air", "c10": "shooting", "c11": "sniper"}

# Original full-catalog seeds and zero-time fingerprints. Never renumber after selection.
WORLDS = {
    "c01-n04": (1272, "c689ab7b9e71c291b253b7fded63e36431d6f3b6458127c76f312fbd7fbae33a"),
    "c01-n05": (1282, "3e9fa4f42f1029858263457387e8a86f9f27cf119b145d445fd09c3439eeb555"),
    "c01-n06": (1292, "88075e1b5518fad52d27ae3b3593e6c69d98817ae941e0a10b722e3614f3023b"),
    "c01-n10": (1324, "3280d905f9b020d47cdc9c8f44af3eed6cb87f1af547daa4528482372b0cf901"),
    "c01-n17": (1365, "db1937c2015dbe7767e76ecbf3aa44bf1bd632a5e83e26a79468b94f48c93f2e"),
    "c01-n18": (1368, "9b80cc5975890664c5b151edc546692ee403b8e92a1d70dc18b6518a70de74c3"),
    "c03-n01": (1244, "3680c2fc8e53fdd98cceff172b0099925bd35b85ba182a8932a2dd301cd49e29"),
    "c03-n06": (1294, "f297b5ebe84fa07b7eeed365d5cc4de24c65d5477bb36961d2fb4debc9a03077"),
    "c04-n01": (1245, "eb0457248705156358dd87ec773693e618519e8e5dce9b0faa31f7e475c129af"),
    "c04-n02": (1255, "7a2040baea71b7554629eddc87deab947c6adf4a70fc91a4b9f8feaaa0348fd7"),
    "c04-n03": (1265, "15ff3111d6a5081ab91bbcc5d45d46a2d6efd47832bc5ac135013744f86f37ae"),
    "c04-n04": (1275, "3169ea7e35bc5d5d127034f58272aa8fb5da225262989443dbe2ad29e6cca3f9"),
    "c04-n05": (1285, "27a27ace03b96398a1ee6920156e679d39c34045a007c3b31a8771ed990cfedd"),
    "c04-n06": (1295, "9e6bc706700f6ab91b52fac4a422b819463bbdd02cb9cd18d8405489f7c4e8ba"),
    "c04-n07": (1303, "8a5ee01b0b959a70e712bec276b7f931c27b145b061479fe25d4afa851cd0de1"),
    "c04-n08": (1311, "27ad36f305b5a06ef52ff50bc2a8d533023ed303f9c4e669f8067524fc7c35f4"),
    "c04-n09": (1319, "6f70aa5dc795f014d894e24d17dfb772ebc4d84068a6bb6865cda08374762933"),
    "c04-n10": (1326, "f722bf055136f2ddace4fb7027e6a9c52650956c27cdcfd69b16ca75a3af33f7"),
    "c04-n11": (1333, "ec251664d89f3e7b7a2c59d11b654d607c4229af558673177b87e46d62911749"),
    "c04-n12": (1340, "c909ae5f2648c701095a3264367480bbfb3a5b837701ea917458c90ce8ce0a7e"),
    "c04-n13": (1346, "3fbf47247fcd580f51059ea7e95f94fd73948119aaf8fa66f097dd7159bc214e"),
    "c05-n01": (1246, "dc0c7c18acfc8a382b6193d3dfa0054bbf673704ea0309d21a54fffd4a2e2cb7"),
    "c05-n02": (1256, "26e920358e8a2425fe80b257d8c9e98ba827ff7a683cb43f4612abd6464f191f"),
    "c05-n03": (1266, "35199a00657e79d83c159abdcbc53771d2aad289b47abcdb1b8f9d830e93a92f"),
    "c05-n04": (1276, "151cd6ee5ed67fe05ad7cdc957f04f5d218cb1b27a3b83f34e64016221cf5ff8"),
    "c05-n05": (1286, "3eed9857f4a32c0d7d22a331c06f14bf735b45407461e9c07f5d6728850aa00b"),
    "c05-n06": (1296, "c04e26fa9e3a3824d828de4bae0741ce5d317ffe0c693a43e6f63ad3cb2835b0"),
    "c05-n07": (1304, "2c13cac52ddaa1da1a5d23b286ca77c67442034d7ddfb5f06f8113ba3701807f"),
    "c05-n08": (1312, "f9d4873407ee43c89b854874e45047aae57a2ff379289dc4b559a80e0d5a36ba"),
    "c05-n09": (1320, "e87b9ad3cb067715514e4242314d7a41c1cb65878ba51b5498abf0d726e66045"),
    "c05-n10": (1327, "aeda792554796b155ad22d21f517d1c237083f2049f1a1d7a2d00b461c3cd1ce"),
    "c05-n11": (1334, "52fdde7d0f47de690f93e1263f6fc7063a3b2f4d847d746578f7ee76e15ba123"),
    "c05-n12": (1341, "844cd54685d7d5ca8f48327b99240f68cdeb9d1face42a30c1da1b0d0d9bb121"),
    "c05-n13": (1347, "057d5885b8f737da1a60dd0f5083a7ea062af53d2b0272242b6929364729c835"),
    "c05-n14": (1352, "54c06d307aac6c34e471540e4d159b4c168e3b0d316d644bdb89342f0d55ee8e"),
    "c05-n15": (1357, "5183ae4a954f616035634d154b8cfa7ce229328310e7f20f57877fc13a86d5bb"),
    "c05-n16": (1362, "a1bdf8e878bb6f40f39d45f418c6fb136233be6a6b44a32888a034cb2688c7d8"),
    "c08-n01": (1234, "c874203aae67671d4c06765238cb7d262c9290f01f1e849cb0fc2ce085504f88"),
    "c08-n02": (1235, "14c68dd853feb2781799b2b487abbaeb94531f88add5d204f05bf06f70733379"),
    "c08-n03": (1236, "1d036f9d05a5b33706c9ceb6842c7d91b565fb7de740161ee0ced7b3cc8eec4b"),
    "c08-n04": (1237, "902197945d55dc59f22adcf2d860a44356cf0a48374c1c9f5e10d2a59b6739c0"),
    "c08-n05": (1238, "c6752310742069a0dfe87362a4b7b6c106d872743eb8d21c91e63e5f545d42f4"),
    "c08-n06": (1239, "06cc68bb7274bb352afecc549b7861ca3ff8dc7478b62dbc095e59833b568a75"),
    "c08-n07": (1240, "27520eb993905bedc00bc53d5501821d6b56a7a8a6dc266f37dcfed462a43446"),
    "c08-n08": (1241, "f1cbef407d965edb6d827bfff4718bf2c18c6c276bfc8a80b5c79d8a096d73c6"),
    "c10-n01": (1234, "078fc404e922dcf41d48060e7225fd8ad5e262b9b86bd63eea8e96996db854b5"),
    "c10-n12": (1234, "c7d8fdfe7d45856fb8e007033cb34b019b4a3669708b279492c7d3fb961f56e1"),
    "c10-n19": (1234, "02f44f82de93204bd8cf8cb687f3a07bc6882430ae7b531bc1f1a8933d0fb934"),
    "c11-n02": (1234, "40f8044592f44a6d6826b8af5a4df1d815c56e40a86e6258af3363b9b73a8448"),
    "c11-n03": (1234, "540a4adf2f715735736f37299340cd731e5847e6a478c8b1cf76f4a80eb84d55"),
    "c11-n04": (1234, "24b8c099cd830627c0823d50042c1eb3430ff05331275bd7be38270f44e1b517"),
    "c11-n05": (1234, "e018636dbd0bcea18cce60eb2be1d84934fb0b8b772859252114fe1284911b91"),
    "c11-n07": (1234, "7301b963cfe4a05783745aa2a4ff6a1a78c3153e02aff432fe21c84a241d5feb"),
    "c11-n09": (1234, "52c869c2012ad469a435b2b89fbc1178bf533991c64c32dbc8fd0b9ec4395fdb"),
    "c11-n10": (1234, "4dae4366d92e8e781f1e4dbbb78fed5801d3da6d0dd4f6fd7847b5493bc398f3"),
    "c11-n12": (1234, "e1c839e27ab66ba5bd557988a5a9daf3ef071482830aa24c6ba966b857552a48"),
    "c11-n17": (1234, "2b59c83121b4b820890cd437edef8e0c0c4b5229936cebfff536e42f74f04ae0"),
    "c11-n18": (1234, "fbdb016526427b21a2b55c785b92d00575c4d7a6d21d8e94b8d34bf4bec3d101"),
    "c11-n21": (1234, "942b10b1a11c25c7ff102929d9d0513052445192008b9ced571a7f56ad771948"),
    "c11-n22": (1234, "17d3de9ce879c8c59bce20d4db8fee1003058a8594c955625788abcbf5c7cfa9"),
}


def frozen_instance(task_id, renderer="cpu"):
    if renderer not in ("cpu", "gpu"):
        raise ValueError("the exam renderer must be resolved before launch")
    if not isinstance(task_id, str) or task_id not in WORLDS:
        raise ValueError("unknown GTAVBench exam task")
    seed, initial = WORLDS[task_id]
    family = FAMILIES[task_id[:3]]
    return {
        "schema_version": "game-instance/2.2", "adapter_version": "1.0.0", "protocol": "game-standard/2.2",
        "benchmark": BENCHMARK, "source_commit": SOURCE_COMMIT, "env_id": task_id, "task_id": task_id,
        "family": family, "seed": seed, "renderer": renderer, "observation_profile": "gtavbench-rgb-v1",
        "max_steps": 20 if family in ("shooting", "sniper") else 300, "capabilities": dict(CAPABILITIES),
        "initial_state_sha256": initial,
        "metric_spec": {"primary": "score_100", "reducer": "family_macro", "reducer_version": "1.0.0",
                        "success_label": "task_completed"},
    }


def validate(value):
    if not isinstance(value, dict):
        raise ValueError("expected a GTAGym instance object")
    if value.get("protocol") == NATIVE_PROTOCOL:
        return _validate_native(value)
    expected = frozen_instance(value.get("task_id"), value.get("renderer"))
    if json.dumps(value, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True):
        raise ValueError("GTAVBench instance differs from the frozen exam")


def _validate_native(value):
    fields = {"benchmark", "protocol", "source_commit", "task_id", "seed", "renderer"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("unexpected GTAGym environment fields")
    if (value["benchmark"], value["protocol"], value["source_commit"]) != (BENCHMARK, NATIVE_PROTOCOL, SOURCE_COMMIT):
        raise ValueError("unknown GTAGym environment profile")
    if not isinstance(value["task_id"], str) or not re.fullmatch(r"c(?:0[1-9]|1[01])-n\d{2,3}", value["task_id"]):
        raise ValueError("use a published GTAVBench catalog ID")
    if type(value["seed"]) is not int or not 1 <= value["seed"] <= 4294967295:
        raise ValueError("seed must be a positive 32-bit unsigned integer")
    if value["renderer"] not in ("cpu", "gpu"):
        raise ValueError("renderer must be explicitly cpu or gpu")
