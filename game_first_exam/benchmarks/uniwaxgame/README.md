# Uniwax

The [js13kGames 2026 release](https://play.js13kgames.com/uniwax/) supplies the islands, starting positions, movement, items, barriers, Shadow and end conditions. The build checks the original page against SHA-256 `af8fd0e1dcba1015b0a6196dc9f0b56b352d753670152f7e12d585cfa468a602`. After build the simulator runs offline.

Each exam starts with a choice of three cards before one island. The original game supplies the starter item, applies the selection and controls the Shadow. The goal is to win within the decision and time limits. Each of the eight islands contributes one eighth of the final mean.

## Campaign boundary

Each [task](../../tasks/uniwaxgame/README.md) enters the original card menu for its target island with a fresh in-memory save. This skips previous islands, the tutorial and persistent storage. Campaign selection, the 48-frame transition, island initialization, Shadow logic, item effects, B-key undo and the island outcome all run in the original JavaScript. There is no injected inventory. The starter on islands 4, 5, 6, 8, 9, 10, 11 and 12 is respectively 1, 5, 6, 13, 12, 14, 12 and 2. A seeded random stream selects the three offers.

Start on the native card screen just before this island. Your local save starts with no hearts or earlier purchases. Select one of the three offers with `pick1`, `pick2` or `pick3`. The game carries the card into the island alongside its starter. The ordinary one-heart charge applies only if a heart is available. The Exam stops at the island result. Stars and hearts do not add points.

- `q,r` moves to a free adjacent hex. Coordinates start at zero. The offsets are (1,0), (1,-1), (0,-1), (-1,0), (-1,1) and (0,1). Increasing q moves right and increasing r moves down-right.
- Use `iID,q,r` for a targeted item. Item 1 jumps two hexes in a straight line. Item 12 jumps one to three. Items 3 and 4 place a barrier, 5 removes an adjacent wall and 6 creates a sealing circle.
- Use `iID` for a tool that needs no target. Item 2 teleports, 8 attracts a gem, 9 copies the key, 13 grants a shield and 14 steals an item. Read the current `items` and `moves` after each action.
- `wait` yields a turn to the Shadow. After each ordinary turn the game resolves its response, which can change obstacles or steal a key.
- `undo` invokes the native B key. It rolls back the previous turn, the Shadow's response and any spent item. It cannot rewind time, the random stream, the card choice or a finished game.

Each action consumes one decision. A command unavailable in this phase leaves play unchanged. At the card screen read `offered` and `balance`. During play `moves` lists movement and item choices and any available undo. You can also wait. The board reports player, visible Shadow, key, seals, gems, hearts, barriers and possession of the key. Temporary barriers and circles carry remaining durations. Fog hides hex contents beyond distance three on islands 10–12. The Shadow stays hidden on island 11 and disappears beyond distance two on island 12. A null position can mean the object is hidden. The game pauses between decisions while the wall clock runs.

## Controller and checks

The coding agent uses the shared GameClient to select public commands. Coordinates replace clicking and the interface gives legal targets. Rendering is schematic. The Node adapter skips audio and idle animation delays, running pending callbacks before the next observation. There is no access to random state or saved purchases from another exam.

Build the test image and run the offline checks from the repository root.

```sh
docker build -t uniwax-test -f game_first_exam/tests/envs/uniwaxgame.Dockerfile .
docker run --rm --network none -v "$PWD:/repo:ro" uniwax-test bash game_first_exam/tests/run.sh uniwaxgame
```

The independent page runner uses real keyboard and mouse handlers with drawing and audio disabled. Checks cover all three offers per island, the starter, balance, item use, undo, board and Shadow positions, rewards, endings and recording length.
