"""Workspace search HTTP routes."""
from fastapi import APIRouter, Depends

from workspace.core import schemas as S
from .dependencies import get_database

router = APIRouter()


@router.post('/buildings/{building_id}/search')
def search_content(building_id: str, body: S.SearchInput, db=Depends(get_database)):
    from workspace.retrieval.search import search
    with db.transaction() as session:
        result = search(session, building_id, body.versionIds, body.question, limit=body.limit,
                      object_ref=body.objectRef.model_dump() if body.objectRef else None,
                      include_notes=body.includeNotes, note_scope=body.noteScope,
                      focus_ref=body.focusRef.model_dump() if body.focusRef else None,
                      structured_query=body.structuredQuery.model_dump(exclude_none=True) if body.structuredQuery is not None else None)
        if 'calculation' in result:
            from workspace.retrieval.answers import calculation_answer
            result['calculationAnswer'] = calculation_answer(result)
        return result
