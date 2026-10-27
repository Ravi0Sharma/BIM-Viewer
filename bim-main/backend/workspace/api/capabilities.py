"""Workspace capabilities HTTP routes."""
import os

from fastapi import APIRouter

router = APIRouter()


@router.get('/capabilities')
def capabilities():
    return {'drawingToModel': True,
            'reportAnalysis': 'openai-structured-review', 'coordinateSpace': 'pymupdf-unrotated-top-left-points',
            'modelFormat': 'mesh-json', 'modelAnalysis': True,
            'devEndpoints': os.getenv('WORKSPACE_ENABLE_DEV_ENDPOINTS') == '1'}
