import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { createHash } from "node:crypto";
import { runSession, summarizeSession, telemetryCsv, Track, type DriverRuntime } from "@bench/sim";
import { BudgetError, DriverLoadError, loadQuickJS, SandboxedDriver } from "@bench/sandbox";

/** Stand-in for a driver whose module failed to load: its init throws, so the car is an ECU failure. */
class FailedDriver implements DriverRuntime {
  readonly usage = { init: 0, stepMax: 0, stepTotal: 0, steps: 0 };
  readonly logs: string[] = [];
  readonly logsDropped = 0;
  readonly budgets = { init: 0, step: 0 };
  constructor(readonly message: string) {}
  init(): void {
    throw new Error(this.message);
  }
  step(): unknown {
    return null;
  }
  dispose(): void {}
}

async function main() {
  const [operation, trackId, seedText, output] = process.argv.slice(2);
  const source = readFileSync(0, "utf8");
  const driverHash = createHash("sha256").update(source).digest("hex");
  const track = Track.fromFile(JSON.parse(readFileSync(join("tracks", trackId + ".json"), "utf8")));
  const car = JSON.parse(readFileSync("native/car.json", "utf8"));
  const seed = Number(seedText);
  await loadQuickJS();
  let runtime;
  try {
    runtime = await SandboxedDriver.create(source, { seed, logging: operation !== "official" });
  } catch (error) {
    if (!(error instanceof DriverLoadError || error instanceof BudgetError)) throw error;
    runtime = new FailedDriver(String(error));
  }
  const cfg = operation === "validate" ? { seed, timeLimit: 10 } :
    operation === "practice" ? { seed, recordTelemetry: true } : { seed };
  const session = runSession(track, car, [{ id: "driver", name: "driver", driverHash, runtime }], cfg);
  const result = session.results.classification[0];
  if (operation === "official") {
    writeFileSync(join(output, trackId + ".json.gz"), gzipSync(JSON.stringify(session.replay)));
  }
  const run = session.runs[0];
  const response = {
    ...session.results,
    summary: summarizeSession(session.results, session.runs),
    ...(operation === "official" ? {} : {
      logs: runtime.logs, usage: runtime.usage,
      ...(run.telemetry ? { telemetry: telemetryCsv(run.telemetry) } : {}),
      ok: result.strikes === 0 && (result.status === "FINISHED" || result.status === "TIME UP")
    })
  };
  process.stdout.write(JSON.stringify(response));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
