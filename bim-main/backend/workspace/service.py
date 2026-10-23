"""Domain rules shared by HTTP handlers and durable jobs."""
import hashlib
import json
import math
import os
from pathlib import Path
import re

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import defer

from .db import Building, Chunk, Document, Entity, Generation, Job, Page, Version, now, uid
from .schemas import finite


def required(session, cls, object_id):
    row = session.get(cls, object_id)
    if row is None:
        raise HTTPException(404, f'{cls.__name__} not found')
    return row


def entity(session, object_id, kind=None):
    row = required(session, Entity, object_id)
    if kind and row.kind != kind:
        raise HTTPException(404, f'{kind} not found')
    return row


def entities(session, building_id=None, kind=None, parent_id=None):
    query = select(Entity).order_by(Entity.created_at, Entity.id)
    if building_id is not None:
        query = query.where(Entity.building_id == building_id)
    if kind is not None:
        query = query.where(Entity.kind == kind)
    if parent_id is not None:
        query = query.where(Entity.parent_id == parent_id)
    return session.scalars(query).all()


def serialize(row):
    data = {**row.data, 'id': row.id, 'entityRevision': row.entity_revision, 'createdAt': row.created_at}
    if row.kind == 'attachment':
        data.pop('blobPath', None)
    return data


def version_json(row):
    return {'id': row.id, 'documentId': row.document_id, 'revision': row.revision, 'sequence': row.sequence,
            'filename': row.filename, 'sha256': row.sha256, 'pageCount': row.page_count,
            'status': row.status, 'indexStatus': row.index_status, 'indexGenerationId': row.generation_id,
            'createdAt': row.created_at}


def document_json(session, row):
    versions = session.scalars(select(Version).options(defer(Version.manifest)).where(Version.document_id == row.id).order_by(Version.sequence)).all()
    return {'id': row.id, 'title': row.title, 'kind': row.kind, 'discipline': row.discipline,
            'levelId': row.level_id, 'currentVersionId': row.current_version_id, 'entityRevision': row.entity_revision,
            'planPages': [serialize(link) for link in entities(session, row.building_id, 'planPage', row.id)],
            'versions': [version_json(v) for v in versions]}


def job_json(row, report_details=True):
    result = row.result
    if not report_details and row.type == 'report-analysis' and result and result.get('reportAnalysis'):
        report = result['reportAnalysis']
        # Workspace polling must not repeatedly transfer every report's full text.
        result = {**result, 'reportAnalysis': {**report, 'detailsOmitted': True,
                  'coverage': {**report['coverage'], 'documents': []}}}
    return {'id': row.id, 'type': row.type, 'status': row.status, 'step': row.step,
            'attempts': row.attempts, 'error': row.error, 'result': result, 'createdAt': row.created_at}


def issue_json(session, row):
    from .analysis_placement import legacy_issue_location
    return {**serialize(row), 'analysisLocation': legacy_issue_location(session, row),
            'attachments': [serialize(a) for a in entities(session, kind='attachment', parent_id=row.id)]}


def proposal_json(session, row):
    from .analysis_placement import proposal_location
    location = proposal_location(session, row)
    return {**serialize(row), 'location': location, 'placementStatus': 'placed' if location else 'unplaced'}


def scoped_version(session, version_id, building_id, model=None):
    version = required(session, Version, version_id)
    document = required(session, Document, version.document_id)
    if document.building_id != building_id:
        raise HTTPException(404, 'Version not found in building')
    if model is not None and (document.kind == 'model') != model:
        raise HTTPException(422, 'Incorrect version kind')
    return version


def page_for(session, version_id, page):
    version = required(session, Version, version_id)
    doc = required(session, Document, version.document_id)
    if doc.kind == 'model' or page < 1 or page > version.page_count:
        raise HTTPException(422, 'Page does not exist in this version')
    return version, doc


