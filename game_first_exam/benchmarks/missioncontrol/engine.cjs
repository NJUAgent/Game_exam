// Headless controller for a single native flight. The engine owns all physics and outcomes.
const readline = require("node:readline");
const load = require("./loader.cjs");
const {FlightSimulator} = load("@/engine/simulation/FlightSimulator");
const {getMissionById} = load("@/engine/data/missions");
const {ENGINES} = load("@/engine/data/engines");
const {buildPresetRocket} = load("@/engine/data/rocketPresets");
const {useBuilderStore} = load("@/stores/useBuilderStore");
const {calculateMissionResult} = load("@/engine/simulation/calculateMissionResult");
const mission = getMissionById(process.argv[2]);
if (!mission || !buildPresetRocket(mission)) throw Error("Preset missing");
const config = useBuilderStore.getState().getRocketConfig();
if (config.totalCost > mission.budget || config.payload.mass < (mission.requirements.minPayloadMass || 0)) {
  throw Error("Native preset no longer satisfies mission constraints");
}
const sim = new FlightSimulator(config, mission, ENGINES);
sim.start();

function report() {
  const state = sim.currentState;
  const orbit = sim.getCurrentOrbit();
  const result = sim.running ? null : calculateMissionResult(sim.getResult(), mission, config);
  const header = {
    mission: mission.id, stages: config.stages.length, payload: config.payload.mass,
    cost: config.totalCost, budget: mission.budget,
  };
  console.log(JSON.stringify({
    ...header, seconds: state.time, altitude: state.altitude,
    speed: Math.hypot(state.velocity.x, state.velocity.y),
    radial_speed: (state.velocity.x * state.position.x + state.velocity.y * state.position.y)
        / Math.hypot(state.position.x, state.position.y),
    fuel: state.fuel, mass: state.mass, stage: sim.activeStageIndex + 1,
    periapsis: orbit?.periapsis ?? null, apoapsis: orbit?.apoapsis ?? null,
    outcome: sim.currentOutcome || "flying",
    validating: sim.isValidating || sim.isCoasting,
    stars: result?.stars ?? null, game_score: result?.bestScore ?? null,
  }));
}
report();
readline.createInterface({input: process.stdin}).on("line", line => {
  const [pitch, throttle] = JSON.parse(line);
  sim.setPitchAngle(pitch);
  sim.setThrottle(throttle / 100);
  if (sim.isValidating || sim.isCoasting) {
    sim.setTimeScale(1000);
    sim.tick(0.8);
  } else {
    sim.setTimeScale(1);
    sim.tick(10);
  }
  report();
});
