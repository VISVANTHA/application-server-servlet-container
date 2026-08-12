#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p quality/reports/git
{
  echo "branch=$(git branch --show-current)"
  git status --porcelain
  git log -1 --oneline || true
} > quality/reports/git/git-validation.txt
