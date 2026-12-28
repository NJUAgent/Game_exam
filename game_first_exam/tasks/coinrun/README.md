# CoinRun native smoke suite

The suite freezes easy seed 7 and hard seeds 16 and 20 under Procgen 0.10.7. It uses the shared standard coding-agent interface, native 64×64 pixels and 15 native action combinations. Each formal episode has one opportunity, with a native 1000-action timeout and a separate 600-second agent budget.

Native completion earns 100 points and native return 10. Valid unsuccessful episodes earn 0 points. The family_macro reducer groups the easy and hard native distributions. These fixed smoke instances require difficulty review before use in a model benchmark.

The frozen references finish in 96, 98 and 59 actions. Continuous RIGHT and continuous RIGHT_UP both fail on each selected seed. A single policy that repeats ten RIGHT_UP actions followed by ten RIGHT actions solves all three without using image content. Formal exam selection needs stronger difficulty screening. This smoke suite uses fixed instances and has its own evaluation conditions.

Instructions expose public images and interface feedback. Seed configuration, serialized engine state, oracle actions and grading rules stay outside the agent image. At the native episode boundary, Gym3 automatically resets its engine. The adapter seals the first result and keeps the last pre-action image.

See the benchmark README for native compatibility and dependency details. Run tests/test_coinrun_contract.py and tests/test_coinrun_native.py in the pinned native environment.
