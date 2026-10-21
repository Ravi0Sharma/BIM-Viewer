"""Plain PDF engine: no layout inference or runtime telemetry is needed here."""
try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except ImportError:
    pass

import pymupdf as fitz

# Version 2 bundles optional layout inference; our physical-page text/geometry
# contract deliberately does not invoke it or automatic OCR.
fitz.use_layout(False)
