# PokeRL assets: bundled save state + local ROM

The frozen PyBoy 2.6.1 save state is bundled with this task (tracked by git):

- `sequence4_pallet_town/PokemonRed.gb.state` — Pallet Town outside Professor Oak's
  laboratory after obtaining the starter (Charmander) and defeating the first rival
  (map 0, position (12, 12), party 1, not in battle).

You only need to supply the legally obtained Pokemon Red Version (Game Boy, USA/EU,
SGB Enhanced, English) ROM `PokemonRed.gb` (1,048,576 bytes, SHA-256
`5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`; MD5
`3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`,
CRC32 `9f7fdd53`) at:

- `sequence4_pallet_town/PokemonRed.gb`

The sim Dockerfile copies this `roms/` directory to `/srv/pokerl/roms`; the adapter verifies
ROM size/SHA-256 and the save-state presence and fails closed if either is missing or wrong.
The ROM and PyBoy `.ram` runtime files are ignored by git; the bundled `.gb.state` file is
committed and should not be replaced.
