#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
python - <<'PY'
from pathlib import Path
import build
build.set_env()
cov = Path("quality/reports/jacoco/coverage.xml")
raise SystemExit(0 if build.run_diff_cover(cov if cov.exists() else None) else 1)
PY
