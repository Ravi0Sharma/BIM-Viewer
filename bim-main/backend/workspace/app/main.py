"""Versioned BIM pilot API. Run from backend: uvicorn workspace.app.main:app."""
from contextlib import asynccontextmanager
from pathlib import Path
import asyncio
import hashlib
import hmac
import os
import threading

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from workspace.api.dependencies import get_database
from workspace.api.router import router
from workspace.core.db import Database
from workspace.core.observability import shutdown_langfuse
from workspace.chat.recovery import recover_stale_messages
from workspace.jobs.runner import WorkerHealth, run_loop

load_dotenv(Path(__file__).parents[3] / '.env')


def create_app(database_url=None, persist_dir=None):
    @asynccontextmanager
    async def lifespan(application):
        worker_setting = os.getenv('WORKSPACE_RUN_WORKER', '0')
        if worker_setting not in ('0', '1'):
            raise ValueError('WORKSPACE_RUN_WORKER must be 1 (embedded worker on) or 0 (embedded worker off; run a separate worker).')
        run_worker = worker_setting == '1'
        database = Database(database_url, persist_dir)
        database.migrate()
        with database.transaction() as session:
            recover_stale_messages(session)
        application.state.database = database
        stop = threading.Event()
        worker = None
        application.state.worker_health = WorkerHealth()
        if run_worker:
            worker = threading.Thread(target=run_loop, args=(database, stop, application.state.worker_health), daemon=True)
            worker.start()
        application.state.worker = worker
        try:
            yield
        finally:
            stop.set()
            if worker:
                worker.join(timeout=2)
            database.engine.dispose()
            await asyncio.to_thread(shutdown_langfuse)

    application = FastAPI(title='BIM Workspace API', version='1.0.0', lifespan=lifespan)
    from workspace.models.generations import ViewerManifestCache
    application.state.viewer_manifests = ViewerManifestCache()
    application.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'], allow_credentials=True,
                               allow_methods=['*'], allow_headers=['*'])

    @application.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        # Do not echo NaN/Infinity (invalid JSON) or private document input in errors.
        return JSONResponse({'detail': [{k: e[k] for k in ('type', 'loc', 'msg') if k in e} for e in error.errors()]}, status_code=422)

    def auth_token():
        return hmac.new(os.getenv('SITE_PASSWORD', '').encode(), b'workspace-local-session-v1', hashlib.sha256).hexdigest()

    @application.middleware('http')
    async def auth(request, call_next):
        if request.url.path.startswith('/api/v1') and os.getenv('SITE_PASSWORD'):
            if not hmac.compare_digest(request.cookies.get('workspace_auth', ''), auth_token()):
                return JSONResponse({'detail': 'Authentication required'}, status_code=401)
        return await call_next(request)

    @application.get('/status')
    def status(request: Request, db=Depends(get_database)):
        try:
            with db.transaction() as session:
                session.execute(select(1))
            database_status = 'ok'
        except Exception:
            database_status = 'unavailable'
        worker = request.app.state.worker
        worker_status = ('stopped' if not worker.is_alive() else request.app.state.worker_health.status()) if worker else 'external'
        healthy = database_status == 'ok' and worker_status in ('ok', 'external')
        return JSONResponse({'status': 'ok' if healthy else 'degraded', 'application': 'workspace', 'schemaVersion': 2,
                             'database': database_status, 'worker': worker_status}, status_code=200 if healthy else 503)

    @application.get('/auth/session')
    def auth_session(request: Request):
        configured = bool(os.getenv('SITE_PASSWORD'))
        return {'required': configured, 'authenticated': not configured or hmac.compare_digest(request.cookies.get('workspace_auth', ''), auth_token())}

    @application.post('/auth/login')
    async def login(request: Request):
        body = await request.json()
        if not hmac.compare_digest(str(body.get('password', '')), os.getenv('SITE_PASSWORD', '')):
            raise HTTPException(401, 'Invalid password')
        response = JSONResponse({'ok': True})
        response.set_cookie('workspace_auth', auth_token(), httponly=True, samesite='lax', secure=request.url.scheme == 'https', max_age=60*60*24*30)
        return response

    @application.post('/auth/logout')
    def logout():
        response = JSONResponse({'ok': True})
        response.delete_cookie('workspace_auth')
        return response

    application.include_router(router)
    frontend = Path(__file__).parents[3] / 'frontend' / 'dist'
    if frontend.is_dir():
        application.mount('/', StaticFiles(directory=frontend, html=True), name='frontend')
    return application


app = create_app()
