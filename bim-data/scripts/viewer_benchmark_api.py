"""Read-only API for existing local viewer benchmarks; no startup jobs/migrations.

Run with backend on PYTHONPATH; see docs/development.md. Never expose publicly.
"""
from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi.responses import JSONResponse
from sqlalchemy.engine import make_url

from workspace.core.db import Database
from workspace.app.main import create_app

profile = Path(__file__).resolve().parents[2] / 'bim-main' / '.runtime' / 'app'
root = Path(os.environ.get('PERSIST_DIR', str(profile)))
if not (root / 'workspace').is_dir():
    raise RuntimeError('Viewer benchmark requires an existing workspace profile')
url = make_url(os.environ.get('DATABASE_URL', 'postgresql+psycopg://rs@127.0.0.1:55432/bim_workspace'))
if url.get_backend_name() != 'postgresql':
    raise RuntimeError('Read-only viewer benchmark bootstrap requires PostgreSQL')
options = (url.query.get('options', '') + ' -cdefault_transaction_read_only=on').strip()
url = url.update_query_dict({'options': options})
database = Database(url.render_as_string(hide_password=False), root)
app = create_app()
app.state.database = database
app.state.worker = None


@asynccontextmanager
async def lifespan(application):
    # Deliberately replaces create_app's migrations, stale-chat recovery and worker.
    yield
    database.engine.dispose()


app.router.lifespan_context = lifespan


@app.middleware('http')
async def read_only(request, call_next):
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        return JSONResponse({'detail': 'Read-only viewer benchmark'}, status_code=405)
    return await call_next(request)
