"""Expire abandoned chat producers without stopping other API instances."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select, update

from workspace.core import entities as entity_store
from workspace.core.db import Entity
from workspace.core.db import now

# Longer than a normal provider read timeout and its retries. Provider chunks
# renew the lease even while their text is buffered for citation validation.
STREAM_LEASE_SECONDS = 300


def stream_lease_until():
    return (datetime.now(timezone.utc) + timedelta(seconds=STREAM_LEASE_SECONDS)).isoformat()


def recover_stale_messages(session, conversation_id=None):
    cutoff = now()
    lease = Entity.data['streamLeaseUntil'].as_string()
    filters = [Entity.kind == 'message', Entity.data['role'].as_string() == 'assistant',
               Entity.data['status'].as_string() == 'streaming', or_(lease.is_(None), lease <= cutoff)]
    if conversation_id is not None:
        filters.append(Entity.parent_id == conversation_id)
    # Lock before reading on SQLite as well as PostgreSQL. A producer renewal
    # that wins the lock is excluded; terminal rows can never be reopened.
    session.execute(update(Entity).where(*filters).values(entity_revision=Entity.entity_revision))
    for row in session.scalars(select(Entity).where(*filters)):
        entity_store.mutate(session, row, row.entity_revision,
                 {'status': 'interrupted', 'incompleteReason': 'stream-abandoned'})


def stream_message(session, message_id):
    """Fence late producer output and renew only a still-valid lease."""
    row = entity_store.entity(session, message_id, 'message')
    if row.data['status'] != 'streaming':
        return row
    current = datetime.now(timezone.utc)
    lease = row.data.get('streamLeaseUntil')
    if not lease or lease <= current.isoformat():
        entity_store.mutate(session, row, row.entity_revision,
                 {'status': 'interrupted', 'incompleteReason': 'stream-abandoned'})
    elif lease <= (current + timedelta(seconds=STREAM_LEASE_SECONDS / 2)).isoformat():
        entity_store.mutate(session, row, row.entity_revision, {'streamLeaseUntil': stream_lease_until()})
    return row
