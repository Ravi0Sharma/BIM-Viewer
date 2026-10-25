"""Workspace analysis proposals."""
from workspace.core import entities as entity_store


def proposal_json(session, row):
    from workspace.analysis.placement import proposal_location
    location = proposal_location(session, row)
    return {**entity_store.serialize(row), 'location': location, 'placementStatus': 'placed' if location else 'unplaced'}
