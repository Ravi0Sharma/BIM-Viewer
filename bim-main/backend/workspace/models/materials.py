"""Material quantities on IFC products. Preserve repeated layers in IFC order."""
import math


def _measure(properties, names, unit):
    for name in names:
        rows = [p for p in properties if p['path'].casefold() == name.casefold()]
        if rows:
            value = rows[0]['siValue']
            if len(rows) == 1 and rows[0]['siUnit'] == unit and value is not None and value >= 0:
                return value, rows[0]['path']
            break  # A conflicting or untyped higher-priority quantity cannot be bypassed.
    return None, None


def _association(product):
    import ifcopenshell.util.element as elements

    for owner in (product, elements.get_type(product)):
        associations = [rel for rel in getattr(owner, 'HasAssociations', ())
                        if rel.is_a('IfcRelAssociatesMaterial')]
        if associations:
            if len(associations) != 1:
                return None, None
            return associations[0], owner
    return None, None


def _constituent_layers(product, target, properties, kind):
    """Some IFC4 exporters pair constituents with named Layer quantities, not ordered layers."""
    parts = target.MaterialConstituents or ()
    names = {part.Name for part in parts if part.Name}
    if not names or len(names) != len(parts):
        return []
    widths = {}
    for relation in product.IsDefinedBy:
        definition = getattr(relation, 'RelatingPropertyDefinition', None)
        if not definition or not definition.is_a('IfcElementQuantity') or definition.Name not in (
                'BaseQuantities', f'Qto_{kind}BaseQuantities'):
            continue
        for quantity in definition.Quantities:
            if not quantity.is_a('IfcPhysicalComplexQuantity') or quantity.Discrimination != 'Layer':
                continue
            if quantity.Name in widths or sum(child.Name == 'Width' and child.is_a('IfcQuantityLength')
                                              for child in quantity.HasQuantities) != 1:
                return []
            path = f'{definition.Name}.{quantity.Name}.Width'
            width, _ = _measure(properties, [path], 'm')
            if not width:
                return []
            widths[quantity.Name] = width
    if set(widths) != names:
        return []
    return [(part.Material, part, widths[part.Name]) for part in parts]


def material_quantities(product, properties, length_scale):
    """Only distribute a common face over ordered wall/slab/covering layers."""
    relation, owner = _association(product)
    if not relation:
        return {'status': 'unknown', 'layers': []}
    target = relation.RelatingMaterial
    info = {'relationId': relation.id(), 'assignmentId': target.id(),
            'inherited': owner != product, 'status': 'unknown', 'layers': []}
    usage = target.is_a('IfcMaterialLayerSetUsage')
    if usage:
        info.update(direction=target.LayerSetDirection, sense=target.DirectionSense)
        target = target.ForLayerSet
    kind = product.is_a()[3:].removesuffix('StandardCase').removesuffix('ElementedCase')
    if target.is_a('IfcMaterialLayerSet'):
        parts = [(layer.Material, layer, layer.LayerThickness * length_scale
                  if length_scale and layer.LayerThickness is not None else None) for layer in target.MaterialLayers]
        info['status'] = 'layered'
    elif target.is_a('IfcMaterial'):
        parts = [(target, None, None)]
        info['status'] = 'single'
    elif target.is_a('IfcMaterialConstituentSet'):
        parts = _constituent_layers(product, target, properties, kind)
        if not parts:
            return info
        info['status'] = 'constituents'
    else:
        # Lists and profiles are not full-face layers.
        return info

    def quantity(name, fallback, unit):
        paths = [f'Qto_{kind}BaseQuantities.{name}',
            'BaseQuantities.' + name, 'PSet_Revit_Dimensions.' + fallback]
        return _measure(properties, paths, unit)

    area, area_path = None, None
    if kind in ('Wall', 'Slab', 'Covering', 'Plate'):
        area, area_path = quantity('NetSideArea' if kind == 'Wall' else 'NetArea', 'Area', 'm2')
    volume, volume_path = quantity('NetVolume', 'Volume', 'm3') if len(parts) == 1 else (None, None)
    if usage and info['direction'] != ('AXIS2' if kind == 'Wall' else 'AXIS3'):
        area, area_path = None, None
    if area_path:
        info.update(areaSource=area_path, netArea=area_path.casefold().endswith(('.netsidearea', '.netarea')))
    if volume_path:
        info['volumeSource'] = volume_path
    info['hasOpenings'] = bool(getattr(product, 'HasOpenings', ()))
    for material, layer, thickness in parts:
        if thickness is not None and (not math.isfinite(thickness) or thickness <= 0):
            thickness = None
        layer_volume, method = volume, 'ifc' if volume is not None else 'unknown'
        if volume is None and area is not None and thickness and math.isfinite(area * thickness):
            layer_volume, method = area * thickness, 'area-times-thickness'
        info['layers'].append({
            'materialId': material.id() if material else None, 'name': material.Name if material else None,
            'layerId': layer.id() if layer else None, 'thicknessM': thickness,
            'areaM2': area, 'areaMethod': ('ifc' if len(parts) == 1 else 'common-face') if area_path else 'unknown',
            'volumeM3': layer_volume, 'volumeMethod': method})
    return info
