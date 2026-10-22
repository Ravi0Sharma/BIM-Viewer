"""Kontrollera visuellt avlästa SKR-mått mot PDF:ens riktiga vektorlinjer."""
import json
import os
from pathlib import Path

import onnxruntime
onnxruntime.disable_telemetry_events()
import pymupdf
pymupdf.use_layout(False)

ROOT = Path(__file__).resolve().parents[1]
# Manuellt identifierade måttlinjer i render_pdfs.py:s 108 dpi-bilder.
# Välj linje genom dess läge, inte genom att leta efter önskad längd.
CHECKS = [
    ("nybyggnad_plan", 0, "A-03", 12800, (459, 906), (1003, 906)),
    ("nybyggnad_plan", 1, "A-04", 12800, (459, 906), (1003, 906)),
    ("nybyggnad_fasad", 0, "A-06", 2640, (1154, 869), (1154, 981)),
    ("nybyggnad_fasad", 1, "A-07", 2640, (422, 869), (422, 981)),
    ("nybyggnad_sektion", 0, "A-05", 2600, (617, 613), (617, 723)),
    ("tillbyggnad_plan", 0, "A-02", 12800, (459, 906), (1003, 906)),
    ("tillbyggnad_plan", 1, "A-03", 12800, (459, 906), (1003, 906)),
]
results = []
for name, index, label, dimension_mm, a_pixels, b_pixels in CHECKS:
    path = ROOT / "raw/se-skr/2026-10-22" / f"{name}.pdf"
    a = pymupdf.Point(a_pixels[0] / 1.5, a_pixels[1] / 1.5)
    b = pymupdf.Point(b_pixels[0] / 1.5, b_pixels[1] / 1.5)
    with pymupdf.open(path) as document:
        page = document[index]
        candidates = []
        segments = []
        for drawing in page.get_drawings():
            for item in drawing["items"]:
                if item[0] != "l":
                    continue
                p, q = item[1], item[2]
                u, v = p * page.rotation_matrix, q * page.rotation_matrix
                segments.append((p, q, u, v))
                error = min(abs(u - a) + abs(v - b), abs(u - b) + abs(v - a))
                candidates.append((error, p, q, u, v))
        error, p, q, u, v = min(candidates, key=lambda x: x[0])
        # Måttlinjens ändar sticker ut förbi ändmarkeringarna. Mät mellan
        # skärningarna med de korta diagonala måttstrecken, inte överhänget.
        def cross(x, y):
            return x.x * y.y - x.y * y.x
        hits = []
        for s, t, displayed_s, displayed_t in segments:
            if not .5 < abs(t - s) < 12:
                continue
            denominator = cross(v - u, displayed_t - displayed_s)
            if abs(denominator) < 1e-7:
                continue
            f = cross(displayed_s - u, displayed_t - displayed_s) / denominator
            g = cross(displayed_s - u, v - u) / denominator
            if 0 <= f <= 1 and 0 <= g <= 1:
                hits.append(u + (v - u) * f)
        if hits:
            first = min(hits, key=lambda h: abs(h - a))
            last = min(hits, key=lambda h: abs(h - b))
            if abs(first - a) < 5 and abs(last - b) < 5:
                u, v = first, last
                p, q = u * page.derotation_matrix, v * page.derotation_matrix
                error = abs(u - a) + abs(v - b)
        length_points = abs(p - q)
        scale = dimension_mm / (length_points * 25.4 / 72)
        relative_error = abs(scale / 100 - 1)
        accepted = error < 5 and relative_error < .01
        results.append(dict(document_id=f"se-skr:{name}", version_id="2026-10-22", page_index=index,
            drawing_number=label, printed_scale="1:100 (A3)", manually_read_dimension_mm=dimension_mm,
            endpoint_space="unrotated_PyMuPDF_top_left_points", start=list(p), end=list(q),
            display_start=list(u), display_end=list(v), measured_length_points=length_points,
            selection_distance_points=error, inferred_scale_denominator=scale, relative_error=relative_error,
            metres_per_point=dimension_mm / 1000 / length_points, status="verified_dimension_sample" if accepted else "needs_review",
            method="Manuell läsning av måtttext och linjens läge i PNG; närmaste faktiska PDF-vektorlinje; tolerans 1 %. Inget OCR-facit."))
report = ROOT / "reports/skr-scale-checks.json"
report.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps([{k: r[k] for k in ("document_id", "page_index", "inferred_scale_denominator", "selection_distance_points", "status")} for r in results], ensure_ascii=False), flush=True)
os._exit(0 if all(r["status"] == "verified_dimension_sample" for r in results) else 1)
