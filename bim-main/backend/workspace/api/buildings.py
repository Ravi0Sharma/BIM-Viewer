"""Workspace buildings HTTP routes."""
from fastapi import APIRouter, Depends
from sqlalchemy import select

from ..db import Building, Document, Job
from .. import schemas as S
from .. import service as D
from .dependencies import get_database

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
        building = D.required(session, Building, building_id)
        documents = session.scalars(select(Document).where(Document.building_id == building_id, Document.archived == 0)).all()
        return {'building': {'id': building.id, 'name': building.name}, 'levels': building.levels,
                'documents': [D.document_json(session, d) for d in documents if d.kind != 'model'],
                'models': [D.document_json(session, d) for d in documents if d.kind == 'model'],
                'issues': [D.issue_json(session, e) for e in D.entities(session, building_id, 'issue')],
                'conversations': [D.serialize(e) for e in D.entities(session, building_id, 'conversation')],
                'jobs': [D.job_json(j, report_details=False) for j in session.scalars(select(Job).where(Job.building_id == building_id).order_by(Job.created_at.desc()).limit(100))]}
