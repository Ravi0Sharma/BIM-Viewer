"""Review snapshots are building-scoped; clients cannot supply result membership."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import select

from workspace.core import entities
from workspace.core.db import Building, Entity
from workspace.core.schemas import Input, ObjectRef, StructuredQuery
from workspace.retrieval import reviews
from .dependencies import get_database

router = APIRouter()


class ModelLevel(Input):
    versionId: str
    indexGenerationId: str
    levelId: str


class ReviewQuery(StructuredQuery):
    # Review membership currently supports product filters, not context nodes.
    graph: None = None
    modelLevels: list[ModelLevel] | None = Field(default=None, max_length=200)


class ReviewInput(Input):
    question: str = Field(min_length=1, max_length=30000)
    versionIds: list[str] | None = None
    generations: dict[str, str] | None = None
    objectRef: ObjectRef | None = None
    query: ReviewQuery | None = None


class SaveReview(Input):
    title: str = Field(min_length=1, max_length=200)
    entityRevision: int = Field(ge=1)


@router.post('/buildings/{building_id}/object-reviews', status_code=201)
def prepare_review(building_id: str, body: ReviewInput, db=Depends(get_database)):
    with db.transaction() as session:
        return reviews.page(reviews.prepare(session, building_id, body))


@router.get('/buildings/{building_id}/object-reviews')
def list_reviews(building_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entities.required(session, Building, building_id)
        # Do not fetch large snapshots just to populate the saved-review picker.
        rows = session.execute(select(Entity.id, Entity.data['title'].as_string(), Entity.created_at)
            .where(Entity.kind == 'object-review', Entity.building_id == building_id,
                   Entity.data['title'].as_string().is_not(None)).order_by(Entity.created_at.desc())).all()
        return [{'id': id, 'title': title, 'createdAt': created} for id, title, created in rows]


@router.get('/buildings/{building_id}/object-reviews/{review_id}')
def get_review(building_id: str, review_id: str, offset: int = Query(default=0, ge=0), db=Depends(get_database)):
    with db.transaction() as session:
        return reviews.page(reviews.required_review(session, building_id, review_id), offset)


@router.get('/buildings/{building_id}/object-reviews/{review_id}/members')
def review_members(building_id: str, review_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        row = reviews.required_review(session, building_id, review_id)
        return [{key: item[key] for key in ('versionId', 'indexGenerationId', 'objectId')}
                for item in row.data['rows']]


@router.get('/buildings/{building_id}/object-reviews/{review_id}/objects/{index}')
def review_object(building_id: str, review_id: str, index: int, db=Depends(get_database)):
    if index < 0:
        raise HTTPException(404, 'Objektet finns inte i granskningen.')
    with db.transaction() as session:
        return reviews.details(session, reviews.required_review(session, building_id, review_id), index)


@router.patch('/buildings/{building_id}/object-reviews/{review_id}')
def save_review(building_id: str, review_id: str, body: SaveReview, db=Depends(get_database)):
    if not body.title.strip():
        raise HTTPException(422, 'Ange ett namn på granskningen.')
    with db.transaction() as session:
        row = reviews.required_review(session, building_id, review_id)
        if row.data.get('clarification'):
            raise HTTPException(422, 'Tillämpa tydliga filter före sparning.')
        entities.mutate(session, row, body.entityRevision, {'title': body.title.strip()})
        return reviews.page(row)
