# Chess v0.2 development suite

One benchmark, seven candidate exams. Version 0.2.1 binds all seven to the coding Agent type on Harbor 0.31.0 because they use programmatic GameClient observations and action IDs. Each exam runs one native PettingZoo Chess game as White through the supplied GameClient. Standard starts from the initial board. The other six cross two fixed eight-ply openings with three Black opponents.

| Exam | Opening | Opponent | Purpose |
|---|---|---|---|
| [Standard](chess-v02-standard-start-standard/) | Initial board | H, seeded legal moves | Standalone baseline |
| [Italian Easy](chess-v02-italian-h-standard/) | Italian | H, seeded legal moves | Basic completion |
| [Italian Medium](chess-v02-italian-s-standard/) | Italian | S, 2,000-node bounded search | Model separation |
| [Italian Hard](chess-v02-italian-s2-512-standard/) | Italian | S2-512, Stockfish 17.1 | Stronger-model challenge |
| [French Easy](chess-v02-french-h-standard/) | French | H, seeded legal moves | Basic completion |
| [French Medium](chess-v02-french-s-standard/) | French | S, 2,000-node bounded search | Model separation |
| [French Hard](chess-v02-french-s2-512-standard/) | French | S2-512, Stockfish 17.1 | Stronger-model challenge |

**Input and output.** Read board ASCII, FEN, move history and the legal action-ID-to-UCI mapping with `GameClient.observe()`. Submit a string action ID via `GameClient.step()` with the observed step. Save the self-authored controller under `/app/output`. For reviewing the public interface, a minimal diagnostic can observe, select one legal ID, submit it and read the returned snapshot. The [controller calibration](../../../docs/chess-v02/controller-calibration.json) uses a separate offline reference with elevated engine access.

**Scoring and retry.** White win = 100, native draw = 50, loss, native illegal move or unfinished game = 0. Evidence and environment faults have no comparable score. Each trial permits one game, 600 seconds, 128 White decisions and zero resets. Re-observe after a stale or lost response. Transport-level replay of the same request ID does not create a second move.

**Resources and time.** Agent and simulator each have 1 CPU and 1 GiB RAM. The agent has 2 GiB writable storage, a 256 PID limit and no GPU. The simulator rejects new moves at the monitor's 600-second deadline; the offline verifier checks admitted actions and independently replays the native trajectory. The native cutoff anchor and cancellation must still be checked against the local model-launch protocol. The 80-Responses cap belongs to the development calibration protocol. Official provider-call enforcement is a separate admission item.

**Trust and source distribution.** The agent image exposes the public bridge and no chess engine. Hard alone obtains the pinned AVX2 Stockfish 17.1 archive for the simulator and offline verifier. Each Black choice requests 512 UCI nodes on one thread; the trace distinguishes requested and actual nodes. The Docker recipes verify the archive and executable SHA-256 and include the upstream GPL notice. Any distribution of a built image should provide the corresponding source, build materials and license for the pinned binary, including the network weights required to reproduce it. The official release and exact source revision are linked here. [Stockfish 17.1](https://github.com/official-stockfish/Stockfish/releases/tag/sf_17.1) · [Corresponding source revision](https://github.com/official-stockfish/Stockfish/tree/03e27488f3d21d8ff4dbf3065603afa21dbd0ef3) · [PettingZoo revision](https://github.com/Farama-Foundation/PettingZoo/tree/7221e4b15873a8b16555fda038a77a6ae595e88d) · [python-chess](https://github.com/niklasf/python-chess)

**Computer Use candidate.** The turn-based board and discrete moves suit visual observation and GUI actions. A future implementation can reuse the native game, opponents, score and replay. The current Coding Agent uses GameClient. Computer Use integration and testing are pending framework support. Evaluate the two observation modes separately.

**Review status.** Development candidate. Formal Harbor G5/C1 remains **No-Go**. The historical Standard and Research instances remain in their own suites, with refreshed task versions for the new runtime. The [reproduction instructions and evidence](../../../docs/chess-v02/RESEARCH_CN.md) include the [demo](../../../docs/chess-v02/chess-v02-demo.mp4). The video previews the Standard start and replays six existing offline reference games.

## Replay and aggregation

The setup count for research openings is eight half-moves and zero White decisions. The independent verifier applies those moves in PettingZoo before replaying the sealed trace. The standard-start verifier replays from an empty move history. Both paths check the trace digest and length, action counts, final FEN, native flags and result. The v0.2 verifier also checks admissions against its monitor deadline.

One game is ordered by match points. Draws tie at 50. Loss, native illegal action and unfinished play tie at 0 and retain their distinct native outcomes. Evidence and environment failures are excluded from comparable scores. The family macro first averages valid games inside each family, then weights each family equally. The v0.2 suite has four families, with one standard-start game and two openings in each of H, S and S2-512. Missing or invalid games suppress the complete-suite score, and the report labels the observed subtotal separately.

The PR's French H example is a 14-decision win. With the same sealed trace, the baseline verifier rejected its first turn and the repaired verifier returned 100. A separately generated French H threefold draw after 104 decisions is a regression case and grades 50. Its in-container comparison used a controlled admission clock. The reported 32-decision reviewer trajectory remains unavailable.

The bridge and Codex launcher are Chess-specific because Codex tools run with networking disabled. The bridge relays the existing public GameClient calls. The launcher enforces the named permission profile and checks it before passing model credentials to the native CLI. Game Exam uses Harbor's shared Docker phase and verifier interfaces. The local Harbor Oracle run stopped before trial startup when Docker Desktop's WSL2 kernel failed the native egress capability probe. On a separate Linux server, Harbor 0.31.0 ran the Standard Oracle to a native White win in 26 decisions. The independent verifier returned 100 and runtime image capture was complete. GameRecords reported `audit_incomplete` because resource enforcement was disabled in the monitor despite collection of three samples. An enforcement-enabled rerun is pending. Real Codex agent testing is outside this review round.
