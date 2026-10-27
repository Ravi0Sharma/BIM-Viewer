"""Revision-independent identity, with revision-bound observations kept separate."""
import hashlib
import json


def finding_key(finding):
    sources = finding.get('sources', [])
    method = finding.get('method')
    if method not in ('ifcopenshell-triangle-intersection', 'ifc-connected-port-origins'):
        return None
    if len(sources) != 2 or any(not s.get('documentId') or not s.get('objectId') for s in sources):
        return None
    objects = sorted((s['documentId'], s['objectId']) for s in sources)
    ports = sorted(finding.get('portIds', []))
    if method == 'ifc-connected-port-origins' and len(ports) != 2:
        return None  # Older port findings cannot disambiguate multiple connections.
    return hashlib.sha256(json.dumps([method, objects, ports]).encode()).hexdigest()


def measurement(finding):
    return {'classification': finding.get('classification'),
            'distanceMetres': round(finding['distanceMetres'], 6) if finding.get('distanceMetres') is not None else None,
            'points': sorted([round(value, 6) for value in point] for point in finding.get('points', []))}
