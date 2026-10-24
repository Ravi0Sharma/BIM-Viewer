"""Workspace drawing tools HTTP routes."""
import hashlib
import json
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..db import Entity
from .. import schemas as S
from .. import service as D
from .dependencies import get_database

router = APIRouter()


@router.get('/document-versions/{version_id}/pages/{page}/annotations')
def list_annotations(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        D.page_for(session, version_id, page)
        return [D.serialize(e) for e in D.entities(session, kind='annotation', parent_id=f'{version_id}:{page}')]


@router.post('/document-versions/{version_id}/pages/{page}/annotations', status_code=201)
def add_annotation(version_id: str, page: int, body: S.AnnotationInput, db=Depends(get_database)):
    data = {**body.model_dump(exclude={'entityRevision'}), 'versionId': version_id, 'page': page}
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()
    key = f'{version_id}:{page}:{body.clientId}' if body.clientId else None
    def save(session):
        from ..history import record_revision, reject_retired_request
        version, doc = D.page_for(session, version_id, page)
        D.validate_geometry(session, version_id, page, body.geometry)
        if key:
            existing = session.scalar(select(Entity).where(Entity.kind == 'annotation', Entity.building_id == doc.building_id, Entity.request_key == key))
            if existing:
                if existing.request_hash != digest:
                    raise HTTPException(409, 'clientId was reused with different annotation content')
                return D.serialize(existing)
        reject_retired_request(session, doc.building_id, 'annotation', key)
        row = Entity(kind='annotation', building_id=doc.building_id, parent_id=f'{version_id}:{page}',
                     request_key=key, request_hash=digest, data=data)
        session.add(row)
        session.flush()
        record_revision(session, row, 'created')
        return D.serialize(row)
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
        row = D.entity(session, annotation_id, 'annotation')
        D.validate_geometry(session, row.data['versionId'], row.data['page'], body.geometry)
        return D.serialize(D.mutate(session, row, body.entityRevision, body.model_dump(exclude={'entityRevision'})))


@router.delete('/annotations/{annotation_id}')
@router.delete('/measurements/{annotation_id}')
def delete_annotation(annotation_id: str, entityRevision: int = Query(ge=1), db=Depends(get_database)):
    from ..history import ensure_baseline, lock_revision, record_revision
    with db.transaction() as session:
        row = D.entity(session, annotation_id)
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
        D.page_for(session, version_id, page)
        row = session.scalar(select(Entity).where(Entity.kind == 'calibration', Entity.parent_id == f'{version_id}:{page}'))
        return D.serialize(row) if row else None


@router.put('/document-versions/{version_id}/pages/{page}/calibration')
def put_calibration(version_id: str, page: int, body: S.CalibrationInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = D.page_for(session, version_id, page)
        D.validate_points(session, version_id, page, body.points)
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
            D.mutate(session, row, body.entityRevision, data)
        else:
            row = Entity(kind='calibration', building_id=doc.building_id, parent_id=f'{version_id}:{page}',
                         request_key=f'{version_id}:{page}', data=data)
            session.add(row)
            session.flush()
        for measurement in D.entities(session, kind='measurement', parent_id=f'{version_id}:{page}'):
            if measurement.data['type'] != 'count':
                measurement.data = {**measurement.data, 'needsRecalculation': True}
                measurement.entity_revision += 1
        return D.serialize(row)


@router.get('/document-versions/{version_id}/pages/{page}/measurements')
def get_measurements(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        D.page_for(session, version_id, page)
        return [D.serialize(e) for e in D.entities(session, kind='measurement', parent_id=f'{version_id}:{page}')]


@router.post('/document-versions/{version_id}/pages/{page}/measurements', status_code=201)
def add_measurement(version_id: str, page: int, body: S.MeasurementInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = D.page_for(session, version_id, page)
        data = D.compute_measurement(session, version_id, page, body.model_dump())
        row = Entity(kind='measurement', building_id=doc.building_id, parent_id=f'{version_id}:{page}', data={**data, 'versionId': version_id, 'page': page})
        session.add(row)
        session.flush()
        return D.serialize(row)


@router.post('/revision-alignments', status_code=201)
def save_alignment(body: S.AlignmentInput, db=Depends(get_database)):
    with db.transaction() as session:
        _, base_doc = D.page_for(session, body.baseVersionId, body.basePage)
        D.scoped_version(session, body.overlayVersionId, base_doc.building_id, model=False)
        D.page_for(session, body.overlayVersionId, body.overlayPage)
        if body.transform is not None:
            transform = body.transform.model_dump()
        else:
            D.validate_points(session, body.baseVersionId, body.basePage, body.basePoints)
            D.validate_points(session, body.overlayVersionId, body.overlayPage, body.overlayPoints)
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
            D.mutate(session, row, body.entityRevision, data)
        else:
            row = Entity(kind='alignment', building_id=base_doc.building_id, request_key=key, data=data)
            session.add(row)
            session.flush()
        return D.serialize(row)


@router.get('/revision-alignments')
def get_alignments(baseVersionId: str, basePage: int = 1, overlayVersionId: str | None = None,
                   overlayPage: int = 1, db=Depends(get_database)):
    with db.transaction() as session:
        _, doc = D.page_for(session, baseVersionId, basePage)
        if overlayVersionId:
            D.scoped_version(session, overlayVersionId, doc.building_id, model=False)
        return [D.serialize(e) for e in D.entities(session, doc.building_id, 'alignment')
                if e.data['baseVersionId'] == baseVersionId and e.data['basePage'] == basePage
                and (not overlayVersionId or (e.data['overlayVersionId'] == overlayVersionId and e.data['overlayPage'] == overlayPage))]