def validate_location(session, building_id, location):
    if location is None:
        return
    finite(location)
    if location['kind'] == 'drawing':
        version = scoped_version(session, location['versionId'], building_id, model=False)
        page_for(session, version.id, location['page'])
        validate_points(session, version.id, location['page'], [location['point']])
    else:
        version = scoped_version(session, location['modelVersionId'], building_id, model=True)
        if version.status != 'ready' or not version.manifest:
            raise HTTPException(409, 'Model must be ready before storing a location')
        from .model_generations import model_generation
        generation, manifest = model_generation(session, version, location.get('indexGenerationId'))
        location['indexGenerationId'] = generation.id
        for visible in location.get('visibleModelVersionIds', []):
            scoped_version(session, visible, building_id, model=True)
        if location.get('objectId'):
            ids = {obj['id'] for obj in manifest.get('objects', [])}
            if location['objectId'] not in ids:
                raise HTTPException(422, 'Object is not in model version')
        camera = location.get('camera')
        if camera:
            distance = math.dist(camera['eye'], camera['look'])
            up_length = math.sqrt(sum(v * v for v in camera['up']))
            direction = [camera['look'][i] - camera['eye'][i] for i in range(3)]
            up = camera['up']
            cross = [direction[1]*up[2]-direction[2]*up[1], direction[2]*up[0]-direction[0]*up[2], direction[0]*up[1]-direction[1]*up[0]]
            if distance < 1e-9 or up_length < 1e-9 or math.sqrt(sum(v*v for v in cross)) < 1e-9:
                raise HTTPException(422, 'Camera requires distinct eye/look and a nonparallel, nonzero up vector')


def validate_sources(session, building_id, sources):
    for source in sources:
        if source.get('kind') == 'visual':
            from .visual_context import required as visual_context
            visual_context(session, source['visualContextId'], building_id)
            continue
        if source.get('kind') == 'entityRevision':
            from .history import scoped_revision
            if source['buildingId'] != building_id:
                raise HTTPException(404, 'Source not found in building')
            revision = scoped_revision(session, building_id, source['entityId'], source['entityRevision'])
            if revision.kind != source['entityKind']:
                raise HTTPException(422, 'Source entity kind does not match revision')
            continue
        if source.get('kind') == 'model':
            from .model_generations import model_generation
            version = scoped_version(session, source['versionId'], building_id, model=True)
            if version.document_id != source['documentId']:
                raise HTTPException(422, 'Source model and version do not match')
            if not source.get('indexGenerationId'):
                raise HTTPException(422, 'New model sources require an exact indexGenerationId')
            _, manifest = model_generation(session, version, source['indexGenerationId'])
            from .model_index import semantic_index
            if source.get('objectId') and not any(obj['id'] == source['objectId'] for obj in semantic_index(manifest)['objects']):
                raise HTTPException(422, 'Source object is not in model generation')
            if source.get('objectId'):
                source['renderable'] = any(obj['id'] == source['objectId'] for obj in manifest.get('objects', []))
                if not source['renderable']:
                    source.pop('point', None)
            continue
        version = scoped_version(session, source['versionId'], building_id, model=False)
        if version.document_id != source['documentId']:
            raise HTTPException(422, 'Source document and version do not match')
        page_for(session, version.id, source['page'])
        if source.get('indexGenerationId'):
            generation = required(session, Generation, source['indexGenerationId'])
            if generation.version_id != version.id or generation.status != 'ready':
                raise HTTPException(422, 'Source generation does not match a ready version index')
        if source.get('chunkId'):
            chunk = required(session, Chunk, source['chunkId'])
            if chunk.version_id != version.id or chunk.page != source['page']:
                raise HTTPException(422, 'Source chunk does not match version/page')
            if source.get('indexGenerationId') and source['indexGenerationId'] != chunk.generation_id:
                raise HTTPException(422, 'Source generation does not match chunk')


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


