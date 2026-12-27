# Orbit Wars

Uses the Kaggle interpreter and core from commit `5a4a7282b5d49fca7eb72efac00aa3781ec780ec`. The installer verifies each source file at image build time. The duel has two seats and the arena has four.

The first nine exams use starter opponents and run for up to 180 simultaneous decisions each. The oracle estimates the cost of a planet from distance, garrison and production.

## Additional scenarios

- **rush** — Finish first outright against three native starter bots and own at least 15 non-comet planets at the end of this 60-turn match.
- **orbit** — Finish first outright against three native starter bots. At the end, your rotating planets must produce at least 40 ships per turn in total. Exclude comets. A planet rotates when its distance from (50,50) plus its radius is strictly below 50.
- **dominance** — Finish first outright against three native starter bots. At match end own at least 34 non-comet planets and at least 5200 ships in total, counting all owned planet garrisons and fleets in flight.

## Campaigns

You are seat 0. Finish first outright against all three native starter bots and satisfy every line below. First place uses all your ships on planets and in flight. Meeting both conditions scores 1. Any missed condition scores 0.

The requirements apply after **every turn** of each inclusive interval, including its first and last turns. All numbers are minimums except the turn numbers and planet IDs. If the match ends early, the terminal state is used for all remaining checks.

- hold lists the planet IDs you must own continuously.
- territory counts your non-comet planets. quadrant requires at least that many of your non-comet planets in **each** of the four quadrants after their movement. Divide the map at x=50 and y=50, with boundary points assigned to the x>=50 and y>=50 halves respectively.
- production is the sum of production on your rotating non-comet planets. reserve counts only the ships stationed on those planets. A planet rotates when its distance from (50,50) plus radius is strictly below 50.
- ships counts all of your ships, including those on comets and in flight.

Read game.spec()["campaign"] for the same machine-readable intervals. The campaign_progress observation is a list in the same order. Each entry is null until checked and then shows the minimums reached so far, with hold giving the continuously owned required IDs.

## Fixed series

Each match uses a fresh map. A sole first place by total ships on planets and in flight earns one win. Ties, defeats and unplayed matches earn none. The primary score is wins divided by the number of scheduled matches. The binary success flag requires winning every match.

Read game.spec()["series"] for map seeds, opening ship counts, opponent styles and the per-match turn cap. Each side starts on one planet. Only the opening stock differs from the native setup. A match ends at the turn cap or once at most one side survives. The next match then starts automatically inside the same session and time budget. In the observation, match_number starts at 1, step is the current map's turn, and completed_matches lists the results. Clear any map-specific plans at a change of match_number. For expected_step always use the outer state["step"], which counts all decisions across matches.

All bots plan independently from the same public board before a turn. Starter is the native starter bot. Navigator favors high production. Vanguard gives priority to vulnerable rivals. Sentinel holds a local reserve. The three custom strategies use fleet size to estimate travel time, predict orbital motion, avoid the sun and account for visible incoming fleets. Each tracks its own recent orders until their estimated arrival and clears this memory between matches.

Frontier is a two-map warm-up. Economy and Duress use three duel maps. Scramble and Encircled move to three four-player matches. Outnumbered and Gauntlet require four four-player matches. Every exam keeps the 600-second limit.

The opening fingerprint rounds the planet coordinates of the six advanced series to ten decimal places to tolerate platform math differences. The native board, public observations, match decisions and scoring retain their original precision.

## Interface

You are seat 0. Planets are [id,owner,x,y,radius,ships,production] on a 100 by 100 map, neutral owner -1. Owned planets produce ships. Fleets travel in straight lines. Avoid the central sun, lead moving planets and outnumber defenders. Send a JSON array of [source id,angle in radians from +x,number of ships] orders. Positive y points down. [] waits.

The standard agent writes code against GameClient. Only structured observations are public. The game advances on requests and has no reset. The video is spectator evidence.

## Evaluation

The verifier checks the nine original single matches as binary wins. For the other seven exams it reconstructs the native outcome of every completed match from the final ship totals. The primary metric win gives the fraction of scheduled matches won. Report two separate family means. The orbitwars suite contains the nine single games with native openings. The orbitwars-handicap suite contains seven series with adjusted garrisons. Do not pool those scores. Ties and unplayed matches earn zero. Each series receives one vote regardless of its match count. [Scenarios and replays](../../tasks/orbitwars/README.md) cover all fixed openings. Reference runs check reproducibility. They do not estimate generalization or model strength.

From the repository root, run `harbor run --game-suite orbitwars --standard --list` and `harbor run --game-suite orbitwars-handicap --standard --list` for discovery. Run `bash game_first_exam/tests/benchmarks/orbitwars/verify_harbor.command` for all oracles and a losing control. No model key is needed.
