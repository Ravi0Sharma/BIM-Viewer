"""Workspace documents geometry."""
import math

from fastapi import HTTPException
from sqlalchemy import select

from workspace.core import entities as entity_store
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.core.schemas import finite


def page_for(session, version_id, page):
    version = entity_store.required(session, Version, version_id)
    doc = entity_store.required(session, Document, version.document_id)
    if doc.kind == 'model' or page < 1 or page > version.page_count:
        raise HTTPException(422, 'Page does not exist in this version')
    return version, doc


def validate_points(session, version_id, page, points):
    finite(points)
    metadata = session.scalar(select(Page).where(Page.version_id == version_id, Page.number == page))
    if not metadata:
        raise HTTPException(422, 'Page metadata is not ready')
    width, height = metadata.metadata_json['width'], metadata.metadata_json['height']
    for point in points:
        if len(point) != 2 or not all(isinstance(x, (float, int)) for x in point):
            raise HTTPException(422, 'Point must be [x,y]')
        if not (0 <= point[0] <= width and 0 <= point[1] <= height):
            raise HTTPException(422, 'Point is outside the unrotated page bounds')


def validate_geometry(session, version_id, page, geometry):
    finite(geometry)
    if 'points' in geometry:
        if not geometry['points'] or len(geometry['points']) > 10000:
            raise HTTPException(422, 'Geometry requires 1–10000 points')
        validate_points(session, version_id, page, geometry['points'])
    elif 'point' in geometry:
        validate_points(session, version_id, page, [geometry['point']])
    elif all(k in geometry for k in ('x', 'y', 'width', 'height')):
        x, y, w, h = (geometry[k] for k in ('x', 'y', 'width', 'height'))
        if w < 0 or h < 0:
            raise HTTPException(422, 'Rectangle dimensions must be nonnegative')
        validate_points(session, version_id, page, [[x, y], [x+w, y+h]])
    else:
        raise HTTPException(422, 'Geometry needs points, point, or x/y/width/height')


def compute_measurement(session, version_id, page, data):
    points = data['points']
    validate_points(session, version_id, page, points)
    measure_type = data['type']
    if measure_type == 'count':
        return {**data, 'value': len(points), 'unit': 'st', 'calibrationRevision': None, 'needsRecalculation': False}
    minimum = 3 if measure_type in ('area', 'perimeter') else 2
    if len(points) < minimum:
        raise HTTPException(422, f'{measure_type} requires at least {minimum} points')
    calibration = session.scalar(select(Entity).where(Entity.kind == 'calibration', Entity.parent_id == f'{version_id}:{page}'))
    if not calibration:
        raise HTTPException(422, 'Calibrate this page before measuring real distances')
    if data.get('calibrationRevision') not in (None, calibration.entity_revision):
        raise HTTPException(409, 'Calibration changed; reload before measuring')
    factor = calibration.data['metresPerPoint']
    if measure_type == 'area':
        if factor > 1e150:
            raise HTTPException(422, 'Calibrated area exceeds the finite numeric range')
        value = abs(sum(points[i][0]*points[(i+1) % len(points)][1] - points[(i+1) % len(points)][0]*points[i][1] for i in range(len(points)))) / 2 * factor**2
    else:
        value = sum(math.dist(a, b) for a, b in zip(points, points[1:])) * factor
        if measure_type == 'perimeter':
            value += math.dist(points[-1], points[0]) * factor
    if not math.isfinite(value):
        raise HTTPException(422, 'Measurement exceeds the finite numeric range')
    return {**data, 'value': value, 'unit': 'm²' if measure_type == 'area' else 'm',
            'calibrationRevision': calibration.entity_revision, 'needsRecalculation': False}
