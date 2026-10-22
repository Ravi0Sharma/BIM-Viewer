"""Kontrollera lokala original; håll integritet, tolkning och användbarhet isär."""
from __future__ import annotations

import argparse
import collections
import csv
import importlib.metadata
import io
import json
import subprocess
import sys
import time
from pathlib import Path

from download_data import ROOT, PROJECTS, FIELDS, check_type, digest, now, save_json


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    text = path.read_text(encoding="utf-8-sig")
    # Sniffer kan feltolka dubbla citattecken när provet slutar mitt i ett
    # långt svar. Kända källor har enkla rubriker och standard CSV-quoting.
    header = text.splitlines()[0]
    delimiter = max((",", ";", "\t"), key=header.count)
    return list(csv.DictReader(io.StringIO(text), delimiter=delimiter))


def entity_info(entity):
    return {"global_id": getattr(entity, "GlobalId", None), "type": entity.is_a(),
            "name": getattr(entity, "Name", None), "description": getattr(entity, "Description", None)}


def inspect_ifc(relative):
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.element as element
    import ifcopenshell.util.placement as placement
    import ifcopenshell.util.unit as unit
    import numpy as np

    started = time.monotonic()
    path = ROOT / relative
    source = next(x for x in json.loads((ROOT / "sources.json").read_text())["planned_files"] if x["relative_path"] == relative)
    project = source["project_id"] or source["source_id"]
    folder = ROOT / "processed/ifc" / project
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / f"{path.stem}.json"
    objects_file = folder / f"{path.stem}.objects.jsonl"
    model = ifcopenshell.open(str(path))
    scale = unit.calculate_unit_scale(model)
    products = model.by_type("IfcProduct")
    classes = collections.Counter(p.is_a() for p in products)
    typed_classes = collections.Counter()
    levels = []
    for p in model.by_type("IfcBuildingStorey"):
        info = entity_info(p)
        info["elevation_source_units"] = p.Elevation
        info["elevation_metres"] = float(p.Elevation) * scale if p.Elevation is not None else None
        levels.append(info)
    errors = []
    placed = []
    geometric = []
    with objects_file.open("w", encoding="utf-8") as stream:
        for p in products:
            row = entity_info(p)
            row["long_name"] = getattr(p, "LongName", None)
            row["object_type"] = getattr(p, "ObjectType", None)
            type_entity = element.get_type(p)
            row["type_entity_class"] = type_entity.is_a() if type_entity else None
            row["predefined_type"] = getattr(type_entity, "PredefinedType", None) if type_entity else getattr(p, "PredefinedType", None)
            typed_classes[row["type_entity_class"] or p.is_a()] += 1
            row["properties"] = element.get_psets(p)
            container = element.get_container(p)
            row["container_global_id"] = container.GlobalId if container else None
            if getattr(p, "ObjectPlacement", None):
                try:
                    matrix = placement.get_local_placement(p.ObjectPlacement)
                    matrix[:3, 3] *= scale
                    row["placement_metres"] = matrix.tolist()
                    placed.append(matrix[:3, 3].tolist())
                except Exception as exc:
                    errors.append({"global_id": p.GlobalId, "error": str(exc)})
            if getattr(p, "Representation", None):
                geometric.append(p)
            stream.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    systems = []
    for p in model.by_type("IfcSystem"):
        row = entity_info(p)
        row["predefined_type"] = getattr(p, "PredefinedType", None)
        row["members"] = [q.GlobalId for rel in (p.IsGroupedBy or []) for q in rel.RelatedObjects if hasattr(q, "GlobalId")]
        systems.append(row)
    # Deterministiskt spritt stickprov, inte hela modellens geometriska bounds.
    indices = sorted(set(round(i * (len(geometric) - 1) / min(23, len(geometric) - 1)) for i in range(min(24, len(geometric))))) if len(geometric) > 1 else list(range(len(geometric)))
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    bounds = []
    for index in indices:
        p = geometric[index]
        try:
            shape = ifcopenshell.geom.create_shape(settings, p)
            vertices = np.array(shape.geometry.verts).reshape((-1, 3))
            if not len(vertices):
                continue
            bounds.append({**entity_info(p), "min_metres": vertices.min(axis=0).tolist(),
                "max_metres": vertices.max(axis=0).tolist(), "triangles": len(shape.geometry.faces) // 3})
        except Exception as exc:
            errors.append({"global_id": p.GlobalId, "stage": "sample_geometry", "error": str(exc)[:500]})
    all_placed = np.array(placed) if placed else None
    origins = {"min": all_placed.min(axis=0).tolist(), "max": all_placed.max(axis=0).tolist()} if placed else None
    sample_bounds = {"min": np.array([b["min_metres"] for b in bounds]).min(axis=0).tolist(),
                     "max": np.array([b["max_metres"] for b in bounds]).max(axis=0).tolist()} if bounds else None
    coordinate_contexts = []
    for c in model.by_type("IfcGeometricRepresentationContext", include_subtypes=False):
        coordinate_contexts.append({"context_type": c.ContextType, "world_coordinate_system": str(c.WorldCoordinateSystem), "true_north": str(c.TrueNorth)})
    maps = [] if model.schema == "IFC2X3" else [p.get_info(recursive=True) for p in model.by_type("IfcMapConversion")]
    info = dict(relative_path=relative, sha256=digest(path), schema=model.schema, length_unit_to_metres=scale,
        inventory_version=2, entity_count=sum(1 for _ in model), product_count=len(products), product_classes=dict(classes), typed_product_classes=dict(typed_classes),
        buildings=[entity_info(p) for p in model.by_type("IfcBuilding")], storeys=levels,
        systems=systems, geometric_product_count=len(geometric), object_index=str(objects_file.relative_to(ROOT)),
        placement_origins_bounds_metres=origins, sample_geometry_bounds_metres=sample_bounds, geometry_samples=bounds,
        sample_triangles=sum(b["triangles"] for b in bounds), coordinate_contexts=coordinate_contexts, map_conversions=maps,
        visual_status="not_checked", alignment_status="numeric_sample_only_not_verified", errors=errors,
        parse_status="ok", usefulness="property_definition_only" if not products else "semantic_inventory_available",
        elapsed_seconds=round(time.monotonic() - started, 2), checked_at=now())
    save_json(output, info)
    print(json.dumps({"file": relative, "products": len(products), "seconds": info["elapsed_seconds"]}), flush=True)


def inspect_pdf(row):
    from pypdf import PdfReader

    path = ROOT / row["relative_path"]
    folder = ROOT / "processed/pdf" / row["source_id"] / path.stem
    folder.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(path)
    pages = []
    for index, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        (folder / f"page-{index + 1:03d}.txt").write_text(text, encoding="utf-8")
        entry = dict(document_id=row["document_id"], version_id=row["version_id"], page_index=index,
            physical_page=index + 1, printed_page="", page_label=reader.page_labels[index],
            width_points=float(page.mediabox.width), height_points=float(page.mediabox.height),
            rotation=page.rotation, user_unit=float(page.user_unit), crop_box=list(map(float, page.cropbox)),
            text_characters=len(text.strip()), text_status="text_extracted" if text.strip() else "ocr_required",
            ocr_status="not_run", scale_status="not_checked")
        scale_report = ROOT / "reports/skr-scale-checks.json"
        if scale_report.exists():
            match = next((r for r in json.loads(scale_report.read_text()) if r["document_id"] == row["document_id"] and r["page_index"] == index), None)
            if match:
                entry.update(scale_status=match["status"], drawing_number=match["drawing_number"], metres_per_point=match["metres_per_point"])
        pages.append(entry)
    save_json(folder / "pages.json", pages)
    return {"relative_path": row["relative_path"], "pages": len(pages), "ocr_pages": sum(x["text_status"] == "ocr_required" for x in pages), "index": str((folder / "pages.json").relative_to(ROOT))}


def qa(data, inventories):
    revision = data.get("ifc_bench_revision")
    base = ROOT / "raw/ifc-bench" / str(revision)
    source = base / "questions/ifc-bench-v2.csv"
    if not source.exists():
        return {"error": "Frågeoriginal saknas"}
    rows = read_csv(source)
    publisher = {r["id"]: r["split"] for r in read_csv(base / "questions/eval-split-hellin2026.csv")} if (base / "questions/eval-split-hellin2026.csv").exists() else {}
    selected = []
    unresolved = []
    review_file = ROOT / "processed/qa/reviewed_answers.csv"
    reviews = {r["id"]: r for r in read_csv(review_file)} if review_file.exists() else {}
    for row in rows:
        if row["project"] not in PROJECTS:
            continue
        row = dict(row)
        target = base / "projects" / row["project"] / (row["ifc_model"].removesuffix(".ifc") + ".ifc")
        row.update(model_relative_path=str(target.relative_to(ROOT)), model_exists=str(target.is_file()).lower(),
                   publisher_split=publisher.get(row["id"], ""), our_split="holdout" if row["project"] == "duplex" else "development",
                   reference_status=reviews.get(row["id"], {}).get("status", "not_checked"))
        if not target.exists():
            unresolved.append(row["id"])
        selected.append(row)
    out = ROOT / "processed/qa"
    write_csv(out / "selected_questions.csv", selected)
    write_csv(out / "our_project_split.csv", [{"project": p, "split": "holdout" if p == "duplex" else "development", "purpose": "Generalisering; får inte användas för promptjustering" if p == "duplex" else "Utveckling"} for p in PROJECTS])
    # Separata egna granskningar får aldrig ändra ground_truth i originalet.
    reviewed = out / "reviewed_answers.csv"
    if not reviewed.exists():
        write_csv(reviewed, [], ["id", "project", "category", "status", "scope", "method", "observed", "unit", "global_ids", "notes"])
    write_csv(out / "answer_corrections.csv", [], ["id", "proposed_correction", "evidence", "status"]) if not (out / "answer_corrections.csv").exists() else None
    result = dict(original_rows=len(rows), selected_rows=len(selected), per_project=dict(collections.Counter(r["project"] for r in selected)),
        per_project_category=dict(collections.Counter(f"{r['project']}/{r['category']}" for r in selected)),
        publisher_split_matches=dict(collections.Counter(r["publisher_split"] or "unmatched" for r in selected)),
        unresolved_model_ids=unresolved, unique_ids=len({r["id"] for r in rows}),
        note="README anger både 1026 och 1027. Observerat antal gäller denna SHA. Egna spliten är projektbaserad, inte utgivarens split.")
    save_json(out / "summary.json", result)
    return result


def rights(data, rows):
    import yaml
    for source in data["sources"]:
        sid = source["source_id"]
        if sid in PROJECTS:
            base = ROOT / "raw/ifc-bench" / data["ifc_bench_revision"] / "projects" / sid
            card = base / "model_card.md"
            license_path = base / "license.txt"
            if card.exists() and license_path.exists():
                metadata = yaml.safe_load(card.read_text().split("---", 2)[1])
                license_text = license_path.read_text()
                stated = metadata.get("license")
                confirmed = (stated == "MIT" and "MIT" in license_text) or (stated == "CC BY 4.0" and ("creativecommons.org/licenses/by/4.0" in license_text or "Attribution 4.0" in license_text))
                source.update(publisher=metadata.get("author"), original_source=metadata.get("source"), language="en",
                    rights_status=stated if confirmed else "needs_review", rights_evidence=str(license_path.relative_to(ROOT)),
                    model_card=str(card.relative_to(ROOT)))
                for row in rows:
                    if row["project_id"] == sid:
                        row["discipline"] = next((m["discipline"] for m in metadata.get("models", []) if m["file"] == Path(row["relative_path"]).name), "")
        if sid == "se-skr":
            path = ROOT / "raw/se-skr" / data["client_date"] / "source.html"
            if path.exists() and "får fritt användas och spridas" in path.read_text():
                source.update(rights_status="SKR_published_permission_contextual", rights_evidence=str(path.relative_to(ROOT)),
                    rights_note="Publicerat för kommuners bygglovsinformation; fri användning/spridning enligt källsidan. Ingen CC-licens angiven.")
        for row in rows:
            if row["source_id"] == sid:
                row["rights_status"] = source["rights_status"]
    for row in rows:
        if row["source_id"] == "ifc-bench":
            row["rights_status"] = "CC BY 4.0"
    save_json(ROOT / "sources.json", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ifc", help="Intern: inventera en IFC i separat process")
    parser.add_argument("--refresh", action="store_true", help="Gör om inventering även när originalhashen är oförändrad")
    args = parser.parse_args()
    if args.ifc:
        inspect_ifc(args.ifc)
        return
    data = json.loads((ROOT / "sources.json").read_text())
    rows = list(csv.DictReader((ROOT / "manifest.csv").open(encoding="utf-8")))
    rights(data, rows)
    inventories = []
    pdfs = []
    failures = []
    for row in rows:
        path = ROOT / row["relative_path"]
        try:
            if digest(path) != row["sha256"] or path.stat().st_size != int(row["size_bytes"]):
                raise ValueError("Integritetsfel: storlek/hash avviker från manifest")
            check_type(path, row["format"])
            if row["format"] == "ifc":
                project = row["project_id"] or row["source_id"]
                output = ROOT / "processed/ifc" / project / f"{path.stem}.json"
                cached = json.loads(output.read_text()) if output.exists() else None
                if not cached or cached.get("sha256") != row["sha256"] or cached.get("inventory_version") != 2 or args.refresh:
                    result = subprocess.run([sys.executable, __file__, "--ifc", row["relative_path"]], capture_output=True, text=True, timeout=600)
                    if result.returncode:
                        raise RuntimeError(result.stderr[-2000:] or result.stdout[-2000:])
                    print(result.stdout.strip(), flush=True)
                info = json.loads(output.read_text())
                inventories.append(info)
                row["validation_status"] = "parsed_property_definition" if info["usefulness"] == "property_definition_only" else "parsed_inventory_sample_geometry"
            elif row["format"] == "pdf":
                pdfs.append(inspect_pdf(row))
                row["validation_status"] = "parsed_page_text_indexed"
            elif row["format"] == "csv":
                parsed = read_csv(path)
                row["validation_status"] = f"parsed_csv_{len(parsed)}_rows"
            else:
                row["validation_status"] = "hash_signature_ok"
        except Exception as exc:
            row["validation_status"] = "failed"
            failures.append({"relative_path": row["relative_path"], "error": f"{type(exc).__name__}: {exc}"})
            print("FAILED", row["relative_path"], str(exc)[:500], flush=True)
    for project in (*PROJECTS, "se-ltu"):
        save_json(ROOT / "processed/ifc" / project / "inventory.json", [i for i in inventories if f"/projects/{project}/" in i["relative_path"] or (project == "se-ltu" and "/se-ltu/" in i["relative_path"])])
    qa_result = qa(data, inventories)
    write_csv(ROOT / "manifest.csv", rows, FIELDS)
    versions = {name: importlib.metadata.version(name) for name in ("huggingface_hub", "ifcopenshell", "pypdf", "pymupdf")}
    save_json(ROOT / "reports/environment.json", {"python": sys.version, "packages": versions})
    summary = dict(at=now(), files=len(rows), bytes=sum(int(r["size_bytes"]) for r in rows),
        formats=dict(collections.Counter(r["format"] for r in rows)), ifc_files=len(inventories),
        ifc_products=sum(i["product_count"] for i in inventories), pdfs=pdfs, qa=qa_result, failures=failures,
        visual_ifc_status="not_checked", alignment="numeric placement and <=24 geometry samples per file; not a verified federation",
        full_geometry_complexity="not_measured; sample triangles only")
    save_json(ROOT / "reports/validation-summary.json", summary)
    text = f"# Kontrollresultat\n\nKört {summary['at']}. {len(rows)} originalfiler, {summary['bytes']:,} byte.\n\n"
    text += f"- IFC: {len(inventories)} parsade filer, {summary['ifc_products']} IfcProduct (inte unika byggnadsdelar mellan discipliner).\n"
    text += f"- PDF: {len(pdfs)} filer, {sum(p['pages'] for p in pdfs)} sidor; {sum(p['ocr_pages'] for p in pdfs)} sidor utan extraherbar text.\n"
    text += f"- Frågor: {qa_result.get('selected_rows', 0)} aktiva, {len(qa_result.get('unresolved_model_ids', []))} olösta modellreferenser.\n"
    text += "- IFC-geometri: högst 24 spridda objekt per fil. Placeringar/enheter/plan/system sparade. Stickprovsbounds bevisar inte samordning. Visuell federationskontroll återstår.\n"
    text += "- Parse-resultat bevisar inte projekteringskvalitet. PDF-skalor och facitgranskning redovisas separat.\n"
    text += f"- Fel: {len(failures)}; detaljer i validation-summary.json.\n\nMiljö: Python " + sys.version.split()[0] + "; " + ", ".join(f"{k} {v}" for k, v in versions.items()) + ".\n"
    (ROOT / "reports/validation-summary.md").write_text(text, encoding="utf-8")
    print(json.dumps({"files": len(rows), "bytes": summary["bytes"], "ifc": len(inventories), "pdf": len(pdfs), "qa": qa_result.get("selected_rows"), "failures": len(failures)}), flush=True)
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
