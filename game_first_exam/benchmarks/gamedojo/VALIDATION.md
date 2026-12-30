# GameDojo verification

Tested suite 0.4.1 on Harbor 0.31.0 with upstream main `a95d802ad086`. The pinned [GameDojo runtime and web bundle](README.md#notes-and-deviations) use engine commit `034aa9602a7a` and data revision `f6e5d7408cd9`. The adapter image is `gamedojo-files-0.2.2` at `c2b2486f436b`. The agent, simulator, verifier and native test recipes built without layer cache.

## Regression

On the previous verifier, changing only `metrics.boss_damage` from 1 to 0 in a winning record produced a valid zero on all 15 tasks. The independent verifier now recomputes damage from the last native boss HP and maximum HP. It checks the native sparse return, outcome and complete trace. Those HP fields are private to collection and grading.

The Eater of Worlds reference won in 428 packets with 0 of 8,040 boss HP remaining. Its Harbor run and three separate container runs had identical trace digests and byte-identical videos. The original scored 1 and the edited copy failed verification in each run. Needle Warden controls confirmed that real losses retain credit.

| Controller | Packets | Boss HP left | Native return | Score |
| --- | ---: | ---: | ---: | ---: |
| Idle | 70 | 380/380 | -1 | 0 |
| 30 reference actions, then idle | 113 | 355/380 | -0.9342 | 0.0658 |
| Full normal reference | 330 | 0/380 | 1 | 1 |

Idle controls also scored 0 against Kracko and Eater of Worlds. A loss can earn damage credit without a win.

## Coverage

- All 15 tasks expose the coding entry. A program reads 854 × 480 RGB observations and sends a compact command on 11 tasks or a keyboard and mouse packet on four Terraria tasks. The engine advances 200 ms per packet. Its 300-second native limit is separate from the 600-second session and 3,600-packet ceiling.
- Compared independently initialized upstream games and the adapter at every step. The initial states, pixels, state fingerprints, rewards and termination flags agreed. All 15 Harbor runs ended in a win and earned 1. Each recording decoded from the initial frame through the last action. The last column gives the first 12 hexadecimal digits of the matching native and Harbor trace digests.

| Task | Packets | Frames | Boss max HP | Trace |
| --- | ---: | ---: | ---: | --- |
| eater-of-worlds-i01 | 428 | 429 | 8040 | c523d5b448c7 |
| eye-of-cthulhu-i01 | 289 | 290 | 3360 | 8f42c126faad |
| hollow-vessel-i01 | 437 | 438 | 525 | af3958a2a25e |
| iron-bulwark-i01 | 422 | 423 | 355 | 36199b55cd62 |
| king-dedede-i01 | 373 | 374 | 10 | 04a31ab143a9 |
| king-slime-i01 | 289 | 290 | 2600 | 98d2b365881e |
| kracko-i01 | 402 | 403 | 9 | f0abaa3bd62a |
| lumen-moth-i01 | 370 | 371 | 505 | 33c7bf3b527d |
| needle-warden-i01 | 330 | 331 | 380 | 7de864bf15ac |
| needle-warden-i02 | 151 | 152 | 175 | 77e1fa759aba |
| needle-warden-i03 | 1114 | 1115 | 900 | 92cfb9f2dec7 |
| pale-vessel-i01 | 413 | 414 | 1250 | 239056caf164 |
| sickle-sisters-i01 | 403 | 404 | 240 | 985e25a203dc |
| skeletron-i01 | 386 | 387 | 4400 | 5716f4b9636a |
| whispy-woods-i01 | 293 | 294 | 22 | 881eaf4164c3 |

## Additional checks

- Ran `python ci_checks/check-games.py`, suite discovery, instruction previews, 116 common tests, 57 Harbor integration tests and 19 verifier tests. [Reproduction commands](README.md#checking-the-references) include the focused 428-packet test and the full suite.
- Checked actual mounts, limits, resource samples and network configuration. The controller can reach the simulator. It has no game data volume, Docker socket or shared verifier output. The separate verifier uses the no-network policy. All 15 trials reported resource samples and no limit violations.
- For both input types, a controlled clock tested 599.999, 600 and 600.001 seconds. Retries after a lost receipt did not advance twice. Stale and late inputs did not change the result. Injected engine errors invalidated the run. With a test-only step cap of 151, a win on the last packet earned 1.
- Each trial rejected nine altered records, including editing both terminal copies, changing an action, reward, state or request ID, deleting a step, reordering steps and removing the log. The verifier relies on the isolated simulator for the native trace. Earlier records without native HP fields require a rerun.
- The suite averages eight Hollow Knight, three Kirby and four Terraria scores within each title, then weights the titles equally. The complete set scored 1. A test with title means 1, 0.5 and 0 gave 0.5. Missing and invalid results prevented a complete score. Duplicate tasks and non-finite scores were rejected. There are no seats or tournament rounds in these single-player fights.
