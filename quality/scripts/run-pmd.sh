#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q \
  org.apache.maven.plugins:maven-pmd-plugin:3.25.0:pmd \
  -Dpmd.rulesets=quality/config/pmd.xml
mkdir -p quality/reports/pmd
cp -f */target/pmd.xml quality/reports/pmd/ 2>/dev/null || true
echo ok > quality/reports/pmd/SUMMARY.txt
