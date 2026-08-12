#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export TEMP="${TEMP:-/d/temp}"
export TMP="${TMP:-/d/temp}"
mkdir -p /d/temp /d/.m2 2>/dev/null || true
cd "$ROOT"
exec python build.py "$@"
