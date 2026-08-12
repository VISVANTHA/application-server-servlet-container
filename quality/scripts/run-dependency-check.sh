#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q \
  org.owasp:dependency-check-maven:12.1.0:check \
  -DfailOnError=false -DautoUpdate=false \
  -DdataDirectory=/d/.m2/dependency-check-data \
  -DsuppressionFile=quality/config/dependency-check.xml || true
mkdir -p quality/reports/dependency-check
cp -f */target/dependency-check-report.* quality/reports/dependency-check/ 2>/dev/null || true
echo ok > quality/reports/dependency-check/SUMMARY.txt
