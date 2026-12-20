# Mission Control

First Light scores 1 on mission_complete and 0 otherwise. On other flights an observed altitude of 100 km earns 0.1. A native mission_complete replaces this score with 0.3, 0.6 or 1 for matching zero, one or both final telemetry windows. Average all 10 tasks and multiply by 100. [Engine and interface notes](../../benchmarks/missioncontrol/README.md)

| # | Mission | Objective | Seed | Moves | Seconds | Oracle moves |
|---|---|---|---:|---:|---:|---:|
| 1 | [firstlight](missioncontrol-firstlight-i01-standard/instruction.md) | Pass 100 km altitude and receive mission_complete on the native suborbital flight. | 0 | 25 | 160 | 10 |
| 2 | [horizon](missioncontrol-horizon-i01-standard/instruction.md) | Reach the native orbital speed objective with a final altitude of 160–300 km and speed of 7,550–8,050 m/s. | 0 | 64 | 150 | 39 |
| 3 | [carrier](missioncontrol-carrier-i01-standard/instruction.md) | Carry 500 kg on the preset flight. Finish at a periapsis of 145–300 km and an apoapsis of 3,000–5,500 km. | 0 | 62 | 135 | 41 |
| 4 | [apex](missioncontrol-apex-i01-standard/instruction.md) | Carry 300 kg on a high orbit flight. Finish at a periapsis of 150–270 km and an apoapsis of 700–2,500 km. | 0 | 60 | 125 | 42 |
| 5 | [bridge](missioncontrol-bridge-i01-standard/instruction.md) | Complete the transfer with a final periapsis of 150–400 km and an apoapsis of 32,000–44,000 km. | 0 | 62 | 120 | 47 |
| 6 | [sentinel](missioncontrol-sentinel-i01-standard/instruction.md) | Transfer the 200 kg satellite with a final periapsis of 210–280 km and an apoapsis of 34,000–39,000 km. | 0 | 60 | 115 | 47 |
| 7 | [artemis](missioncontrol-artemis-i01-standard/instruction.md) | Confirm a lunar transfer with a final Earth periapsis of 200–500 km and at least 6,300 kg of current-stage fuel. | 0 | 86 | 110 | 69 |
| 8 | [eagle](missioncontrol-eagle-i01-standard/instruction.md) | Send 200 kg on the lunar transfer. Finish with an Earth periapsis of 100–250 km and at least 8,200 kg of current-stage fuel. | 0 | 84 | 105 | 71 |
| 9 | [ares](missioncontrol-ares-i01-standard/instruction.md) | Confirm a Mars transfer with a final Earth periapsis of 160–230 km and at least 3,300 kg of current-stage fuel. | 0 | 65 | 100 | 50 |
| 10 | [pathfinder](missioncontrol-pathfinder-i01-standard/instruction.md) | Confirm a Mars transfer with a final Earth periapsis of 170–240 km and at least 10,000 kg of current-stage fuel. | 0 | 67 | 95 | 56 |
