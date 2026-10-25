"""Workspace buildings HTTP routes."""
from fastapi import APIRouter, Depends
from sqlalchemy import select

from workspace.core import schemas as S
from workspace.core.db import Building
from workspace.core.db import Document
from workspace.core.db import Job
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.documents import versions as document_versions
from workspace.issues import service as issue_service
from workspace.jobs import status as job_status

router = APIRouter()


@router.get('/buildings')
def list_buildings(db=Depends(get_database)):
    with db.transaction() as session:
        return [{'id': b.id, 'name': b.name, 'levels': b.levels} for b in session.scalars(select(Building).order_by(Building.created_at))]


@router.post('/buildings', status_code=201)
def create_building(body: S.BuildingInput, db=Depends(get_database)):
    with db.transaction() as session:
        row = Building(name=body.name, levels=body.levels)
        session.add(row)
        session.flush()
        return {'id': row.id, 'name': row.name, 'levels': row.levels}


@router.get('/buildings/{building_id}/workspace')
def workspace(building_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        building = entity_store.required(session, Building, building_id)
        documents = session.scalars(select(Document).where(Document.building_id == building_id, Document.archived == 0)).all()
        return {'building': {'id': building.id, 'name': building.name}, 'levels': building.levels,
                'documents': [document_versions.document_json(session, d) for d in documents if d.kind != 'model'],
                'models': [document_versions.document_json(session, d) for d in documents if d.kind == 'model'],
                'issues': [issue_service.issue_json(session, e) for e in entity_store.entities(session, building_id, 'issue')],
                'conversations': [entity_store.serialize(e) for e in entity_store.entities(session, building_id, 'conversation')],
                'jobs': [job_status.job_json(j, report_details=False) for j in session.scalars(select(Job).where(Job.building_id == building_id).order_by(Job.created_at.desc()).limit(100))]}
