"""Disable optional native runtime telemetry before PDF fixtures import it."""
import pytest


@pytest.fixture(autouse=True)
def isolate_trace_exports(monkeypatch):
    """A developer's enabled .env must not export tests or append their trace file."""
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '0')
    monkeypatch.delenv('WORKSPACE_TRACE_FILE', raising=False)


try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except ImportError:
    pass
