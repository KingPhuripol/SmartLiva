#!/bin/sh
# Install what is missing, build the screens once, and start SmartLiva on http://localhost:8000
set -e
cd "$(dirname "$0")/.."
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
[ -f weights/app/lesion_rfdetr_s.onnx ] || scripts/get_models.sh
[ -f public/index.html ] || (cd frontend && npm ci && npm run build)
exec .venv/bin/python app.py "$@"
