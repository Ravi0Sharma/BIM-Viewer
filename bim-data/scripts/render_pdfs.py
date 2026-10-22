"""Rendera läskopior för visuell kontroll; originalen ändras aldrig."""
import json
import os
import sys
from pathlib import Path

import onnxruntime
onnxruntime.disable_telemetry_events()
import pymupdf
pymupdf.use_layout(False)

ROOT = Path(__file__).resolve().parents[1]
results = []
for path in sorted((ROOT / "raw").rglob("*.pdf")):
    sid = path.relative_to(ROOT / "raw").parts[0]
    folder = ROOT / "processed/pdf" / sid / path.stem
    folder.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(path) as document:
        for index, page in enumerate(document):
            page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False).save(folder / f"page-{index + 1:03d}.png")
            results.append(dict(file=str(path.relative_to(ROOT)), page_index=index,
                images=len(page.get_images()), vector_paths=len(page.get_drawings()),
                text_characters=len(page.get_text().strip())))
(ROOT / "reports/pdf-rendering.json").write_text(json.dumps(results, indent=2) + "\n")
print(f"{len(results)} sidor renderade", flush=True)
# Disponibel läsprocess: undvik dokumenterad ONNX-shutdown-loop, D-048.
sys.stdout.flush()
os._exit(0)
