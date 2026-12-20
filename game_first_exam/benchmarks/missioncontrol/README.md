# Mission Control

This flight benchmark uses a separately supplied, trusted local installation of
[Mission Control at b0f2bb0](https://github.com/inkorange/mission-control/tree/b0f2bb005db1f6c0bbb2cd6f3e7655a32abb3865).
No game source, assets or stored game builds are distributed. No public redistribution
license was identified. Run only with authorized access to the original. Point
`RCB_MISSIONCONTROL_SRC` at the installation root. The simulator mounts it at
`/opt/game` read-only. Game code must remain outside the Docker build context.

## Dynamics and observation

The Node.js loader checks each upstream module before in-memory TypeScript
compilation, preserving the application's path aliases. Dependencies are verified
against the upstream npm lockfile and installed only at build time. The original
builder creates the preset rocket for the selected mission. Every action sets
pitch and throttle on the native FlightSimulator. The benchmark advances ten seconds
at normal speed, or 0.8 seconds at native 1000x warp during a validation coast.
The original clock, integrator, staging, cutoff and termination decide the outcome.

These exams focus on flight control. Assembly and autopilot menus are absent.
The client sees numeric flight instruments, available orbit estimates and score
windows. The replay charts altitude and speed at control boundaries. Native
stars and score remain visible as separate feedback. Mission Control can end a
flight at transfer confirmation or a speed threshold. A successful transfer
does not establish a completed landing or durable orbit.

## Exams

The [task list](../../tasks/missioncontrol/README.md) specifies ten independent
missions and the benchmark's acceptance windows. First Light is binary.
On each later flight, crossing 100 km at an observed control boundary earns
0.1. Native mission_complete with zero, one or two accepted measurements gives
0.3, 0.6 or 1 respectively, replacing the altitude score. Orbital values are
Earth-relative. The four transfer flights to the Moon and Mars include a current
stage fuel reserve. All ten scores have equal weight.

## Validation

Use Node.js 18 or later. Install Python requirements and run
`python dependencies.py` in a separate directory using the script's absolute
path. Add the resulting node_modules directory to NODE_PATH.
Run `bash game_first_exam/tests/run.sh missioncontrol` at the repository root.
Mount the external installation read-only at `/opt/game` for containerized
native tests. Run `bash game_first_exam/tests/benchmarks/missioncontrol/verify_harbor.command`
with Docker and Harbor for ten references and one losing control. Public CI can
list the tasks without an installed game.
