#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p quality/reports/jacoco
MVN="${MVN:-/d/apache-maven/bin/mvn}"
"$MVN" -s /d/.m2/settings.xml -t /d/.m2/toolchains.xml -q test
cp -f */target/site/jacoco/jacoco.xml quality/reports/jacoco/ 2>/dev/null || true
test -f backend_java/target/site/jacoco/jacoco.xml && cp -f backend_java/target/site/jacoco/jacoco.xml quality/reports/jacoco/coverage.xml
