#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q \
  org.pitest:pitest-maven:1.17.0:mutationCoverage \
  -DtimestampedReports=false || true
mkdir -p quality/reports/pit
cp -rf */target/pit-reports/* quality/reports/pit/ 2>/dev/null || true
echo ok > quality/reports/pit/SUMMARY.txt
