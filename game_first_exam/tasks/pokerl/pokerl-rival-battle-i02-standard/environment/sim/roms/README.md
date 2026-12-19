# PokeRL assets: bundled save states + local ROM

The frozen PyBoy 2.6.1 save states are bundled with this task (tracked by git):

- `sequence1_house_exit/PokemonRed.gb.state` — bedroom start after intro/name selection,
  before obtaining a starter (map 38, position (3, 6), party 0, not in battle; used by
  house-exit, story-run and starter-sweep).
- `sequence3_battle/PokemonRed.gb.state` — in-battle first rival battle (map 40,
  `battle_type == 2`, party 1 Charmander `0xB0`; used by rival-battle).

You only need to supply the legally obtained Pokemon Red Version (Game Boy, USA/EU,
SGB Enhanced, English) ROM `PokemonRed.gb` (1,048,576 bytes, SHA-256
`5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`; MD5
`3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`,
CRC32 `9f7fdd53`). Place the same ROM at the path used by this task's `tests/instance.json`:

- house-exit, story-run, starter-sweep: `sequence1_house_exit/PokemonRed.gb`
- rival-battle: `sequence3_battle/PokemonRed.gb`

Copying the same `PokemonRed.gb` into both sequence directories also works. The sim
Dockerfile copies this `roms/` directory to `/srv/pokerl/roms`; the adapter verifies ROM
size/SHA-256 and the save-state presence and fails closed if either is missing or wrong.
The ROM and PyBoy `.ram` runtime files are ignored by git; the bundled `.gb.state` files are
committed and should not be replaced.
