"""One text or vision Chat Completions request from the restricted main container."""
import http.client
import json
import math
import os


class ModelError(RuntimeError):
    """Safe to include in the agent's event log. Never include request or response bodies."""


class ModelTimeout(ModelError):
    """A model request exhausted its socket timeout."""


def provider(model_name: str) -> tuple[str, str]:
    """Return the only permitted host and credential name for this model."""
    if model_name == "deepseek/deepseek-flash":
        return "api.deepseek.com", "DEEPSEEK_API_KEY"
    if model_name in ("openai/gpt-4.1-mini", "openai/gpt-4o-mini"):
        return "api.openai.com", "OPENAI_API_KEY"
    raise ModelError("unsupported model")


def _completion(data: bytes) -> dict:
    try:
        result = json.loads(data)
        choice = result["choices"][0]
        message = choice["message"]
        text = message["content"]
        model, finish = result["model"], choice["finish_reason"]
        if not all(isinstance(v, str) for v in (text, model, finish)) or not model or not finish:
            raise ValueError
        if message.get("tool_calls") or message.get("function_call"):
            raise ValueError
        usage = result.get("usage") or {}
        details = usage.get("prompt_tokens_details") or {}
        counts = {
            "input_tokens": usage.get("prompt_tokens"),
            "output_tokens": usage.get("completion_tokens"),
            "cache_tokens": usage.get("prompt_cache_hit_tokens", details.get("cached_tokens")),
        }
        if any(n is not None and (type(n) is not int or n < 0) for n in counts.values()):
            raise ValueError
    except (ValueError, AttributeError, KeyError, IndexError, TypeError, RecursionError):
        raise ModelError("malformed model response") from None
    return dict(text=text, model=model, finish_reason=finish, **counts)


def predict(model_name: str, messages: list, *, timeout: float, max_tokens: int) -> dict:
    """Send a single decision request. HTTPSConnection ignores proxies and never redirects."""
    host, env_name = provider(model_name)
    key = os.environ.get(env_name, "").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise ModelError(f"missing or invalid {env_name}")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ModelError("invalid model timeout")
    if type(max_tokens) is not int or max_tokens <= 0:
        raise ModelError("invalid model token limit")
    service, model = model_name.split("/")
    payload = dict(model=model, messages=messages, temperature=0, stream=False)
    if service == "deepseek":
        path = "/chat/completions"
        payload.update(max_tokens=max_tokens, thinking={"type": "disabled"})
    else:
        path = "/v1/chat/completions"
        payload.update(max_completion_tokens=max_tokens)
    connection = http.client.HTTPSConnection(host, timeout=timeout)
    try:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        connection.request("POST", path, body=body, headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
        })
        with connection.getresponse() as response:
            if response.status != 200:
                raise ModelError(f"{service} HTTP {response.status}")
            return _completion(response.read())
    except TimeoutError:
        raise ModelTimeout(f"{service} request timed out") from None
    except (OSError, http.client.HTTPException):
        raise ModelError(f"{service} connection failed") from None
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise ModelError("invalid model request") from None
    finally:
        connection.close()
