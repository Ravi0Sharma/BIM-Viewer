"""Workspace capabilities HTTP routes."""
import os

from fastapi import APIRouter

router = APIRouter()


@router.get('/capabilities')
def capabilities():
    from workspace.analysis.provider import cloud_enabled
    return {'aiMode': 'openai' if cloud_enabled() else 'sources', 'drawingToModel': True,
            'reportAnalysis': 'openai-structured-review' if cloud_enabled() else 'local-keyword-review', 'coordinateSpace': 'pymupdf-unrotated-top-left-points',
            'modelFormat': 'mesh-json', 'modelAnalysis': True,
            'devEndpoints': os.getenv('WORKSPACE_ENABLE_DEV_ENDPOINTS') == '1'}
