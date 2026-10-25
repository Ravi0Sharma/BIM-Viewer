"""Plain PDF engine: no layout inference or runtime telemetry is needed here."""
try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except ImportError:
    pass

import pymupdf as fitz

# Version 2 bundles optional layout inference; our physical-page text/geometry
# contract deliberately does not invoke layout inference. Explicit OCR for
# textless pages lives in pdf_extract and records its extraction provenance.
fitz.use_layout(False)
