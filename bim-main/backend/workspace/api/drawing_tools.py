"""Workspace drawing tools HTTP routes."""
import hashlib
import json
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from workspace.core import schemas as S
from workspace.core.db import Entity
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.documents import geometry as drawing_geometry

router = APIRouter()


@router.get('/document-versions/{version_id}/pages/{page}/annotations')
def list_annotations(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        drawing_geometry.page_for(session, version_id, page)
        return [entity_store.serialize(e) for e in entity_store.entities(session, kind='annotation', parent_id=f'{version_id}:{page}')]


@router.post('/document-versions/{version_id}/pages/{page}/annotations', status_code=201)
def add_annotation(version_id: str, page: int, body: S.AnnotationInput, db=Depends(get_database)):
    data = {**body.model_dump(exclude={'entityRevision'}), 'versionId': version_id, 'page': page}
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()
    key = f'{version_id}:{page}:{body.clientId}' if body.clientId else None
    def save(session):
        from workspace.core.history import record_revision
        from workspace.core.history import reject_retired_request
        version, doc = drawing_geometry.page_for(session, version_id, page)
        drawing_geometry.validate_geometry(session, version_id, page, body.geometry)
        if key:
            existing = session.scalar(select(Entity).where(Entity.kind == 'annotation', Entity.building_id == doc.building_id, Entity.request_key == key))
            if existing:
                if existing.request_hash != digest:
                    raise HTTPException(409, 'clientId was reused with different annotation content')
                return entity_store.serialize(existing)
        reject_retired_request(session, doc.building_id, 'annotation', key)
        row = Entity(kind='annotation', building_id=doc.building_id, parent_id=f'{version_id}:{page}',
                     request_key=key, request_hash=digest, data=data)
        session.add(row)
        session.flush()
        record_revision(session, row, 'created')
        return entity_store.serialize(row)
    try:
        with db.transaction() as session:
            return save(session)
    except IntegrityError:
        with db.transaction() as session:
            return save(session)


@router.patch('/annotations/{annotation_id}')
def patch_annotation(annotation_id: str, body: S.AnnotationInput, db=Depends(get_database)):
    if body.entityRevision is None:
        raise HTTPException(422, 'entityRevision is required')
    with db.transaction() as session:
        row = entity_store.entity(session, annotation_id, 'annotation')
        drawing_geometry.validate_geometry(session, row.data['versionId'], row.data['page'], body.geometry)
        return entity_store.serialize(entity_store.mutate(session, row, body.entityRevision, body.model_dump(exclude={'entityRevision'})))


@router.delete('/annotations/{annotation_id}')
@router.delete('/measurements/{annotation_id}')
def delete_annotation(annotation_id: str, entityRevision: int = Query(ge=1), db=Depends(get_database)):
    from workspace.core.history import ensure_baseline
    from workspace.core.history import lock_revision
    from workspace.core.history import record_revision
    with db.transaction() as session:
        row = entity_store.entity(session, annotation_id)
        if row.kind not in ('annotation', 'measurement'):
            raise HTTPException(404, 'Drawing object not found')
        if row.entity_revision != entityRevision:
            raise HTTPException(409, 'Stale entityRevision')
        lock_revision(session, row, entityRevision)
        ensure_baseline(session, row)
        record_revision(session, row, 'deleted', revision=entityRevision + 1)
        deleted = session.execute(__import__('sqlalchemy').delete(Entity).where(Entity.id == row.id, Entity.entity_revision == entityRevision))
        if deleted.rowcount != 1:
            raise HTTPException(409, 'Stale entityRevision')
        return {'ok': True}


@router.get('/document-versions/{version_id}/pages/{page}/calibration')
def get_calibration(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        drawing_geometry.page_for(session, version_id, page)
        row = session.scalar(select(Entity).where(Entity.kind == 'calibration', Entity.parent_id == f'{version_id}:{page}'))
        return entity_store.serialize(row) if row else None


@router.put('/document-versions/{version_id}/pages/{page}/calibration')
def put_calibration(version_id: str, page: int, body: S.CalibrationInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = drawing_geometry.page_for(session, version_id, page)
        drawing_geometry.validate_points(session, version_id, page, body.points)
        span = math.dist(*body.points)
        if span <= 1e-9:
            raise HTTPException(422, 'Calibration points must be distinct')
        data = {**body.model_dump(exclude={'entityRevision'}), 'versionId': version_id, 'page': page,
                'metresPerPoint': body.realLength * {'mm': .001, 'cm': .01, 'm': 1}[body.unit] / span}
        if not math.isfinite(data['metresPerPoint']):
            raise HTTPException(422, 'Calibration scale is outside the finite numeric range')
        row = session.scalar(select(Entity).where(Entity.kind == 'calibration', Entity.parent_id == f'{version_id}:{page}'))
        if row:
            if body.entityRevision is None:
                raise HTTPException(409, 'entityRevision required to replace calibration')
            entity_store.mutate(session, row, body.entityRevision, data)
        else:
            row = Entity(kind='calibration', building_id=doc.building_id, parent_id=f'{version_id}:{page}',
                         request_key=f'{version_id}:{page}', data=data)
            session.add(row)
            session.flush()
        for measurement in entity_store.entities(session, kind='measurement', parent_id=f'{version_id}:{page}'):
            if measurement.data['type'] != 'count':
                measurement.data = {**measurement.data, 'needsRecalculation': True}
                measurement.entity_revision += 1
        return entity_store.serialize(row)


@router.get('/document-versions/{version_id}/pages/{page}/measurements')
def get_measurements(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        drawing_geometry.page_for(session, version_id, page)
        return [entity_store.serialize(e) for e in entity_store.entities(session, kind='measurement', parent_id=f'{version_id}:{page}')]


@router.post('/document-versions/{version_id}/pages/{page}/measurements', status_code=201)
def add_measurement(version_id: str, page: int, body: S.MeasurementInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = drawing_geometry.page_for(session, version_id, page)
        data = drawing_geometry.compute_measurement(session, version_id, page, body.model_dump())
        row = Entity(kind='measurement', building_id=doc.building_id, parent_id=f'{version_id}:{page}', data={**data, 'versionId': version_id, 'page': page})
        session.add(row)
        session.flush()
        return entity_store.serialize(row)


@router.post('/revision-alignments', status_code=201)
def save_alignment(body: S.AlignmentInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, base_doc = drawing_geometry.page_for(session, body.baseVersionId, body.basePage)
        source_refs.scoped_version(session, body.overlayVersionId, base_doc.building_id, model=False)
        drawing_geometry.page_for(session, body.overlayVersionId, body.overlayPage)
        if body.transform is not None:
            transform = body.transform.model_dump()
        else:
            drawing_geometry.validate_points(session, body.baseVersionId, body.basePage, body.basePoints)
            drawing_geometry.validate_points(session, body.overlayVersionId, body.overlayPage, body.overlayPoints)
            a, b = body.basePoints
            c, d = body.overlayPoints
            base_span, overlay_span = math.dist(a, b), math.dist(c, d)
            if min(base_span, overlay_span) < 1e-9:
                raise HTTPException(422, 'Alignment reference points must be distinct')
            scale = base_span / overlay_span
            angle = math.atan2(b[1]-a[1], b[0]-a[0]) - math.atan2(d[1]-c[1], d[0]-c[0])
            x, y = scale*(c[0]*math.cos(angle)-c[1]*math.sin(angle)), scale*(c[0]*math.sin(angle)+c[1]*math.cos(angle))
            transform = {'translation': [a[0]-x, a[1]-y], 'rotation': angle, 'scale': scale}
        data = {**body.model_dump(exclude={'entityRevision'}, exclude_none=True), 'transform': transform}
        try:
            S.finite(data)
        except ValueError:
            raise HTTPException(422, 'Alignment is outside the finite numeric range')
        key = f'{body.baseVersionId}:{body.basePage}:{body.overlayVersionId}:{body.overlayPage}'
        row = session.scalar(select(Entity).where(Entity.kind == 'alignment', Entity.building_id == base_doc.building_id, Entity.request_key == key))
        if row:
            if body.entityRevision is None:
                raise HTTPException(409, 'entityRevision required to replace alignment')
            entity_store.mutate(session, row, body.entityRevision, data)
        else:
            row = Entity(kind='alignment', building_id=base_doc.building_id, request_key=key, data=data)
            session.add(row)
            session.flush()
        return entity_store.serialize(row)


@router.get('/revision-alignments')
def get_alignments(baseVersionId: str, basePage: int = 1, overlayVersionId: str | None = None,
                   overlayPage: int = 1, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = drawing_geometry.page_for(session, baseVersionId, basePage)
        if overlayVersionId:
            source_refs.scoped_version(session, overlayVersionId, doc.building_id, model=False)
        return [entity_store.serialize(e) for e in entity_store.entities(session, doc.building_id, 'alignment')
                if e.data['baseVersionId'] == baseVersionId and e.data['basePage'] == basePage
                and (not overlayVersionId or (e.data['overlayVersionId'] == overlayVersionId and e.data['overlayPage'] == overlayPage))]
