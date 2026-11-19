"""Generation-local IFC product inventory, independent of rendered geometry.

Units come from IFC declarations, never a property name or the viewer's metres.
The index deliberately reports supported property coverage rather than claiming
to represent every possible IFC construct. Legacy manifests retain that limit.
"""
from __future__ import annotations

from typing import Any
import math


def _value(value: Any) -> Any:
    if hasattr(value, "wrappedValue"):
        value = value.wrappedValue
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return str(value)


def _row(path: str, value: Any, name: str | None = None) -> dict:
    value = _value(value)
    kind = ("null" if value is None else "boolean" if isinstance(value, bool)
            else "number" if isinstance(value, (int, float)) else "string")
    return {"path": path, "name": name or path.rsplit(".", 1)[-1], "value": value,
            "valueType": kind, "unit": None, "siValue": None, "siUnit": None}


def _legacy_properties(properties: dict, prefix: str = "") -> list[dict]:
    rows = []
    for name, value in properties.items():
        # IfcOpenShell get_psets adds STEP ids; these are not numeric measures.
        if name == "id":
            continue
        path = f"{prefix}.{name}" if prefix else str(name)
        if isinstance(value, dict):
            rows.extend(_legacy_properties(value, path))
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    rows.extend(_legacy_properties(item, f"{path}[{index}]"))
                else:
                    rows.append(_row(f"{path}[{index}]", item, str(name)))
        else:
            rows.append(_row(path, value, str(name)))
    return rows


def semantic_index(manifest: dict) -> dict:
    """Read an immutable stored index, or adapt old render metadata read-only."""
    stored = manifest.get("semanticIndex")
    if isinstance(stored, dict) and stored.get("schemaVersion") == 1 and isinstance(stored.get("objects"), list):
        return stored
    levels = {str(level.get("id")): level for level in (manifest.get("levels") or [])}
    objects = []
    for item in manifest.get("objects") or []:
        identity = item.get("globalId") or item.get("id")
        if not identity:
            continue
        level_id = item.get("levelId")
        relations = []
        if level_id:
            level = levels.get(str(level_id), {})
            relations.append({"kind": "containedIn", "targetId": level_id,
                              "targetName": level.get("name") or level_id, "targetType": "IfcBuildingStorey"})
        objects.append({"id": identity, "globalId": identity,
                        "name": item.get("name") or item.get("type") or identity,
                        "type": item.get("type") or "IfcProduct", "levelId": level_id,
                        "properties": _legacy_properties(item.get("properties") or {}), "relations": relations})
    return {"schemaVersion": 1, "coverage": "manifest-only", "inventoryComplete": False, "propertyCoverage": "legacy-metadata",
            "warnings": [], "objects": objects}


def _si_conversion(unit: Any, depth: int = 0) -> tuple[float, str] | None:
    """Verified multiplicative named units only; no guessed offsets/derived units."""
    import ifcopenshell.util.unit as units

    if unit is None or depth > 16:
        return None
    if unit.is_a("IfcConversionBasedUnitWithOffset"):
        return None
    if unit.is_a("IfcConversionBasedUnit"):
        factor = unit.ConversionFactor
        base = factor.UnitComponent
        if getattr(base, "UnitType", None) != unit.UnitType:
            return None
        converted = _si_conversion(base, depth + 1)
        if converted:
            scale = float(factor.ValueComponent.wrappedValue) * converted[0]
            return (scale, converted[1]) if math.isfinite(scale) and scale > 0 else None
        return None
    if not unit.is_a("IfcSIUnit"):
        return None
    name = unit.Name
    # Celsius needs an affine conversion; USERDEFINED must never default to m.
    if unit.UnitType == "USERDEFINED" or units.si_type_names.get(unit.UnitType) != name:
        return None
    if unit.Prefix and unit.Prefix not in units.prefixes:
        return None
    scale = units.prefixes.get(unit.Prefix, 1.0)
    if name == "SQUARE_METRE":
        scale **= 2
    elif name == "CUBIC_METRE":
        scale **= 3
    if name == "GRAM":
        return scale / 1000, "kg"
    symbol = units.unit_symbols.get(name)
    return (scale, symbol) if symbol else None


def _with_unit(row: dict, unit: Any, dimensionless: bool = False) -> dict:
    import ifcopenshell.util.unit as units

    if unit is None:
        if dimensionless and row["valueType"] == "number":
            row.update(unit="1", siValue=row["value"], siUnit="1")
        return row
    if unit.is_a("IfcMonetaryUnit"):
        row["unit"] = unit.Currency
    else:
        symbol = units.get_unit_symbol(unit)
        row["unit"] = symbol if symbol and symbol != "?" else getattr(unit, "Name", None) or unit.is_a()
    conversion = _si_conversion(unit)
    if conversion and row["valueType"] == "number":
        value = row["value"] * conversion[0]
        if math.isfinite(value):
            row.update(siValue=value, siUnit=conversion[1])
    return row


