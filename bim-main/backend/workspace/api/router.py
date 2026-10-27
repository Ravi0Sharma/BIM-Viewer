"""Register API groups in their original route order."""
from fastapi import APIRouter

from . import capabilities, buildings, documents, issues, drawing_tools, search, chat, jobs, dev, reviews

router = APIRouter(prefix='/api/v1')
router.include_router(capabilities.router)
router.include_router(buildings.router)
router.include_router(documents.router)
router.include_router(issues.router)
router.include_router(drawing_tools.router)
router.include_router(search.router)
router.include_router(reviews.router)
router.include_router(chat.router)
router.include_router(jobs.router)
router.include_router(dev.router)
