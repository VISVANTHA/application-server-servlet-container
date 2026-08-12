#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q \
  org.apache.maven.plugins:maven-checkstyle-plugin:3.6.0:checkstyle \
  -Dcheckstyle.config.location=quality/config/checkstyle.xml \
  -Dcheckstyle.failsOnError=false
mkdir -p quality/reports/checkstyle
cp -f */target/checkstyle-result.xml quality/reports/checkstyle/ 2>/dev/null || true
echo ok > quality/reports/checkstyle/SUMMARY.txt
