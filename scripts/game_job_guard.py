"""Tie a final local Harbor job to the exact game selection staged by this CLI."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

PLUGIN = "game_job_guard:GameJobGuard"


@dataclass
class GameJob:
    tasks: dict[Path, str | None]
    job_dir: Path | None = None
    finished: bool = False


# Harbor 0.31 invokes local job plugins in asyncio.run, preserving this context.
# Keep a large suite out of argv, the environment and the user-editable config.
_active: ContextVar[GameJob | None] = ContextVar("game_job", default=None)


@contextmanager
def expect_tasks(paths):
    """Accept prepared suite rows ({path, source}) or staged paths from -p."""
    tasks = {}
    for row in paths:
        path, source = (row["path"], row.get("source")) if isinstance(row, dict) else (row, None)
        key = Path(path).absolute()
        if key in tasks:
            raise ValueError("Duplicate prepared Game Exam task")
        tasks[key] = source
    if not tasks:
        raise ValueError("No prepared Game Exam tasks")
    state = GameJob(tasks)
    token = _active.set(state)
    try:
        yield state
    finally:
        _active.reset(token)


class GameJobGuard:
    async def on_job_start(self, job):
        from harbor.environments.docker.docker import DockerEnvironment
        from harbor.environments.factory import EnvironmentFactory

        state = _active.get()
        if state is None or state.job_dir is not None:
            raise ValueError("Missing or already used Game Exam selection")
        config = job.config
        env = config.environment
        if EnvironmentFactory.get_environment_class(env.type, env.import_path) is DockerEnvironment:
            raise ValueError("Selected Docker tasks require the Game Exam Docker environment")
        if config.datasets or config.source_jobs or len(config.tasks) != len(state.tasks):
            raise ValueError("Harbor task set differs from the staged Game Exam selection")
        seen = set()
        for entry in config.tasks:
            if entry.path is None or entry.name is not None or entry.git_url is not None:
                raise ValueError("Game Exam requires local staged tasks")
            path = Path(entry.path).absolute()
            if path in seen or path not in state.tasks or state.tasks[path] != entry.source:
                raise ValueError("Harbor task path or source differs from the staged Game Exam selection")
            seen.add(path)
        state.job_dir = Path(job.job_dir).absolute()
        self._state = state

    async def on_job_end(self, job_result):
        self._state.finished = True
