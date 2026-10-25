"""Bind measured IFC findings to their frozen source object, never to the open view."""
import math

from fastapi import HTTPException

from workspace.core import references as source_refs
from workspace.core.db import Entity
from workspace.core.db import Job


def analysis_location(session, building_id, finding):


    if finding.get('method') not in ('ifcopenshell-triangle-intersection', 'ifc-connected-port-origins'):
        return None
    sources, points = finding.get('sources', []), finding.get('points', [])
    if not sources or not points:
        return None
    source, point = sources[0], points[0]
    if (source.get('kind') != 'model' or not source.get('objectId') or not source.get('indexGenerationId')
            or not isinstance(point, list) or len(point) != 3
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in point)):
        return None
    location = {'kind': 'model', 'modelVersionId': source['versionId'],
                'indexGenerationId': source['indexGenerationId'], 'objectId': source['objectId'],
                'point': list(point), 'visibleModelVersionIds': [source['versionId']], 'filters': {}}
    try:
        source_refs.validate_sources(session, building_id, [dict(source)])
        source_refs.validate_location(session, building_id, location)
    except HTTPException:
        # Unavailable historical geometry must remain unplaced, not use latest.
        return None
    return location


def proposal_location(session, proposal):
    if proposal.data.get('location') or proposal.data.get('placementReviewed'):
        return proposal.data.get('location')
    job = session.get(Job, proposal.parent_id)
    if not job or job.building_id != proposal.building_id or job.type != 'model-analysis':
        return None
    return analysis_location(session, proposal.building_id, proposal.data)


def legacy_issue_location(session, issue):
    if issue.data.get('location') or issue.data.get('analysisPlacementDisabled'):
        return None
    key = issue.request_key or ''
    if not key.startswith('proposal:'):
        return None
    proposal = session.get(Entity, key.removeprefix('proposal:'))
    if (not proposal or proposal.kind != 'proposal' or proposal.building_id != issue.building_id
            or proposal.data.get('issueId') != issue.id or proposal.data.get('status') != 'accepted'):
        return None
    return proposal_location(session, proposal)
