// Headless equivalent of src/game/main.js's flight loop. Upstream owns the physics and outcomes.
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const [native, family, mode, tickLimit, replay, previewGrid, shot] = process.argv.slice(2);
const src = pathToFileURL(`${native}/src/`);
const { LEVELS, WORLD_BOUNDS } = await import(new URL("game/levels.js", src));
const { createProbe } = await import(new URL("core/body.js", src));
const { step } = await import(new URL("core/integrator.js", src));
const { predict } = await import(new URL("core/trajectory.js", src));
const { distance } = await import(new URL("core/vector.js", src));
const { resolveShotOutcome } = await import(new URL("core/outcome.js", src));
const { id, par, probeStart, goal, planets } = LEVELS.find(level => level.id === family);
const dt = (1 / 60) / 6;
const layout = { id, par, probeStart, goal, planets, bounds: WORLD_BOUNDS,
  probe_radius: createProbe({}).radius, dt };

if (mode === "layout") {
  console.log(JSON.stringify({
    ...layout,
    planets: planets.map(({ position, radius }) => ({ position, radius })),
  }));
} else if (mode === "preview") {
  const velocity = JSON.parse(readFileSync(0, "utf8"));
  const path = predict(createProbe({ position: probeStart, velocity }), planets,
    { dt, steps: 400, bounds: WORLD_BOUNDS });
  const grid = Number(previewGrid);
  const quantize = value => Math.round(value / grid) * grid;
  console.log(JSON.stringify(path.flatMap(({ x, y }, tick) =>
    tick % 30 === 0 || tick === path.length - 1
      ? [{ tick, x: quantize(x), y: quantize(y) }]
      : []
  )));
} else if (mode === "launch") {
  const velocity = JSON.parse(readFileSync(0, "utf8"));
  let probe = createProbe({ position: probeStart, velocity });
  const positions = [probe.position];
  const trajectory = [{ tick: 0, ...probe.position }];
  let closestDistance = distance(probe.position, goal.position);
  let status = null;
  let ticks = 0;
  while (!status && ticks < Number(tickLimit)) {
    probe = step(probe, planets, dt);
    ticks += 1;
    if (replay) positions.push(probe.position);
    status = resolveShotOutcome(probe, goal, planets, WORLD_BOUNDS);
    closestDistance = Math.min(closestDistance, distance(probe.position, goal.position));
    if (ticks % 30 === 0 || status || ticks === Number(tickLimit)) {
      trajectory.push({ tick: ticks, ...probe.position });
    }
  }
  const result = { status: status ?? "Flight limit", shots: Number(shot), flight_ticks: ticks,
    closest_distance: closestDistance };
  if (replay) {
    const renderer = ["starfield.js", "effects.js", "renderer.js"].map(file =>
      readFileSync(new URL(`game/${file}`, src), "utf8")
        .replace(/^import .*;\n/gm, "").replace(/^export /gm, "")
    ).join("\n");
    const html = readFileSync(new URL("replay.html", import.meta.url), "utf8")
      .replace("<!-- NATIVE_LICENSE -->", () => `<!--\n${readFileSync(`${native}/LICENSE`, "utf8")}-->`)
      .replace("/* NATIVE_RENDERER */", () => renderer)
      .replace("/* FLIGHT_DATA */", () => JSON.stringify({ layout, positions, result }));
    writeFileSync(replay, html);
  }
  console.log(JSON.stringify({ ...result, trajectory }));
} else {
  throw new Error(`Unknown flight command: ${mode}`);
}
