# PokeRL legal assets (not redistributed)

Place a legally obtained copy of Pokemon Red Version (Game Boy, USA/EU, SGB Enhanced, English)
here before building the sim image:

- `sequence1_house_exit/PokemonRed.gb` + `sequence1_house_exit/PokemonRed.gb.state`
  (bedroom start after intro/name selection, before obtaining a starter; used by
  house-exit, story-run and starter-sweep)
- `sequence3_battle/PokemonRed.gb` + `sequence3_battle/PokemonRed.gb.state`
  (in-battle first rival battle, battle_type 2; used by rival-battle)

The ROM must be `PokemonRed.gb`, 1,048,576 bytes, SHA-256
`5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`
(MD5 `3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`,
CRC32 `9f7fdd53`). Save states are PyBoy 2.6.1 `<rom>.gb.state` files generated with the
upstream `scripts/create_sequence_savestate.py 1` / `3` (interactive SDL2; Ctrl+C saves beside
the ROM); `sequence2_exploration` is not needed after the exam redesign. Do not substitute
public save states without verifying ROM/PyBoy version compatibility, task state alignment and
their license.

The sim Dockerfile copies this `roms/` directory to `/srv/pokerl/roms`; the adapter verifies
the ROM size/SHA-256 and save-state presence and fails closed otherwise. ROM and state files
are ignored by git.
