import time
from contextlib import contextmanager
from typing import Any

from app.config import settings

try:
    from langfuse import Langfuse
except ModuleNotFoundError:
    Langfuse = None  # type: ignore[assignment]

try:
    import phoenix as px
except ModuleNotFoundError:
    px = None  # type: ignore[assignment]

_langfuse_client: Any | None = None
_phoenix_app: Any | None = None


def get_langfuse() -> Any | None:
    global _langfuse_client
    if not settings.langfuse_enabled:
        return None
    if Langfuse is None:
        return None
    if _langfuse_client is None:
        if not settings.langfuse_public_key or not settings.langfuse_secret_key:
            return None
        _langfuse_client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
    return _langfuse_client


def get_phoenix() -> Any | None:
    global _phoenix_app
    if not settings.phoenix_enabled:
        return None
    if px is None:
        return None
    if _phoenix_app is None:
        try:
            _phoenix_app = px.launch_app(port=settings.phoenix_port)
        except Exception:
            pass
    return _phoenix_app


class OllamaTraceContext:
    def __init__(self):
        self.output = None
        self.metadata = {}


@contextmanager
def trace_ollama(agent_name: str, model: str, input_messages: list, options: dict):
    get_phoenix()
    lf = get_langfuse()
    ctx = OllamaTraceContext()

    if not lf:
        yield ctx
        return

    trace_meta = {}
    if settings.run_id:
        trace_meta["run_id"] = settings.run_id

    with lf.start_as_current_observation(
        name=f"{agent_name}-agent-call",
        as_type="generation",
        model=model,
        model_parameters=options,
        input=input_messages,
        metadata=trace_meta,
    ) as generation:
        try:
            yield ctx
            generation.update(
                output=ctx.output,
                metadata=ctx.metadata,
            )
        except Exception as e:
            generation.update(
                output=str(e),
                level="ERROR",
                status_message=type(e).__name__,
            )
            raise
        finally:
            lf.flush()