def _definitions(product: Any) -> list[tuple[int, Any]]:
    import ifcopenshell.util.element as elements

    element_type = elements.get_type(product)
    result = [(0, definition) for definition in (getattr(element_type, "HasPropertySets", None) or [])]
    for relation in getattr(product, "IsDefinedBy", ()):
        if relation.is_a("IfcRelDefinesByProperties"):
            definition = relation.RelatingPropertyDefinition
            definitions = definition.wrappedValue if definition.is_a("IfcPropertySetDefinitionSet") else [definition]
            result.extend((1, definition) for definition in definitions)
    return result


def _property_rows(prop: Any, prefix: str, project_units: dict) -> list[dict]:
    import ifcopenshell.util.unit as units

    path = f"{prefix}.{prop.Name}"
    if prop.is_a("IfcComplexProperty") or prop.is_a("IfcPhysicalComplexQuantity"):
        children = prop.HasProperties if prop.is_a("IfcComplexProperty") else prop.HasQuantities
        return [row for child in children for row in _property_rows(child, path, project_units)]

    def resolved_unit(value: Any, explicit: Any = None) -> Any:
        if explicit is not None:
            return explicit
        if hasattr(value, "is_a"):
            return project_units.get(units.get_measure_unit_type(value.is_a()))
        return None

    def row(value: Any, suffix: str = "", unit: Any = None, count: bool = False) -> dict:
        measure = value.is_a() if hasattr(value, "wrappedValue") else None
        dimensionless = count or measure in {"IfcCountMeasure", "IfcRatioMeasure", "IfcPositiveRatioMeasure", "IfcNormalisedRatioMeasure"}
        return _with_unit(_row(path + suffix, value, prop.Name), resolved_unit(value, unit), dimensionless)

    if prop.is_a("IfcPhysicalSimpleQuantity"):
        unit = prop.Unit
        if unit is None:
            measure = prop.declaration.attribute_by_index(3).type_of_attribute().declared_type().name()
            unit = project_units.get(units.get_measure_unit_type(measure))
        return [row(prop[3], unit=unit, count=prop.is_a("IfcQuantityCount"))]
    if prop.is_a("IfcPropertySingleValue"):
        return [row(prop.NominalValue, unit=prop.Unit)]
    if prop.is_a("IfcPropertyEnumeratedValue") or prop.is_a("IfcPropertyListValue"):
        enumeration = prop.is_a("IfcPropertyEnumeratedValue")
        values = prop.EnumerationValues if enumeration else prop.ListValues
        unit = getattr(prop.EnumerationReference, "Unit", None) if enumeration else prop.Unit
        return [row(value, f"[{i}]", unit) for i, value in enumerate(values or [])]
    if prop.is_a("IfcPropertyBoundedValue"):
        return [row(value, f".{attribute}", prop.Unit)
                for attribute in ("LowerBoundValue", "UpperBoundValue", "SetPointValue")
                if (value := getattr(prop, attribute, None)) is not None]
    if prop.is_a("IfcPropertyTableValue"):
        return [row(value, f".{side}Values[{i}]", getattr(prop, f"{side}Unit"))
                for side in ("Defining", "Defined")
                for i, value in enumerate(getattr(prop, f"{side}Values") or [])]
    if prop.is_a("IfcPropertyReferenceValue"):
        reference = prop.PropertyReference
        value = (getattr(reference, "Name", None) or getattr(reference, "Identification", None)
                 or getattr(reference, "GlobalId", None)) if reference else None
        return [row(value)]
    raise ValueError(f"Unsupported property {prop.is_a()}")


def _predefined_rows(definition: Any, project_units: dict) -> tuple[list[dict], list[str]]:
    """IFC2X3/IFC4 predefined sets use typed attributes instead of HasProperties."""
    import ifcopenshell.util.unit as units

    rows, unsupported = [], []
    prefix = definition.Name or definition.is_a()
    for i in range(4, len(definition)):
        value = definition[i]
        if value is None:
            continue
        name = definition.attribute_name(i)
        if not isinstance(value, (str, int, float, bool)):
            unsupported.append(name)
            continue
        declaration = definition.declaration.attribute_by_index(i).type_of_attribute()
        measure = declaration.declared_type().name() if hasattr(declaration, "declared_type") else None
        unit = project_units.get(units.get_measure_unit_type(measure)) if measure else None
        rows.append(_with_unit(_row(f"{prefix}.{name}", value), unit,
                               measure in {"IfcCountMeasure", "IfcRatioMeasure", "IfcPositiveRatioMeasure", "IfcNormalisedRatioMeasure"}))
    return rows, unsupported


