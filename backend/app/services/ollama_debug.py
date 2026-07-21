from __future__ import annotations

import sys
from datetime import UTC, datetime
from os import getpid

from app.config import settings

GENERATED_RUN_ID = f"{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}-{getpid()}"


def current_run_id() -> str:
    return settings.run_id.strip() or GENERATED_RUN_ID


def _log_prefix(agent_name: str, phase: str) -> str:
    return f"[run={current_run_id()}][ollama][{agent_name}][{phase}]"


def log_ollama_request(
    agent_name: str,
    *,
    model: str,
    url: str,
    num_predict: int,
    timeout_seconds: float,
) -> None:
    if not settings.ollama_debug:
        return
    print(
        (
            f"{_log_prefix(agent_name, 'request')} "
            f"model={model} url={url} num_predict={num_predict} timeout={timeout_seconds}"
        ),
        file=sys.stderr,
    )


def log_ollama_success(agent_name: str, *, response_chars: int) -> None:
    if not settings.ollama_debug:
        return
    print(f"{_log_prefix(agent_name, 'success')} response_chars={response_chars}", file=sys.stderr)


def log_ollama_failure(agent_name: str, *, error: Exception) -> None:
    if not settings.ollama_debug:
        return
    print(f"{_log_prefix(agent_name, 'failure')} error={error}", file=sys.stderr)


def log_ollama_skip(agent_name: str, *, reason: str) -> None:
    if not settings.ollama_debug:
        return
    print(f"{_log_prefix(agent_name, 'skip')} reason={reason}", file=sys.stderr)


def raise_if_ollama_strict(agent_name: str, error: Exception) -> None:
    if settings.ollama_strict:
        raise RuntimeError(f"Ollama {agent_name.title()} Agent failed: {error}") from error
