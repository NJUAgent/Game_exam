"""Check the completed walls and compare program lengths with the shortest solutions."""

TARGETS = {
    "primer": [
        ("cde74fa20addef654378aa44c52fc0e27177ca05592c7a98a4a859639663eff3", 2),
        ("b0401529e131bc26bb17414e1fe837425362580ccd79bd2cecdda269d876757d", 3),
        ("5e95e78ad0d6e887404e6c675aea94468d7cae871a9088190a966d420b437f8b", 3),
        ("743176b3fd8c5b49d9511a27247ef737c6621da82768d7862c59a15eabfd421a", 3),
    ],
    "stacks": [
        ("3b2cc75dd1663919e2f7bbcd94e85766496c4854f7e471eb38016361bd6aafab", 4),
        ("92b777b7b7fb39fd54cdf4e4822256901c65e0c5e56804c01c4bf3dedaba23ce", 4),
        ("2be339b3b1f02f5a6ff3922d10cdce1794f1b4d1c1dad7d089d01f3168650cf5", 4),
        ("be3704cc446d3917f5aee5971e4a40ede02c816e9a0c9ca72ecc6d4787aaab09", 5),
    ],
    "paired": [
        ("e3e388d8df3abdc16bf51a4673630d34d26de2fd5ebb595dd3a9a744723a6b44", 5),
        ("73f70bce3470056c8bd64c46e766972203789f9e081e39a0e84b6411c7832c36", 5),
        ("96160f9c0ea68f5ed32a6636cb8895dc5262eb48acd4f9f0c7c2edf807e2e46b", 5),
        ("d3943cb97f579b46b92da5d9e27506fea60eb079097daaff7b8a6550271a05ba", 5),
    ],
    "partition": [
        ("31e1c5295db1ab9829de0654598612030ed05d1bad7c0089601ee77435d1080e", 6),
        ("7eaec7204958f16c1e8290e1bcc4e4916a97d4cbe1d14950c4e830af9abe9494", 6),
        ("e9a9d45dce96e7691279f62ef44e8d27446529e0b76d39fc1178425fc6219a85", 6),
        ("b0c9f7d2e33dcde91012cce9527b341a0875f5c8b358f5f5b475594377167146", 6),
    ],
    "sprint": [
        ("4d9d3e774bc5115ca3c0695a2997489553f3e3734e1fb495a5de8fdf17a33a29", 6),
        ("ac76c289f7f6ad99222f958318f3ed486f5a2410ef5fc8bbdca6f68a3fff4a05", 6),
        ("2154947f68cd2d269461b7975a9fdbbb6526005532bf293898bb928f413da37d", 6),
        ("6d3a615535fce274a8bdbe2e8335293590bcf8d5bbfa9bf86280572e53b3adb2", 6),
    ],
    "triple": [
        ("51f2023db4b87140eded03f8bc1bf9f2ad0847f90a7460330b467859e996022f", 6),
        ("6fadbbaf29612934bb8af39b3094405399c8e4a45e48297377445727fa0f7ce3", 6),
        ("46428eb2fa2dccceb1040da716e8f8af52a03185db103c9221120fff1e9abcfa", 7),
        ("ff1059e1944161bb2cd01bee45d819caa4ed6446c9a83dadd2b12ca79be28921", 7),
    ],
    "precision": [
        ("c9010ebb1be43f09593cbd31c91c16c95826dd933a1baf01f5fa352187526266", 7),
        ("1141d497215c0e0d4977d8a550451cd37dc0aa1ebb50615636ba82d2d244d20d", 7),
        ("b91b6e41ae4b11751b5db72a54750923b378091c5b4f85c8b62a0d807223f734", 7),
        ("b10de1e032903a956cf8cd6f54d676d9c22eeac834afef869e2ba4d1f486e763", 7),
    ],
    "minimal": [
        ("f6adce17926b7df5507462eb1bb3ba815bdd4a06dbe81151cfa59d9827496c0f", 7),
        ("0e5ef1b77de3fc89c69a8b15a5ca1e858a27c86c693c4654604e17e9f25afc69", 7),
        ("c85f25643ecbd4e8a7650e81e3618322b0165e30170c0e1c70d30bdc0c88d708", 8),
        ("dd3edad8aac769b14a6158f8c948c928e07eecb2ce560fe553a87f745b433768", 8),
    ],
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    targets = TARGETS[instance["family"]]
    checkpoints = metrics["checkpoints"]
    if metrics["family"] != instance["family"] or metrics["tick"] != final["steps"]:
        raise ValueError("Wrong scenario or decision count")
    if metrics["cleared"] != len(checkpoints) or len(checkpoints) > len(targets):
        raise ValueError("Invalid progress")
    previous = 0
    points = 0.0
    for (step, result, length), (target, minimum) in zip(checkpoints, targets):
        if type(step) is not int or not previous < step <= final["steps"] or result != target:
            raise ValueError("Invalid checkpoint")
        if type(length) is not int or not minimum <= length <= step - previous:
            raise ValueError("Invalid program length")
        points += 0.7 + 0.3 * (minimum / length)
        previous = step
    score = points / len(targets)
    if metrics["solution_score"] != score or final["return"] != score:
        raise ValueError("Score disagrees with saved program lengths")
    won = len(checkpoints) == len(targets)
    if (
        (won and previous != final["steps"])
        or metrics["win"] != int(won)
        or final["success"] != won
        or final["terminated"] != won
        or final["truncated"]
    ):
        raise ValueError("Outcome disagrees with ordered target matches")
