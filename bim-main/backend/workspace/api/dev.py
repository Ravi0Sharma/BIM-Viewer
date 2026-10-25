"""Workspace dev HTTP routes."""
import hashlib
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.core.db import uid
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.documents import versions as document_versions

router = APIRouter()


@router.post('/buildings/{building_id}/demo-seed', status_code=201)
def demo_seed(building_id: str, db=Depends(get_database)):
    if os.getenv('WORKSPACE_ENABLE_DEV_ENDPOINTS') != '1':
        raise HTTPException(404, 'Development endpoints are disabled')
    with db.transaction() as session:
        building = entity_store.required(session, Building, building_id)
        level_id = building.levels[0]['id'] if building.levels else None
        if session.scalar(select(Document).where(Document.building_id == building_id, Document.title == 'Demomodell · ej verkligt underlag')):
            return {'ok': True, 'created': False}
        from workspace.documents.pdf_engine import fitz
        from workspace.models.conversion import create_demo_model
        model = Document(building_id=building_id, title='Demomodell · ej verkligt underlag', kind='model', discipline='A', level_id=level_id)
        session.add(model)
        session.flush()
        version_id, generation_id = uid(), uid()
        output = db.root / 'artifacts' / version_id / generation_id
        output.mkdir(parents=True, exist_ok=True)
        manifest = create_demo_model(output)
        artifact = output / manifest['artifactPath']
        artifact_key = str(artifact.relative_to(db.root))
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        blobs(db).publish(artifact_key)
        manifest = {**manifest, 'artifactPath': artifact_key, 'artifactSha256': digest, 'artifactUrl': f'/api/v1/model-versions/{version_id}/artifact', 'isDemo': True}
        # Demo geometry has no fabricated IFC original.
        version = Version(id=version_id, document_id=model.id, sequence=1, revision='DEMO', filename='demo.mesh.json',
                          sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(), blob_path=str(artifact.relative_to(db.root)),
                          status='ready', index_status='ready', manifest=manifest, generation_id=generation_id)
        session.add(version)
        session.flush()
        session.add(Generation(id=generation_id, version_id=version.id, status='ready',
                               config={'parser': 'demo-mesh-v1', 'manifest': manifest}))
        model.current_version_id, model.current_sequence = version.id, 1
        document = Document(building_id=building_id, title='Exempelrapport · ej verkligt underlag', kind='report', discipline='A', level_id=level_id)
        session.add(document)
        session.flush()
        pdf = fitz.open()
        page = pdf.new_page(width=595, height=842)
        page.insert_text((55, 65), 'DEMO - INTE VERKLIGT UNDERLAG', fontsize=18)
        page.insert_text((55, 110), 'Besiktningsrapport: Byggnad A / Plan 1', fontsize=14)
        page.insert_text((55, 155), 'Brist: Spricka vid innervagg. Atgard: kontrollera och laga.', fontsize=12)
        page.insert_text((55, 185), 'Risk: Ventilationsdon saknas i rum 101.', fontsize=12)
        blob_id = uid()
        folder = db.root / 'blobs' / blob_id[:2]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / blob_id
        raw = pdf.tobytes()
        pdf.close()
        with path.open('xb') as target:
            target.write(raw)
        blobs(db).publish(str(path.relative_to(db.root)))
        pdf_version, job = document_versions.add_version(session, document, 'exempelrapport.pdf', str(path.relative_to(db.root)), hashlib.sha256(raw).hexdigest(), 'DEMO')
        return {'ok': True, 'created': True, 'modelVersionId': version_id, 'versionId': pdf_version.id, 'jobId': job.id}
