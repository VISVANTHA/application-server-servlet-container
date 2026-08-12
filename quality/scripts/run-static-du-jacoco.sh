#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
python - <<'PY'
import build
build.set_env()
raise SystemExit(0 if build.run_composite() else 1)
PY
