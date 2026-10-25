#!/bin/sh
set -eu
BIM_PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$BIM_PROJECT_ROOT/bim-main/backend"
export DATABASE_URL='postgresql+psycopg://rs@127.0.0.1:55432/bim_workspace'
export PERSIST_DIR="$BIM_PROJECT_ROOT/bim-main/.runtime/app"
export SITE_PASSWORD=''
# AI mode comes from the process environment or bim-main/.env (backend default: sources).
export WORKSPACE_S3_BUCKET=''
export WORKSPACE_RUN_WORKER='1'
export WORKSPACE_ENABLE_DEV_ENDPOINTS='0'
export WORKSPACE_MAX_UPLOAD_MB='512'
export WORKSPACE_JOB_TIMEOUT_SECONDS='1800'
if [ -z "${TESSDATA_PREFIX:-}" ] && [ -d "$BIM_PROJECT_ROOT/bim-main/.runtime/tessdata" ]; then
    export TESSDATA_PREFIX="$BIM_PROJECT_ROOT/bim-main/.runtime/tessdata"
fi
exec .venv/bin/python -m uvicorn workspace.app.main:app --host 127.0.0.1 --port 8000 --log-level warning
