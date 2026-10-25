"""Workspace chat HTTP routes."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import update

from workspace.core import schemas as S
from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Entity
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.chat import visual_context as V, workflow
from workspace.chat.recovery import recover_stale_messages

router = APIRouter()


@router.post('/buildings/{building_id}/visual-context', status_code=201)
def create_visual_context(building_id: str, body: S.VisualContextInput, db=Depends(get_database)):
    with db.transaction() as session:
        # Serialize capture keys like message request keys, including lost responses.
        session.execute(update(Building).where(Building.id == building_id).values(name=Building.name))
        return V.create(session, db, building_id, body)


@router.get('/visual-context/{context_id}')
def visual_context(context_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        return V.public(V.required(session, context_id))


@router.get('/visual-context/{context_id}/image')
def visual_image(context_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        row = V.required(session, context_id)
        path = blobs(db).path(row.data['blobPath'], row.data['image']['sha256'])
    return FileResponse(path, media_type='image/png', headers={'Cache-Control': 'private, immutable'})


@router.post('/buildings/{building_id}/conversations', status_code=201)
def create_conversation(building_id: str, body: S.ConversationInput, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        row = Entity(kind='conversation', building_id=building_id, data={'title': body.title})
        session.add(row)
        session.flush()
        return entity_store.serialize(row)


@router.get('/conversations/{conversation_id}/messages')
def list_messages(conversation_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.entity(session, conversation_id, 'conversation')
        recover_stale_messages(session, conversation_id)
        return [entity_store.serialize(e) for e in entity_store.entities(session, kind='message', parent_id=conversation_id)]


@router.post('/conversations/{conversation_id}/messages/stream')
def stream_message(conversation_id: str, body: S.MessageInput, db=Depends(get_database)):
    return workflow.stream_message(conversation_id, body, db)


@router.post('/messages/{message_id}/cancel')
def cancel_message(message_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        # Take a write lock before reading; token writes cannot make this
        # idempotent stop request fail with an internal stale revision.
        session.execute(update(Entity).where(Entity.id == message_id).values(entity_revision=Entity.entity_revision))
        row = entity_store.entity(session, message_id, 'message')
        if row.data['role'] != 'assistant':
            raise HTTPException(422, 'Only assistant messages can be cancelled')
        if row.data['status'] == 'streaming':
            entity_store.mutate(session, row, row.entity_revision, {'status': 'interrupted'})
        return entity_store.serialize(row)
