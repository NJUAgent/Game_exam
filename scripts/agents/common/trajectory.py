"""Convert the controller's append-only log to Harbor ATIF after collection."""
from pathlib import Path
from typing import Annotated, Literal

from harbor.models.agent.context import AgentContext
from harbor.models.trajectories import Agent, ContentPart, FinalMetrics, ImageSource, Metrics, Step, Trajectory
from harbor.utils.path_safety import open_regular_no_follow, write_text_no_follow
from harbor.utils.trajectory_utils import compute_model_usage, format_trajectory_json
from pydantic import BaseModel, Field, TypeAdapter


class Start(BaseModel):
    event: Literal["start"]
    instruction: str
    model_name: str
    input_mode: Literal["text", "image"]
    profile: str
    source_profile: str | None = None
    controller_sha256: str
    timeout: float | None = None
    max_tokens: int | None = None
    max_decisions: int | None = None


class Decision(BaseModel):
    event: Literal["decision"]
    step: int
    request_id: str
    prompt: str
    image: Annotated[str, Field(pattern=r"^screens/[0-9]{6}\.png$")] | None
    latency_ms: float = Field(ge=0, allow_inf_nan=False)
    action: str | None
    text: str
    model: str
    finish_reason: str
    input_tokens: int | None = Field(ge=0)
    output_tokens: int | None = Field(ge=0)
    cache_tokens: int | None = Field(ge=0)

    def message(self):
        if self.image is None:
            return self.prompt
        # Store the relative reference only. No host file reads from event content.
        return [ContentPart(type="text", text=self.prompt),
                ContentPart(type="image", source=ImageSource(media_type="image/png", path=self.image))]


class Accepted(BaseModel):
    event: Literal["accepted"]
    step: int
    request_id: str
    done: bool


class Rejected(BaseModel):
    event: Literal["rejected"]
    step: int
    request_id: str
    reason: str
    match: int | None = None
    turn: int | None = None


class End(BaseModel):
    event: Literal["end"]
    reason: str
    step: int


_EVENT = TypeAdapter(Annotated[Decision | Accepted | Rejected | End, Field(discriminator="event")])
_MAX_LOG = 16 * 1024 * 1024
_MAX_LINE = 256 * 1024


def _total(calls, field):
    counts = [getattr(call, field) for call in calls]
    return sum(counts) if counts and None not in counts else None


def _record_stop(context, log_key, summary):
    # Preserve the controller's ATIF details. Only these optional fields cross into game reports.
    context.metadata = {**(context.metadata or {}), log_key: summary,
                        "agent_stop_reason": summary["reason"],
                        "model_finish_reason": summary.get("model_finish_reason"),
                        "trajectory_complete": summary["trajectory_complete"]}


def estimate_flash_usd(usage: AgentContext) -> dict | None:
    """Price completed calls at both published rates. Never overwrite billed cost."""
    total, cached, output = usage.n_input_tokens, usage.n_cache_tokens, usage.n_output_tokens
    if None in (total, cached, output) or not 0 <= cached <= total or output < 0:
        return None
    # USD per million tokens. Pinned list prices, not an inference about peak hours.
    peak = ((total - cached) * 0.30 + cached * 0.006 + output * 1.20) / 1_000_000
    return {"off_peak": round(peak / 2, 10), "peak": round(peak, 10),
            "as_of": "2026-12-25", "source": "https://api-docs.deepseek.com/quick_start/pricing/"}


def populate(logs_dir: Path, context: AgentContext, version: str, *,
             agent_name: str, log_key: str, max_log: int = _MAX_LOG, max_line: int = _MAX_LINE) -> None:
    """Only count confirmed submissions. A killed writer may leave an incomplete tail."""
    summary = None
    try:
        with open_regular_no_follow(logs_dir / f"{log_key}.jsonl") as log:
            start = Start.model_validate_json(log.readline(max_line), strict=True)
            steps = [Step(step_id=1, source="system", message=start.instruction)]
            calls = {}
            summary = start.model_dump(exclude={"event", "instruction"}, exclude_none=True)
            summary.update(reason="interrupted", accepted_actions=0, trajectory_complete=False)
            while (line := log.readline(max_line)):
                if log.tell() > max_log:
                    summary["reason"] = "log_limit"
                    break
                event = _EVENT.validate_json(line, strict=True)
                if isinstance(event, End):
                    if not event.reason or event.step != summary["accepted_actions"] or log.read(1):
                        raise ValueError
                    summary.update(reason=event.reason, step=event.step, trajectory_complete=True)
                    break
                if isinstance(event, Rejected):
                    call = calls.get(event.request_id)
                    if not call or call.step != event.step or steps[-1].extra["request_id"] != event.request_id:
                        raise ValueError
                    steps[-1].extra.update(rejection=event.reason, match=event.match, turn=event.turn)
                    continue
                if isinstance(event, Accepted):
                    call = calls.get(event.request_id)
                    if not call or call.step + 1 != event.step or not call.action:
                        raise ValueError
                    extra = steps[-1].extra
                    if extra["request_id"] != event.request_id or extra["accepted"]:
                        raise ValueError
                    extra.update(accepted=True, next_step=event.step, done=event.done)
                    summary["accepted_actions"] += 1
                    continue
                if (event.step != summary["accepted_actions"] or event.request_id in calls
                        or (event.image is None) != (start.input_mode == "text")):
                    raise ValueError
                calls[event.request_id] = event
                summary["model_finish_reason"] = event.finish_reason
                steps.append(Step(step_id=len(steps) + 1, source="user", message=event.message()))
                metrics = Metrics(prompt_tokens=event.input_tokens, completion_tokens=event.output_tokens,
                                  cached_tokens=event.cache_tokens)
                extra = event.model_dump(include={"step", "request_id", "action", "latency_ms", "finish_reason"})
                steps.append(Step(step_id=len(steps) + 1, source="agent", model_name=event.model,
                                  message=event.text, llm_call_count=1, metrics=metrics,
                                  extra=dict(extra, accepted=False)))
    except (OSError, ValueError):
        if summary is None:
            _record_stop(context, log_key, dict(reason="missing_or_invalid_log", trajectory_complete=False))
            return
        summary["reason"] = "invalid_or_truncated_log"

    summary.update(model_calls=len(calls), latency_ms=sum(c.latency_ms for c in calls.values()))
    context.n_input_tokens = _total(calls.values(), "input_tokens")
    context.n_output_tokens = _total(calls.values(), "output_tokens")
    context.n_cache_tokens = _total(calls.values(), "cache_tokens")
    if start.model_name == "deepseek/deepseek-flash":
        summary["estimated_usd"] = estimate_flash_usd(context)
    _record_stop(context, log_key, summary)
    final = FinalMetrics(total_prompt_tokens=context.n_input_tokens, total_completion_tokens=context.n_output_tokens,
                         total_cached_tokens=context.n_cache_tokens, total_steps=len(steps))
    trajectory = Trajectory(session_id=logs_dir.parent.name, steps=steps, final_metrics=final, extra=summary,
                            agent=Agent(name=agent_name, version=version, model_name=start.model_name))
    context.model_usage = compute_model_usage(trajectory) or None
    write_text_no_follow(logs_dir / "trajectory.json", format_trajectory_json(trajectory.to_json_dict()))
