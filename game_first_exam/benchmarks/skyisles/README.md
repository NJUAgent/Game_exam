# Sky Isles

These [five exams](../../tasks/skyisles/README.md) use Stanislav Sorokin’s [Sky Isles](https://github.com/stas4000/sky-isles/tree/efdc8a8bc1b76a36222a22f5a211fee859fc84f7) under the [MIT license](UPSTREAM-LICENSE). All start at the same home spawn (0, 0.5, 3.5), with zero chimes lit and no initial motion. Thirty idle title-screen ticks settle the player onto the grass.

Each run covers the whole game. Earn up to 20% for distinct outer islands visited, scaled linearly up to the target. An island counts when standing on it at a decision boundary. Home, bonus and bridges do not count. Earn 10% for each note in the longest correct prefix of the mural, up to 50%. Playing the wrong note resets the current sequence but preserves the best prefix. Respawns are allowed. Crossing the open portal ends the run and awards 30%. A cutoff keeps earned points. The suite averages the five scores equally.

The reference route is shared across the five progressively tighter challenges. It visits seven outer islands, plays all five notes and reaches the bonus island in 464 decisions through the public controls. No extra abilities, shortcuts or initial notes are granted.

## Engine and fidelity

`native.mjs` combines the original movement, RNG and chime puzzle modules with headless extracts from the player, islands, bridges, chimes, portal and main modules. Each source section is marked. The player uses the original Three.js raycasts, changing plank transforms, pad cooldowns, coyote time, double jumps, air control, glide, respawn and portal travel. The headless build removes character drawing, sound, camera animation and decorative geometry, retains decorative RNG draws for bridge generation, and labels support surfaces. Collision geometry and launch strengths are unchanged.

`engine.mjs` replaces variable render timing with a fixed 60 Hz clock. It refreshes the mesh transforms previously updated by rendering. One decision holds one of 16 compass headings or no steering for six ticks. Pressing jump applies one edge, holding it allows gliding, and interaction follows the keyboard proximity rule. It omits touch taps and camera control. Each exam tests ground contact at the end of a decision. Portal proximity is evaluated on every tick. The native scene generator uses the original fixed seed 20260718 for all instances. The suite seed identifies the frozen benchmark configuration.

Agents receive symbolic coordinates and map landmarks in place of the WebGL view. The observation includes the mural order visible on the starting island. Serialized coordinates use eight decimals. Live motion uses full precision. The replay is a schematic view of the live state, with one frame per decision plus startup. The trusted verifier checks contact distances, note sequence, portal entry, destination, timing and graded performance from sealed evidence. It does not re-simulate the whole trajectory.

## Local dependencies

Use Node.js 18 or later and the packages in `requirements.txt`. From the benchmark directory run the following to install the original Three.js 0.179.1 core and license outside the checkout. The installer verifies the SHA-512 recorded in the upstream npm lockfile. An optional second argument selects an already downloaded package archive.

```sh
python install_three.py "$HOME/.cache/skyisles"
export SKYISLES_THREE="$HOME/.cache/skyisles/three.core.mjs"
```

Docker runs the installer at build time and loads the module from `/srv`. Gameplay requires no online service.

## Standard evaluation

Each of the [five exams](../../tasks/skyisles/README.md) starts independently with seed 42. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/skyisles/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all five wins, a losing control and recordings without a model call.
