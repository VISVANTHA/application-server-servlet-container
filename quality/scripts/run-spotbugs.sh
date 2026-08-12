#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q test-compile \
  com.github.spotbugs:spotbugs-maven-plugin:4.8.6.4:spotbugs \
  -Dspotbugs.excludeFilterFile=quality/config/spotbugs.xml \
  -Dspotbugs.xmlOutput=true
mkdir -p quality/reports/spotbugs
cp -f */target/spotbugsXml.xml quality/reports/spotbugs/ 2>/dev/null || true
echo ok > quality/reports/spotbugs/SUMMARY.txt