def build_ifc_index(model: Any) -> dict:
    """Extract all IfcProducts, including products with no usable geometry."""
    import ifcopenshell.util.element as elements
    from workspace.models.graph import build_ifc_graph
    from workspace.models.materials import material_quantities

    projects = model.by_type("IfcProject")
    assignment = projects[0].UnitsInContext if projects else None
    project_units = {unit.UnitType: unit for unit in (assignment.Units if assignment else [])
                     if getattr(unit, "UnitType", None)}
    length = _si_conversion(project_units.get("LENGTHUNIT"))
    length_scale = length[0] if length and length[1] == "m" else None
    objects, warnings, identities = [], [], set()
    inventory_complete = True
    for product in model.by_type("IfcProduct"):
        identity = product.GlobalId or f"ifc-product:{product.id()}"
        if not product.GlobalId or identity in identities:
            warnings.append(f"{identity}: missing or duplicate GlobalId")
            inventory_complete = False
        identities.add(identity)
        obj = {"id": identity, "globalId": product.GlobalId, "name": product.Name or product.is_a(),
               "type": product.is_a(), "levelId": None,
               "hasRepresentation": bool(getattr(product, "Representation", None)), "properties": [], "relations": []}
        objects.append(obj)
        property_groups: dict[str, tuple[int, list[dict]]] = {}
        try:
            definitions = _definitions(product)
        except Exception as exc:
            warnings.append(f"{identity}: property definitions: {str(exc)[:200]}")
            definitions = []

        def add_rows(prefix: str, priority: int, rows: list[dict]) -> None:
            previous = property_groups.get(prefix)
            if previous is None or priority > previous[0]:
                property_groups[prefix] = (priority, rows)
            elif priority == previous[0]:
                # Exporters sometimes repeat exactly the same definition.
                # Equal typed rows cannot change a result; conflicts must stay
                # visible instead of choosing whichever happened to come last.
                novel = [row for row in rows if row not in previous[1]]
                if novel:
                    warnings.append(f"{identity}: duplicate property {prefix}")
                    previous[1].extend(novel)

        for priority, definition in definitions:
            children = getattr(definition, "HasProperties", None) or getattr(definition, "Quantities", None)
            if children is None:
                try:
                    rows, unsupported = _predefined_rows(definition, project_units)
                    for row in rows:
                        add_rows(row["path"], priority, [row])
                    warnings.extend(f"{identity}: unsupported property {definition.is_a()}.{name}" for name in unsupported)
                except Exception as exc:
                    warnings.append(f"{identity}: {definition.is_a()}: {str(exc)[:200]}")
                continue
            for prop in children:
                prefix = f"{definition.Name or definition.is_a()}.{prop.Name}"
                # An occurrence replaces the complete inherited property,
                # including every value of a list or complex property. Equal
                # priority duplicates stay visible for query ambiguity checks.
                try:
                    add_rows(prefix, priority, _property_rows(prop, definition.Name or definition.is_a(), project_units))
                except Exception as exc:
                    # A failed occurrence must not expose its inherited value
                    # as if that were still the effective current property.
                    add_rows(prefix, priority, [])
                    warnings.append(f"{identity}: {definition.Name}.{prop.Name}: {str(exc)[:200]}")
        properties = [row for _, rows in property_groups.values() for row in rows]
        for attribute in ("Description", "ObjectType", "Tag", "PredefinedType", "LongName"):
            if (value := getattr(product, attribute, None)) is not None:
                properties.append(_row(f"IFC.{attribute}", value))
        for attribute in ("OverallHeight", "OverallWidth", "Elevation"):
            if (value := getattr(product, attribute, None)) is not None:
                properties.append(_with_unit(_row(f"IFC.{attribute}", value), project_units.get("LENGTHUNIT")))
        obj["properties"] = properties
        if product.is_a("IfcElement") and not product.is_a("IfcFeatureElement"):
            try:
                obj["materialQuantities"] = material_quantities(product, properties, length_scale)
            except Exception as exc:
                obj["materialQuantities"] = {"status": "unknown", "layers": []}
                warnings.append(f"{identity}: material quantities: {str(exc)[:200]}")

        def relation(kind: str, target: Any) -> None:
            if target is None:
                return
            item = {"kind": kind, "targetId": getattr(target, "GlobalId", None) or f"ifc:{target.id()}",
                    "targetName": getattr(target, "Name", None) or target.is_a(), "targetType": target.is_a()}
            if item not in obj["relations"]:
                obj["relations"].append(item)

        for kind, getter in (("containedIn", elements.get_container), ("aggregatedIn", elements.get_aggregate),
                             ("type", elements.get_type)):
            try:
                relation(kind, getter(product))
            except Exception as exc:
                warnings.append(f"{identity}: {kind}: {str(exc)[:200]}")
        for kind, getter in (("group", elements.get_groups), ("material", elements.get_materials)):
            try:
                for target in getter(product):
                    relation(kind, target)
            except Exception as exc:
                warnings.append(f"{identity}: {kind}: {str(exc)[:200]}")
        try:
            level = product if product.is_a("IfcBuildingStorey") else elements.get_container(product, ifc_class="IfcBuildingStorey")
            if level:
                obj["levelId"] = level.GlobalId
                if level != product:
                    relation("containedIn", level)
        except Exception as exc:
            warnings.append(f"{identity}: level: {str(exc)[:200]}")
    return {"schemaVersion": 1, "materialVersion": 1, "coverage": "ifc-products", "inventoryComplete": inventory_complete,
            "propertyCoverage": "supported-ifc-properties",
            "warnings": warnings, "objects": objects, "graph": build_ifc_graph(model)}
