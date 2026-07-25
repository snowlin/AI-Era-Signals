import pytest
from app.services import observability as obs_module
from app.services.observability import get_langfuse, trace_ollama


def test_get_langfuse_disabled(monkeypatch) -> None:
    # Ensure client is reset for testing
    monkeypatch.setattr(obs_module, "_langfuse_client", None)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", False)

    client = get_langfuse()
    assert client is None


def test_get_langfuse_enabled_but_no_keys(monkeypatch) -> None:
    monkeypatch.setattr(obs_module, "_langfuse_client", None)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", True)
    monkeypatch.setattr(obs_module.settings, "langfuse_public_key", "")
    monkeypatch.setattr(obs_module.settings, "langfuse_secret_key", "")

    client = get_langfuse()
    assert client is None


def test_get_langfuse_enabled_with_keys(monkeypatch) -> None:
    class DummyLangfuse:
        def __init__(self, public_key, secret_key, host):
            self.public_key = public_key
            self.secret_key = secret_key
            self.host = host

    monkeypatch.setattr(obs_module, "_langfuse_client", None)
    monkeypatch.setattr(obs_module, "Langfuse", DummyLangfuse)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", True)
    monkeypatch.setattr(obs_module.settings, "langfuse_public_key", "pk-123")
    monkeypatch.setattr(obs_module.settings, "langfuse_secret_key", "sk-123")
    monkeypatch.setattr(obs_module.settings, "langfuse_host", "https://custom.host")

    client = get_langfuse()
    assert client is not None
    assert client.public_key == "pk-123"
    assert client.secret_key == "sk-123"
    assert client.host == "https://custom.host"


def test_trace_ollama_disabled_no_op(monkeypatch) -> None:
    monkeypatch.setattr(obs_module, "_langfuse_client", None)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", False)

    with trace_ollama("test", "test-model", [], {}) as ctx:
        assert ctx is not None
        # Verify that code execution runs fine inside no-op context
        x = 1 + 1
        assert x == 2


def test_trace_ollama_enabled_success(monkeypatch) -> None:
    class DummyObservation:
        def __init__(self):
            self.update_called = False
            self.output = None
            self.metadata = None

        def update(self, output, metadata=None):
            self.update_called = True
            self.output = output
            self.metadata = metadata

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    class DummyLangfuse:
        def __init__(self, public_key, secret_key, host):
            self.obs = DummyObservation()
            self.flushed = False

        def start_as_current_observation(self, name, as_type, model, model_parameters, input, metadata=None):
            return self.obs

        def flush(self):
            self.flushed = True

    monkeypatch.setattr(obs_module, "Langfuse", DummyLangfuse)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", True)
    monkeypatch.setattr(obs_module.settings, "langfuse_public_key", "pk-123")
    monkeypatch.setattr(obs_module.settings, "langfuse_secret_key", "sk-123")
    monkeypatch.setattr(obs_module, "_langfuse_client", None)

    # Trigger initialization of dummy client
    lf = get_langfuse()
    assert lf is not None

    with trace_ollama("test_agent", "model_1", [{"role": "user", "content": "hi"}], {"temp": 0.1}) as ctx:
        assert ctx is not None
        ctx.output = "output_response"
        ctx.metadata = {"chars": 15}

    assert lf.obs.update_called is True
    assert lf.obs.output == "output_response"
    assert lf.obs.metadata == {"chars": 15}
    assert lf.flushed is True


def test_trace_ollama_enabled_exception(monkeypatch) -> None:
    class DummyObservation:
        def __init__(self):
            self.update_called = False
            self.output = None
            self.level = None

        def update(self, output, level=None, status_message=None):
            self.update_called = True
            self.output = output
            self.level = level

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    class DummyLangfuse:
        def __init__(self, public_key, secret_key, host):
            self.obs = DummyObservation()
            self.flushed = False

        def start_as_current_observation(self, name, as_type, model, model_parameters, input, metadata=None):
            return self.obs

        def flush(self):
            self.flushed = True

    monkeypatch.setattr(obs_module, "Langfuse", DummyLangfuse)
    monkeypatch.setattr(obs_module.settings, "langfuse_enabled", True)
    monkeypatch.setattr(obs_module.settings, "langfuse_public_key", "pk-123")
    monkeypatch.setattr(obs_module.settings, "langfuse_secret_key", "sk-123")
    monkeypatch.setattr(obs_module, "_langfuse_client", None)

    lf = get_langfuse()

    with pytest.raises(ValueError, match="some error"):
        with trace_ollama("test_agent", "model_1", [], {}) as ctx:
            raise ValueError("some error")

    assert lf.obs.update_called is True
    assert "some error" in lf.obs.output
    assert lf.obs.level == "ERROR"
    assert lf.flushed is True
