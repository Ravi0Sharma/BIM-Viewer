"""Disable optional native runtime telemetry before PDF fixtures import it."""
try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except ImportError:
    pass
