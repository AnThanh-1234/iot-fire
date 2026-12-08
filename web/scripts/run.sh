#!/usr/bin/env bash
# Chạy fire_tracker có web app. Mọi cờ thêm được chuyển tiếp, ví dụ:
#   bash scripts/run.sh                       # --firebase
#   bash scripts/run.sh --servo hwpwm --pump  # PWM phần cứng + bật sẵn tự phun
#   bash scripts/run.sh --no-firebase         # chạy như bản gốc, không web
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
if [ "${1:-}" = "--no-firebase" ]; then shift; exec "$PY" -u fire_tracker.py "$@"; fi
[ -f firebase_config.json ] || { echo "Chưa có firebase_config.json -> cp firebase_config.example.json firebase_config.json rồi điền"; exit 1; }
exec "$PY" -u fire_tracker.py --firebase "$@"
