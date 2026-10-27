"""Bounded, reproducible IFC geometry and pipe checks in a disposable worker.

Triangle BVH intersection is geometric evidence, not a design-rule verdict.
IfcOpenShell applies placements and SI conversion; reports use the viewer's
(x, z, -y) frame. No bounding-box overlap is reported as an intersection.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import math

from workspace.models.finding_identity import finding_key

MAX_PRODUCTS = 20_000
MAX_TRIANGLES = 2_000_000
MAX_MEASUREMENTS = 100
METHOD = "ifcopenshell-triangle-intersection-and-pipe-ports-v1"


def _viewer(point):
    return [float(point[0]), float(point[2]), -float(point[1])]


def _key(product):
    # STEP IDs and GlobalIds can repeat between discipline files.
    return (product.file_pointer(), product.id())


def _source(identity, product, excerpt):
    return {"kind": "model", "documentId": identity["documentId"],
            "versionId": identity["versionId"], "indexGenerationId": identity["indexGenerationId"],
            "objectId": product.GlobalId, "excerpt": excerpt}


def _pipe_kind(product):
    import ifcopenshell.util.element

    if product.is_a("IfcPipeSegment") or product.is_a("IfcPipeFitting"):
        return product.is_a()
    # IFC2X3 occurrences use generic flow classes. Names alone are not proof.
    if product.is_a("IfcFlowSegment") or product.is_a("IfcFlowFitting"):
        assigned_type = ifcopenshell.util.element.get_type(product)
        if assigned_type and assigned_type.is_a() in ("IfcPipeSegmentType", "IfcPipeFittingType"):
            return assigned_type.is_a().removesuffix("Type")
    return None


def _position(product, scale):
    import ifcopenshell.util.placement
    import numpy as np

    placement = getattr(product, "ObjectPlacement", None)
    if not placement or not placement.is_a("IfcLocalPlacement"):
        return None
    matrix = ifcopenshell.util.placement.get_local_placement(placement)
    point = matrix[:3, 3] * scale
    return point if np.isfinite(point).all() else None


def _axis_points(product, scale):
    """Only an explicit, unambiguous linear Axis; never infer from a box/PCA."""
    import ifcopenshell.util.placement
    import numpy as np

    representation = getattr(product, "Representation", None)
    placement = getattr(product, "ObjectPlacement", None)
    if not representation or not placement or not placement.is_a("IfcLocalPlacement"):
        return None
    axes = [rep for rep in representation.Representations if rep.RepresentationIdentifier == "Axis"]
    if len(axes) != 1 or len(axes[0].Items) != 1:
        return None
    curve = axes[0].Items[0]
    if curve.is_a("IfcPolyline"):
        raw = [point.Coordinates for point in curve.Points]
    elif curve.is_a("IfcIndexedPolyCurve") and not curve.Segments:
        raw = curve.Points.CoordList
    else:
        return None
    if len(raw) < 2 or any(len(point) != 3 for point in raw):
        return None
    matrix = ifcopenshell.util.placement.get_local_placement(placement)
    points = (np.asarray(raw, dtype=float) @ matrix[:3, :3].T + matrix[:3, 3]) * scale
    if not np.isfinite(points).all():
        return None
    delta = points[-1] - points[0]
    length = float(np.linalg.norm(delta))
    # Reject curved/backtracking/multi-segment routing: endpoint gradient would
    # hide local high/low points and must not be presented as the segment slope.
    if length < 1e-9:
        return None
    projections = (points - points[0]) @ delta / length
    off_axis = np.linalg.norm(np.cross(points - points[0], delta / length), axis=1)
    if float(off_axis.max()) > 1e-7 or (np.diff(projections) < -1e-7).any():
        return None
    return points[[0, -1]]


def _pipe_checks(contexts, parameters, add_finding, checked_ports):
    import ifcopenshell.util.system
    import numpy as np

    measurements = []
    gaps = 0
    checked = 0
    for context in contexts:
        identity, coverage = context["identity"], context["coverage"]
        port_guids = Counter(port.GlobalId for port in context['model'].by_type('IfcDistributionPort'))
        eligible = {_key(p): p for p in context["products"]}
        seen_connections = set()
        for product in context["products"]:
            pipe_kind = _pipe_kind(product)
            if not pipe_kind:
                continue
            coverage["pipeCount"] += 1
            coverage["pipeSegmentCount" if pipe_kind == "IfcPipeSegment" else "pipeFittingCount"] += 1
            ports = ifcopenshell.util.system.get_ports(product)
            coverage["pipePorts"] += len(ports)
            coverage["pipeObjectsWithoutPorts"] += not bool(ports)
            coverage["unconnectedPipePorts"] += sum(
                not (port.ConnectedTo or port.ConnectedFrom) for port in ports)
            points = None
            method = "ifc-axis-polyline"
            if pipe_kind == "IfcPipeSegment":
                points = _axis_points(product, context["scale"])
                # A two-port chord is measured explicitly as such, not asserted
                # to be the complete centerline or hydraulic length.
                if points is None and len(ports) == 2:
                    positions = [_position(port, context["scale"]) for port in ports]
                    if all(point is not None for point in positions):
                        points = np.asarray(positions)
                        method = "ifc-port-origins"
            if points is not None:
                delta = points[-1] - points[0]
                horizontal = math.hypot(float(delta[0]), float(delta[1]))
                length = float(np.linalg.norm(delta))
                if length > 1e-9:
                    coverage["pipeSegmentsMeasured"] += 1
                    if len(measurements) < MAX_MEASUREMENTS:
                        measurements.append({
                            "source": _source(identity, product, f"{product.Name or pipe_kind}; {pipe_kind}; {product.GlobalId}"),
                            "method": method, "lengthMetres": length,
                            "horizontalLengthMetres": horizontal, "heightDifferenceMetres": abs(float(delta[2])),
                            "absoluteSlopePercent": abs(float(delta[2])) / horizontal * 100 if horizontal > 1e-9 else None,
                            "vertical": horizontal <= 1e-9, "flowDirectionKnown": False,
                            "points": [_viewer(point) for point in points],
                        })
            for port in ports:
                for relation in (*port.ConnectedTo, *port.ConnectedFrom):
                    first, second = relation.RelatingPort, relation.RelatedPort
                    # Bidirectional IFC connections may use two inverse
                    # relations. Their physical port pair is still one check.
                    port_pair = tuple(sorted((first.id(), second.id())))
                    if port_pair in seen_connections:
                        continue
                    seen_connections.add(port_pair)
                    a = ifcopenshell.util.system.get_port_element(first)
                    b = ifcopenshell.util.system.get_port_element(second)
                    if not a or not b or _key(a) not in eligible or _key(b) not in eligible:
                        coverage["unresolvedPortConnections"] += 1
                        continue
                    p1, p2 = _position(first, context["scale"]), _position(second, context["scale"])
                    if p1 is None or p2 is None:
                        coverage["unresolvedPortConnections"] += 1
                        continue
                    checked += 1
                    distance = float(np.linalg.norm(p2 - p1))
                    identity_finding = {'method': 'ifc-connected-port-origins',
                                        'sources': [_source(identity, a, ''), _source(identity, b, '')],
                                        'portIds': [first.GlobalId, second.GlobalId]}
                    if first.GlobalId != second.GlobalId and port_guids[first.GlobalId] == port_guids[second.GlobalId] == 1:
                        checked_ports.add(finding_key(identity_finding))
                    if distance <= parameters["toleranceMetres"]:
                        continue
                    gaps += 1
                    description = (f"IFC-relationen #{relation.id()} kopplar port {first.GlobalId} till {second.GlobalId}, "
                                   f"men porternas placerade ursprung ligger {distance:.6g} m från varandra. "
                                   "Detta är en geometrisk avvikelse i modellerad portkoppling, inte bevis för läckage eller ett fysiskt avbrott.")
                    add_finding({"title": "Avstånd mellan IFC-kopplade rörportar", "description": description,
                                 "sources": [_source(identity, a, description), _source(identity, b, description)],
                                 "location": None, "proposalType": "issue", "method": "ifc-connected-port-origins",
                                 "classification": "port-placement-gap", "distanceMetres": distance,
                                 "portIds": [first.GlobalId, second.GlobalId],
                                 "points": [_viewer(p1), _viewer(p2)]})
    return measurements, gaps, checked


def analyze_models(inputs: list[dict], parameters: dict | None = None, recheck_targets: list[dict] | None = None) -> dict:
    """Analyze exact originals; each input requires frozen model identities.

    ``manifest.objects`` restricts evidence to renderable generation GUIDs. The
    worker, not this function, validates database ownership and original hashes.
    Runtime caps are reported as incomplete coverage, never as a clean model.
    """
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.unit

    from workspace.models.parser import open_ifc

    supplied = parameters or {}
    tolerance = float(supplied.get("toleranceMetres", 0.002))
    limit = int(supplied.get("maxFindings", 100))
    mode = supplied.get("mode", "all")
    if not math.isfinite(tolerance) or not 0 <= tolerance <= 0.1:
        raise ValueError("Analystoleransen måste vara 0–0,1 meter.")
    if not 1 <= limit <= 100 or mode not in ("all", "clash", "pipe"):
        raise ValueError("Ogiltigt analysläge eller fyndgräns.")
    if not inputs or len(inputs) > 20:
        raise ValueError("Modellanalys kräver 1–20 exakta IFC-versioner.")
    params = {"toleranceMetres": tolerance, "maxFindings": limit, "mode": mode,
              "maxProducts": MAX_PRODUCTS, "maxTriangles": MAX_TRIANGLES}
    findings = []
    finding_count = 0
    targets = {target['findingKey']: target for target in recheck_targets or [] if target.get('findingKey')}
    target_findings = {key: [] for key in targets}
    checked_ports = set()

    def add_finding(finding):
        nonlocal finding_count
        key = finding_key(finding)
        if key in target_findings:
            target_findings[key].append(finding)
        finding_count += 1
        if len(findings) < limit:
            findings.append(finding)

    contexts = []
    identities = set()
    for identity in inputs:
        if any(not identity.get(key) for key in ("documentId", "versionId", "indexGenerationId", "path")):
            raise ValueError("Modellanalys kräver fil, version och exakt modellgeneration.")
        version_key = (identity["versionId"], identity["indexGenerationId"])
        if version_key in identities:
            raise ValueError("Samma modellgeneration får inte analyseras två gånger.")
        identities.add(version_key)
        model, provenance = open_ifc(identity["path"])
        if identity.get("sha256") and identity["sha256"] != provenance["sourceSha256"]:
            raise ValueError("IFC-originalets checksumma skiljer sig från den frysta versionen.")
        scale = ifcopenshell.util.unit.calculate_unit_scale(model)
        elements = model.by_type("IfcElement")
        unique = Counter(p.GlobalId for p in elements)
        manifest = identity.get("manifest")
        allowed = {obj["id"] for obj in manifest.get("objects", [])} if manifest is not None else None
        physical = [p for p in elements if not p.is_a("IfcFeatureElement") and not p.is_a("IfcVirtualElement")]
        products = [p for p in physical if unique[p.GlobalId] == 1 and (allowed is None or p.GlobalId in allowed)]
        coverage = {key: identity.get(key) for key in ("documentId", "versionId", "indexGenerationId", "title", "revision")}
        coverage.update({"sourceSha256": provenance["sourceSha256"], "parserProvenance": provenance,
                         "sourceSchema": model.schema, "sourceLengthUnitToMetres": scale,
                         "sourceProducts": len(elements), "excludedNonPhysical": len(elements) - len(physical),
                         "eligibleProducts": len(products), "analyzedProducts": 0, "missingGeometry": 0,
                         "excludedFromManifest": sum(allowed is not None and p.GlobalId not in allowed for p in physical),
                         "duplicateGlobalIds": sum(n for n in unique.values() if n > 1),
                         "pipeCount": 0, "pipeSegmentCount": 0, "pipeFittingCount": 0,
                         "pipeSegmentsMeasured": 0, "pipePorts": 0, "unconnectedPipePorts": 0,
                         "pipeObjectsWithoutPorts": 0,
                         "unresolvedPortConnections": 0, "geometryLimitSkipped": 0,
                         "mapConversionPresent": model.schema != "IFC2X3" and bool(model.by_type("IfcMapConversion"))})
        contexts.append({"identity": identity, "model": model, "scale": scale, "coverage": coverage, "products": products})

    measurements, gaps, connections_checked = _pipe_checks(contexts, params, add_finding, checked_ports) if mode != "clash" else ([], 0, 0)
    tree = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", False)
    settings.set("convert-back-units", False)
    settings.set("mesher-linear-deflection", 0.001)
    elements, lookup = [], {}
    triangles = 0
    # Native iterator/tree apply each instance's transform once. Retain model
    # objects for the entire tree lifetime; identical STEP IDs across files are
    # disambiguated by the native file pointer.
    for context in contexts:
        coverage, model = context["coverage"], context["model"]
        represented = [p for p in context["products"] if getattr(p, "Representation", None)]
        available = max(0, MAX_PRODUCTS - len(elements))
        selected = represented[:available]
        coverage["geometryLimitSkipped"] += len(represented) - len(selected)
        seen = set()
        if selected:
            iterator = ifcopenshell.geom.iterator(settings, model, 2, include=selected)
            if iterator.initialize():
                while True:
                    shape = iterator.get()
                    product = model.by_id(shape.id)
                    face_count = len(shape.geometry.faces) // 3
                    if face_count and len(shape.geometry.verts) >= 9:
                        seen.add(product.id())
                        if triangles + face_count <= MAX_TRIANGLES:
                            tree.add_element(shape)
                            triangles += face_count
                            elements.append(product)
                            lookup[_key(product)] = context["identity"]
                            coverage["analyzedProducts"] += 1
                        else:
                            coverage["geometryLimitSkipped"] += 1
                    if not iterator.next():
                        break
        coverage["missingGeometry"] = len(context["products"]) - len(represented) + len(selected) - len(seen)

    # Pipe mode tests every pipe against physical elements, including other
    # disciplines, but skips pairs containing no confirmed pipe object.
    if mode == "pipe":
        elements.sort(key=lambda p: not bool(_pipe_kind(p)))
        left_count = sum(bool(_pipe_kind(p)) for p in elements)
    else:
        left_count = len(elements)
    clash_count = 0
    surface_count = 0
    for start in range(0, left_count, 32):
        group = elements[start:min(start + 32, left_count)]
        others = elements[start:]
        clashes = tree.clash_intersection_many(group, others, tolerance=tolerance, check_all=True)
        seen = set()
        for clash in clashes:
            a, b = clash.a, clash.b
            pair = tuple(sorted((_key(a), _key(b))))
            if pair[0] == pair[1] or pair in seen:
                continue
            seen.add(pair)
            distance = float(clash.distance)
            kind = tree.get_clash_type(clash.clash_type)
            points = [_viewer(clash.p1), _viewer(clash.p2)]
            if not math.isfinite(distance) or any(not math.isfinite(v) for point in points for v in point):
                raise ValueError("Geometrimotorn gav ogiltiga analyskoordinater.")
            if kind == "collision":
                surface_count += 1
                description = "Triangulerade ytor möts. Motorn saknar verifierad inträngningssträcka för denna träff; vald tolerans kan inte tillämpas på öppna ytor."
                title = "Ytträff behöver geometrisk granskning"
            else:
                clash_count += 1
                description = (f"Triangelanalysen hittade {kind}, sträcka {distance:.6g} m, "
                               f"med tolerans {tolerance:.6g} m.")
                title = "Geometrisk skärning mellan modellobjekt"
            description += (f" {a.is_a()} {a.get_argument(0)} ↔ {b.is_a()} {b.get_argument(0)}. "
                            "Granska om skärningen är en avsiktlig anslutning. Detta fastställer inte ett projekteringsfel.")
            add_finding({"title": title, "description": description,
                         "sources": [_source(lookup[_key(a)], a, description), _source(lookup[_key(b)], b, description)],
                         "location": None, "proposalType": "issue", "method": "ifcopenshell-triangle-intersection",
                         "classification": kind, "distanceMetres": distance, "points": points})

    coverage_models = [context["coverage"] for context in contexts]
    eligible = sum(row["eligibleProducts"] for row in coverage_models)
    analyzed = len(elements)
    complete = all(not any(row[key] for key in ("missingGeometry", "geometryLimitSkipped", "excludedFromManifest", "duplicateGlobalIds"))
                   for row in coverage_models)
    pair_count = analyzed * (analyzed - 1) // 2
    if mode == "pipe":
        other_count = analyzed - left_count
        pair_count -= other_count * (other_count - 1) // 2
    analyzed_objects = {(lookup[_key(p)]['documentId'], p.GlobalId): p for p in elements}
    rechecks = []
    for key, target in targets.items():
        finding = target['finding']
        objects = [(s['documentId'], s['objectId']) for s in finding['sources']]
        unique_documents = len({item['documentId'] for item in inputs}) == len(inputs)
        if finding['method'] == 'ifc-connected-port-origins':
            checked_pair = key in checked_ports and unique_documents
        else:
            checked_pair = unique_documents and all(obj in analyzed_objects for obj in objects)
            if checked_pair and mode == 'pipe':
                checked_pair = any(_pipe_kind(analyzed_objects[obj]) for obj in objects)
        rechecks.append({'findingKey': key, 'checked': checked_pair,
                        'findings': target_findings[key],
                        'reason': 'Exakt objektpar kontrollerat.' if checked_pair else
                                  'Objektparet eller portkopplingen kunde inte kontrolleras entydigt.'})
    return {
        "schemaVersion": 1, "method": METHOD, "engineVersion": ifcopenshell.version,
        "units": "metres", "axes": "Y_UP", "coordinateFrame": "ifc-engineering-y-up", "parameters": params,
        "coverage": {"models": coverage_models, "eligibleProducts": eligible, "analyzedProducts": analyzed,
                     "complete": complete, "triangles": triangles, "clashPairsChecked": pair_count,
                     "portConnectionsChecked": connections_checked},
        "summary": {"clashCount": clash_count, "surfaceContactCount": surface_count,
                    "pipeCount": sum(row["pipeCount"] for row in coverage_models), "portGapCount": gaps,
                    "findingCount": finding_count, "returnedFindings": len(findings), "truncated": finding_count > len(findings)},
        "findings": findings, "pipeMeasurements": measurements, "rechecks": rechecks,
        "pipeMeasurementsTruncated": sum(row["pipeSegmentsMeasured"] for row in coverage_models) > len(measurements),
        "limitations": [
            "Analysen gäller importerade IFC-objekt och angiven generation, inte en besiktning av byggnaden. Inga träffar bevisar inte att modellen är felfri.",
            "Gemensamma IFC engineering-koordinater antas. Ingen georeferering/CRS-projektion eller automatisk disciplinpassning utförs.",
            "Endast fysiska IfcElement ingår. Rum, öppningar och virtuella element är undantagna. Avsiktliga överlapp och sammansatta objekt kan ge träffar.",
            "Triangulering använder 0,001 m linjär avvikelse. Öppna/ogiltiga skal och motorbegränsningar kan ge missade eller osäkra träffar; ytträff är inte verifierad volyminträngning.",
            "Rör identifieras genom IFC-klass eller tilldelad rörtyp, inte genom namn. Saknade portrelationer bevisar inte en frånkopplad fysisk ledning.",
            "Lutning mäts på rak explicit Axis eller kordan mellan två IFC-portar. Flödesriktning, systemkrav, minsta fall, dimensionering och hydraulisk funktion är inte verifierade.",
            "Fynd placeras vid analysens första mätpunkt på den första objektkällans modellgeneration. Portursprung kan ligga inne i röret; granska och korrigera platsen vid behov.",
        ],
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON med inputs och parameters")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text())
    result = analyze_models(payload["inputs"], payload.get("parameters"), payload.get('recheckTargets'))
    args.output.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
