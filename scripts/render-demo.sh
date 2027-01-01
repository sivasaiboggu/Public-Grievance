#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export GG_ENVIRONMENT=production GG_MAIL_BACKEND=disabled GG_ANALYSIS_STATE=inline
export GG_PHOTO_CHECK_ENABLED=false GG_CITIZEN_PHOTO_HINT_ENABLED=false
export GG_SCENE_PREVIEW_ENABLED="${GG_SCENE_PREVIEW_ENABLED:-true}"
export GG_CORS_ORIGINS='[]'
export GG_FRONTEND_URL="${RENDER_EXTERNAL_URL:-http://localhost:10000}"
GG_SECRET_KEY="${GG_SECRET_KEY:-$(python -c 'import secrets; print(secrets.token_hex(32))')}"
export GG_SECRET_KEY
(
  cd backend
  python -m alembic upgrade head
  exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
) &
api=$!
cleanup() {
  kill "$api" ${web:+"$web"} 2>/dev/null || true
  wait || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT
python - <<'PY'
import time
import urllib.request
for _ in range(90):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/ready", timeout=2) as response:
            if response.status == 200:
                break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit("API did not become ready")
PY
(
  cd apps/web
  exec node node_modules/next/dist/bin/next start --hostname 0.0.0.0 --port "${PORT:-10000}"
) &
web=$!
wait -n "$api" "$web"
exit 1