def mutate(session, row, revision, patch, operation='updated'):
    if revision != row.entity_revision:
        raise HTTPException(409, 'Stale entityRevision; reload before saving')
    from .history import TRACKED_KINDS, ensure_baseline, lock_revision, record_revision
    if row.kind in TRACKED_KINDS:
        lock_revision(session, row, revision)
    ensure_baseline(session, row)
    data = {**row.data, **patch}
    finite(data)
    result = session.execute(update(Entity).where(Entity.id == row.id, Entity.entity_revision == revision)
                             .values(data=data, entity_revision=revision+1).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        raise HTTPException(409, 'Concurrent change; reload before saving')
    session.expire(row)
    session.refresh(row)
    record_revision(session, row, operation)
    return row


def create_issue(session, building_id, data):
    # Serialize request-key lookup with creation and its journal publication.
    # Otherwise a concurrent create can publish history after our lookup and be
    # mistaken for a retired request before the uniqueness retry is reached.
    session.execute(update(Building).where(Building.id == building_id).values(name=Building.name))
    required(session, Building, building_id)
    key = data['createRequestId']
    from copy import deepcopy
    request_data = deepcopy(data)
    if request_data.get('location') and request_data['location'].get('indexGenerationId') is None:
        request_data['location'].pop('indexGenerationId', None)
    canonical = json.dumps(request_data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    existing = session.scalar(select(Entity).where(Entity.building_id == building_id, Entity.kind == 'issue', Entity.request_key == key))
    if existing:
        if existing.request_hash != digest:
            raise HTTPException(409, 'createRequestId was already used with different content')
        return existing
    data = deepcopy(data)
    validate_location(session, building_id, data.get('location'))
    validate_sources(session, building_id, data.get('sources', []))
    from .history import reject_retired_request
    reject_retired_request(session, building_id, 'issue', key)
    row = Entity(building_id=building_id, kind='issue', request_key=key, request_hash=digest, data=data)
    session.add(row)
    session.flush()
    from .history import record_revision
    record_revision(session, row, 'created')
    return row


def queue_job(session, building_id, job_type, payload):
    job = Job(building_id=building_id, type=job_type, payload=payload)
    session.add(job)
    session.flush()
    return job


async def store_upload(database, upload, publish=True):
    """Stream an original into a fresh immutable path; never replace by filename."""
    blob_id = uid()
    folder = database.root / 'blobs' / blob_id[:2]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / blob_id
    digest = hashlib.sha256()
    total = 0
    limit = int(os.getenv('WORKSPACE_MAX_UPLOAD_MB', '100')) * 1024 * 1024
    try:
        with path.open('xb') as target:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > limit:
                    raise HTTPException(413, 'File exceeds configured upload limit')
                digest.update(chunk)
                target.write(chunk)
            target.flush()
            os.fsync(target.fileno())
        if not total:
            raise HTTPException(422, 'Empty file')
        if publish:
            from .blobstore import blobs
            blobs(database).publish(str(path.relative_to(database.root)))
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return str(path.relative_to(database.root)), digest.hexdigest(), total


def add_version(session, document, filename, blob_path, digest, revision=''):
    # Acquiring the document write lock serializes sequence allocation on both DBs.
    session.execute(update(Document).where(Document.id == document.id).values(entity_revision=Document.entity_revision + 1))
    from sqlalchemy import func
    sequence = (session.scalar(select(func.max(Version.sequence)).where(Version.document_id == document.id)) or 0) + 1
    version = Version(document_id=document.id, sequence=sequence, revision=revision or f'R{sequence}',
                      filename=filename, blob_path=blob_path, sha256=digest)
    session.add(version)
    session.flush()
    job = queue_job(session, document.building_id, 'model-conversion' if document.kind == 'model' else 'pdf-index', {'versionId': version.id})
    version.active_job_id = job.id
    return version, job


def chat_scope(session, building_id, version_ids):
    """Resolve exact ready revisions across documents and models for one request."""
    if version_ids is None:
        documents = session.scalars(select(Document).where(Document.building_id == building_id, Document.archived == 0).order_by(Document.id)).all()
        version_ids = [doc.current_version_id for doc in documents if doc.current_version_id
                       and (version := session.get(Version, doc.current_version_id)) is not None
                       and version.status == 'ready' and version.generation_id
                       and (generation := session.get(Generation, version.generation_id)) is not None
                       and generation.version_id == version.id and generation.status == 'ready']
    result = list(dict.fromkeys(version_ids))
    for version_id in result:
        version = scoped_version(session, version_id, building_id)
        if required(session, Document, version.document_id).archived:
            raise HTTPException(404, 'Version not found in active building content')
    return result


def _lexical_score(text, terms):
    words = re.findall(r'[\wÅÄÖåäö-]{2,}', text.lower())
    return sum(min(words.count(term), 3) for term in terms)


def _model_center(bounds):
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 6:
        return None
    if not all(isinstance(value, (int, float)) and math.isfinite(value) for value in bounds):
        return None
    if any(bounds[axis] > bounds[axis + 3] for axis in range(3)):
        return None
    return [bounds[axis] / 2 + bounds[axis + 3] / 2 for axis in range(3)]


def _property_lines(value, prefix=''):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _property_lines(item, f'{prefix}.{key}' if prefix else str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _property_lines(item, f'{prefix}[{index}]')
    else:
        yield f'{prefix}: {str(value)[:300]}'


def _model_results(document, version, terms, limit, manifest=None, object_id=None, generation_id=None):
    manifest = manifest if manifest is not None else version.manifest or {}
    point = _model_center(manifest.get('bounds'))
    objects = manifest.get('objects') or []
    levels = manifest.get('levels')
    level_names = {level['id']: level.get('name') or level['id'] for level in levels or []}
    counts = {}
    for obj in objects:
        kind = obj.get('type') or 'Okänd objekttyp'
        counts[kind] = counts.get(kind, 0) + 1
    summary = [f'Modellöversikt: {document.title}.']
    if manifest.get('demo') or manifest.get('isDemo'):
        summary.append('Syntetisk demomodell.')
    if manifest.get('provisional'):
        summary.append('Preliminär modell, inte verifierad relationshandling.')
    if levels is None:
        summary.append('Uppgift om våningsplan saknas i modellmetadata.')
    else:
        summary.append(f'Antal registrerade IFC-våningsplan (våningar) i modellen: {len(levels)}. Detta är modellens metadata, inte ett verifierat totalantal för byggnaden.')
    summary.append(f'Antal objekt med konverterad geometri: {len(objects)}.')
    summary.extend(f'Objekttyp {kind}: {count}.' for kind, count in sorted(counts.items()))
    summary.extend(f"Våningsplan: {level.get('name') or level['id']}; höjd: {level.get('elevation', 'okänd')} m." for level in levels or [])
    summary_text = '\n'.join(summary)
    base = {'kind': 'model', 'documentId': document.id, 'versionId': version.id,
            'filename': version.filename, 'title': document.title, 'revision': version.revision,
            'indexGenerationId': generation_id or version.generation_id}
    if point is not None:
        base['point'] = point
    results = []
    for obj in objects:
        if object_id is not None and obj['id'] != object_id:
            continue
        heading = f"Objekt: {obj.get('name') or obj['id']}\nIFC-typ: {obj.get('type') or 'okänd'}\nObjekt-ID: {obj['id']}\nVåningsplan: {level_names.get(obj.get('levelId'), 'okänt')}"
        score = _lexical_score(heading, terms) + (1 if object_id is not None else 0)
        matched_properties = []
        for line in _property_lines(obj.get('properties') or {}):
            line_score = _lexical_score(line, terms)
            if line_score or object_id is not None:
                score += line_score
                matched_properties.append((line_score, line))
        if score:
            matched_properties.sort(key=lambda item: -item[0])
            excerpt = heading + '\n' + '\n'.join(line for _, line in matched_properties[:12])
            source = {**base, 'objectId': obj['id'], 'excerpt': excerpt[:1200]}
            object_point = _model_center(obj.get('bounds'))
            if object_point is not None:
                source['point'] = object_point
            else:
                source.pop('point', None)
            results.append((score, source))
            results.sort(key=lambda pair: (-pair[0], pair[1]['objectId']))
            del results[limit:]
    summary_score = _lexical_score(summary_text, terms)
    if summary_score and object_id is None:
        # Keep the count/level overview ahead of this model's object excerpts.
        results.append((max(summary_score, results[0][0] + 1 if results else 0), {**base, 'excerpt': summary_text[:2400]}))
    return results


def retrieve(session, building_id, version_ids, question, limit=6, **options):
    from .search import search
    return search(session, building_id, version_ids, question, limit=limit, **options)['results']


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
