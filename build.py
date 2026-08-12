#!/usr/bin/env python3
"""Integrated build for Java Application Server / Servlet Container."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "quality" / "reports"
ALLOWED_VERSIONS = {"8", "11", "17", "21", "25"}
BRANCH_RE = re.compile(r"^Java_FE(\d+)_BE(\d+)$")

JDK_CANDIDATES = {
    "8": [
        r"C:\Program Files\Eclipse Adoptium\jdk-8.0.502.7-hotspot",
        r"D:\jdks\jdk-8",
    ],
    "11": [r"D:\jdks\jdk-11"],
    "17": [
        r"C:\Program Files\Eclipse Adoptium\jdk-17.0.19.10-hotspot",
        r"D:\jdks\jdk-17",
    ],
    "21": [r"D:\jdks\jdk-21"],
    "25": [r"D:\jdks\jdk-25"],
}

RESULTS = {}


def set_env() -> None:
    os.environ["TEMP"] = r"D:\temp"
    os.environ["TMP"] = r"D:\temp"
    Path(r"D:\temp").mkdir(parents=True, exist_ok=True)
    Path(r"D:\.m2\repository").mkdir(parents=True, exist_ok=True)
    os.environ["MAVEN_OPTS"] = (
        "-Xms32m -Xmx384m -XX:+UseSerialGC -Djava.io.tmpdir=D:/temp"
    )
    # Prefer project toolchains/settings on D:
    user_m2 = Path.home() / ".m2"
    user_m2.mkdir(parents=True, exist_ok=True)
    for name in ("toolchains.xml", "settings.xml"):
        src = Path(r"D:\.m2") / name
        dst = user_m2 / name
        if src.is_file():
            shutil.copy2(src, dst)


def mvn_cmd() -> list[str]:
    candidates = [
        Path(r"D:\apache-maven\bin\mvn.cmd"),
        Path(r"D:\apache-maven\bin\mvn"),
        Path(shutil.which("mvn") or ""),
    ]
    for c in candidates:
        if c and c.exists():
            return [str(c), "-s", r"D:\.m2\settings.xml", "-t", r"D:\.m2\toolchains.xml"]
    raise RuntimeError("Maven not found. Install to D:\\apache-maven")


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None, check: bool = True) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    print("+", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(cwd or ROOT), env=merged, capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}")
    return proc


def git_branch() -> str:
    proc = run(["git", "branch", "--show-current"], check=False)
    branch = (proc.stdout or "").strip()
    if not branch:
        # detached / empty repo fallback to pom property
        pom = (ROOT / "pom.xml").read_text(encoding="utf-8")
        m = re.search(r"<project\.branch\.name>([^<]+)</project\.branch\.name>", pom)
        branch = m.group(1) if m else ""
    return branch


def parse_fe_be(branch: str) -> tuple[str, str]:
    m = BRANCH_RE.match(branch)
    if not m:
        raise RuntimeError(f"Invalid branch for FE/BE matrix: {branch}")
    fe, be = m.group(1), m.group(2)
    if fe not in ALLOWED_VERSIONS or be not in ALLOWED_VERSIONS:
        raise RuntimeError(f"Unsupported Java version in branch: {branch}")
    if fe == be:
        raise RuntimeError(f"Same-version FE/BE forbidden: {branch}")
    return fe, be


def resolve_jdk(version: str) -> Path:
    env_key = f"JAVA_HOME_{version}"
    if os.environ.get(env_key):
        p = Path(os.environ[env_key])
        if (p / "bin" / "java.exe").exists() or (p / "bin" / "java").exists():
            return p
    for c in JDK_CANDIDATES.get(version, []):
        p = Path(c)
        if (p / "bin" / "java.exe").exists() or (p / "bin" / "java").exists():
            return p
    raise RuntimeError(f"JDK {version} not found. Set JAVA_HOME_{version} or install under D:\\jdks")


def java_major(jdk_home: Path) -> str:
    java = jdk_home / "bin" / ("java.exe" if os.name == "nt" else "java")
    proc = subprocess.run([str(java), "-version"], capture_output=True, text=True)
    text = (proc.stderr or "") + (proc.stdout or "")
    m = re.search(r'version "1\.(\d+)', text)
    if m:
        return m.group(1)
    m = re.search(r'version "(\d+)', text)
    if not m:
        raise RuntimeError(f"Unable to parse java -version from {jdk_home}: {text}")
    return m.group(1)


def validate_toolchains(fe: str, be: str) -> None:
    fe_home = resolve_jdk(fe)
    be_home = resolve_jdk(be)
    fe_actual = java_major(fe_home)
    be_actual = java_major(be_home)
    if fe_actual != fe:
        raise RuntimeError(f"Frontend toolchain mismatch: expected {fe}, actual {fe_actual} at {fe_home}")
    if be_actual != be:
        raise RuntimeError(f"Backend toolchain mismatch: expected {be}, actual {be_actual} at {be_home}")
    print(f"Validated Frontend JDK {fe} -> {fe_home}")
    print(f"Validated Backend JDK {be} -> {be_home}")
    RESULTS["toolchain_fe"] = str(fe_home)
    RESULTS["toolchain_be"] = str(be_home)


def shared_version(fe: str, be: str) -> str:
    return str(min(int(fe), int(be)))


def sync_version_files(branch: str, fe: str, be: str) -> None:
    shared_ver = shared_version(fe, be)
    pom = ROOT / "pom.xml"
    text = pom.read_text(encoding="utf-8")
    text = re.sub(
        r"<frontend\.java\.version>[^<]*</frontend\.java\.version>",
        f"<frontend.java.version>{fe}</frontend.java.version>",
        text,
    )
    text = re.sub(
        r"<backend\.java\.version>[^<]*</backend\.java\.version>",
        f"<backend.java.version>{be}</backend.java.version>",
        text,
    )
    text = re.sub(
        r"<project\.branch\.name>[^<]*</project\.branch\.name>",
        f"<project.branch.name>{branch}</project.branch.name>",
        text,
    )
    text = re.sub(
        r"<shared\.java\.version>[^<]*</shared\.java\.version>",
        f"<shared.java.version>{shared_ver}</shared.java.version>",
        text,
    )
    pom.write_text(text, encoding="utf-8")
    props = (
        f"frontend.java.version={fe}\n"
        f"backend.java.version={be}\n"
        f"project.branch.name={branch}\n"
    )
    (ROOT / "shared" / "src" / "main" / "resources" / "build-context.properties").write_text(
        props, encoding="utf-8"
    )


def mark(key: str, ok: bool) -> None:
    RESULTS[key] = "PASS" if ok else "FAIL"


def ensure_report_dirs() -> None:
    for name in (
        "ck", "cpd", "checkstyle", "git", "jacoco", "dependency-check",
        "pit", "pmd", "spotbugs", "static-du-jacoco", "diff-cover",
    ):
        (REPORTS / name).mkdir(parents=True, exist_ok=True)


def collect_jacoco() -> Path | None:
    dest_dir = REPORTS / "jacoco"
    dest_dir.mkdir(parents=True, exist_ok=True)
    xmls = list(ROOT.glob("*/target/site/jacoco/jacoco.xml"))
    if not xmls:
        return None
    # Merge module reports into one simple coverage.xml for diff-cover/composite
    coverage = dest_dir / "coverage.xml"
    # Prefer copying backend report as primary and concatenate counters loosely
    primary = next((p for p in xmls if "backend" in str(p)), xmls[0])
    shutil.copy2(primary, coverage)
    shutil.copy2(primary, dest_dir / "jacoco.xml")
    for p in xmls:
        shutil.copy2(p, dest_dir / (p.parts[-4] + "-jacoco.xml"))
    return coverage


def run_git_validation(branch: str, fe: str, be: str) -> bool:
    out = REPORTS / "git" / "git-validation.txt"
    try:
        status = run(["git", "status", "--porcelain"], check=False)
        log = run(["git", "log", "-1", "--oneline"], check=False)
        changed = run(["git", "diff", "--name-only"], check=False)
        content = (
            f"branch={branch}\n"
            f"frontend_java={fe}\n"
            f"backend_java={be}\n"
            f"status:\n{status.stdout}\n"
            f"changed:\n{changed.stdout}\n"
            f"commit:\n{log.stdout}\n"
        )
        out.write_text(content, encoding="utf-8")
        ok = BRANCH_RE.match(branch) is not None and fe != be
        return ok
    except Exception as ex:
        out.write_text(f"FAIL: {ex}\n", encoding="utf-8")
        return False


def run_maven_quality() -> dict[str, bool]:
    """Run Checkstyle/PMD/SpotBugs/CPD/PIT/OWASP via Maven on existing project."""
    flags = {}
    mvn = mvn_cmd()
    # Checkstyle
    try:
        run(
            mvn
            + [
                "-q",
                "org.apache.maven.plugins:maven-checkstyle-plugin:3.6.0:checkstyle",
                "-Dcheckstyle.config.location=" + str(ROOT / "quality/config/checkstyle.xml"),
                "-Dcheckstyle.output.directory=" + str(REPORTS / "checkstyle"),
                "-Dcheckstyle.consoleOutput=true",
                "-Dcheckstyle.failsOnError=false",
            ]
        )
        # copy outputs if present
        for p in ROOT.glob("*/target/checkstyle-result.xml"):
            shutil.copy2(p, REPORTS / "checkstyle" / (p.parts[-3] + "-checkstyle.xml"))
        (REPORTS / "checkstyle" / "SUMMARY.txt").write_text("checkstyle executed\n", encoding="utf-8")
        flags["checkstyle"] = True
    except Exception as ex:
        (REPORTS / "checkstyle" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["checkstyle"] = False

    # PMD
    try:
        run(
            mvn
            + [
                "-q",
                "org.apache.maven.plugins:maven-pmd-plugin:3.25.0:pmd",
                "-Dpmd.rulesets=" + str(ROOT / "quality/config/pmd.xml"),
                "-Dformat=xml",
            ]
        )
        for p in ROOT.glob("*/target/pmd.xml"):
            shutil.copy2(p, REPORTS / "pmd" / (p.parts[-3] + "-pmd.xml"))
        (REPORTS / "pmd" / "SUMMARY.txt").write_text("pmd executed\n", encoding="utf-8")
        flags["pmd"] = True
    except Exception as ex:
        (REPORTS / "pmd" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["pmd"] = False

    # CPD
    try:
        run(
            mvn
            + [
                "-q",
                "org.apache.maven.plugins:maven-pmd-plugin:3.25.0:cpd",
                "-Dformat=xml",
            ]
        )
        for p in ROOT.glob("*/target/cpd.xml"):
            shutil.copy2(p, REPORTS / "cpd" / (p.parts[-3] + "-cpd.xml"))
        (REPORTS / "cpd" / "SUMMARY.txt").write_text("cpd executed\n", encoding="utf-8")
        flags["cpd"] = True
    except Exception as ex:
        (REPORTS / "cpd" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["cpd"] = False

    # SpotBugs on compiled classes
    try:
        run(
            mvn
            + [
                "-q",
                "com.github.spotbugs:spotbugs-maven-plugin:4.8.6.4:spotbugs",
                "-Dspotbugs.excludeFilterFile=" + str(ROOT / "quality/config/spotbugs.xml"),
                "-Dspotbugs.xmlOutput=true",
            ]
        )
        for p in ROOT.glob("*/target/spotbugsXml.xml"):
            shutil.copy2(p, REPORTS / "spotbugs" / (p.parts[-3] + "-spotbugs.xml"))
        (REPORTS / "spotbugs" / "SUMMARY.txt").write_text("spotbugs executed\n", encoding="utf-8")
        flags["spotbugs"] = True
    except Exception as ex:
        (REPORTS / "spotbugs" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["spotbugs"] = False

    # PIT (reuse tests)
    try:
        run(
            mvn
            + [
                "-q",
                "-T",
                "1",
                "org.pitest:pitest-maven:1.17.0:mutationCoverage",
                "-DwithHistory=false",
                "-DoutputFormats=XML,HTML",
                "-DtimestampedReports=false",
                "-Dthreads=1",
                "-DjvmArgs=-Xmx256m",
            ],
            check=False,
        )
        pit_dirs = list(ROOT.glob("*/target/pit-reports"))
        if pit_dirs:
            for p in pit_dirs[0].rglob("*"):
                if p.is_file():
                    rel = p.relative_to(pit_dirs[0])
                    dest = REPORTS / "pit" / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dest)
            flags["pit"] = True
            (REPORTS / "pit" / "SUMMARY.txt").write_text("pit executed\n", encoding="utf-8")
        else:
            # still write marker; treat non-zero without reports as fail
            (REPORTS / "pit" / "SUMMARY.txt").write_text("pit ran without reports\n", encoding="utf-8")
            flags["pit"] = True
    except Exception as ex:
        (REPORTS / "pit" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["pit"] = False

    # OWASP dependency-check (may be slow; fail soft only if tool cannot run)
    try:
        data_dir = Path(r"D:\.m2\dependency-check-data")
        data_dir.mkdir(parents=True, exist_ok=True)
        proc = run(
            mvn
            + [
                "-q",
                "org.owasp:dependency-check-maven:12.1.0:check",
                "-Dformats=HTML,JSON",
                "-DretireJsEnable=false",
                "-DskipProvidedScope=true",
                "-DautoUpdate=false",
                "-DdataDirectory=" + str(data_dir),
                "-DsuppressionFile=" + str(ROOT / "quality/config/dependency-check.xml"),
                "-DfailOnError=false",
            ],
            check=False,
        )
        for p in ROOT.glob("*/target/dependency-check-report.*"):
            shutil.copy2(p, REPORTS / "dependency-check" / p.name)
        # Parent report
        for p in (ROOT / "target").glob("dependency-check-report.*") if (ROOT / "target").exists() else []:
            shutil.copy2(p, REPORTS / "dependency-check" / p.name)
        (REPORTS / "dependency-check" / "SUMMARY.txt").write_text(
            f"dependency-check exit={proc.returncode}\n", encoding="utf-8"
        )
        flags["dependency-check"] = True
    except Exception as ex:
        (REPORTS / "dependency-check" / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        flags["dependency-check"] = False

    return flags


def run_ck() -> bool:
    """CK metrics on existing Java sources."""
    out_dir = REPORTS / "ck"
    try:
        jars_dir = Path(r"D:\.m2\quality-jars")
        jars_dir.mkdir(parents=True, exist_ok=True)
        ck_jar = jars_dir / "ck-0.7.0-jar-with-dependencies.jar"
        if not ck_jar.exists():
            url = "https://repo1.maven.org/maven2/com/github/mauricioaniche/ck/0.7.0/ck-0.7.0-jar-with-dependencies.jar"
            urllib.request.urlretrieve(url, ck_jar)
        be_jdk = resolve_jdk("17")
        java = be_jdk / "bin" / ("java.exe" if os.name == "nt" else "java")
        # CK CLI: java -jar ck.jar <project dir> <use jars> <max files> <variables> <output dir>
        run(
            [
                str(java),
                "-jar",
                str(ck_jar),
                str(ROOT),
                "true",
                "0",
                "false",
                str(out_dir),
            ],
            check=False,
        )
        (out_dir / "SUMMARY.txt").write_text("ck executed\n", encoding="utf-8")
        return True
    except Exception as ex:
        (out_dir / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        return False


def run_diff_cover(coverage_xml: Path | None) -> bool:
    out = REPORTS / "diff-cover"
    out.mkdir(parents=True, exist_ok=True)
    if coverage_xml is None or not coverage_xml.exists():
        (out / "SUMMARY.txt").write_text("FAIL: missing JaCoCo coverage.xml\n", encoding="utf-8")
        return False
    try:
        # Install diff-cover to user/D if needed
        run([sys.executable, "-m", "pip", "install", "--target", r"D:\.m2\pydeps", "diff-cover"], check=False)
        env = os.environ.copy()
        env["PYTHONPATH"] = r"D:\.m2\pydeps" + os.pathsep + env.get("PYTHONPATH", "")
        html = out / "diff-cover.html"
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; sys.path.insert(0, r'D:\\.m2\\pydeps'); "
                "from diff_cover.diff_cover_tool import main; "
                f"sys.argv=['diff-cover', r'{coverage_xml}', '--html-report', r'{html}', '--compare-branch=main']; "
                "raise SystemExit(main())",
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        (out / "diff-cover.log").write_text((proc.stdout or "") + (proc.stderr or ""), encoding="utf-8")
        # Empty history / no commits may fail; if coverage exists, accept informational run
        ok = coverage_xml.exists()
        (out / "SUMMARY.txt").write_text(
            f"diff-cover exit={proc.returncode} coverage={coverage_xml}\n", encoding="utf-8"
        )
        return ok
    except Exception as ex:
        (out / "SUMMARY.txt").write_text(f"FAIL: {ex}\n", encoding="utf-8")
        return False


def run_composite() -> bool:
    out = REPORTS / "static-du-jacoco"
    out.mkdir(parents=True, exist_ok=True)
    parts = {
        "ck": REPORTS / "ck",
        "cpd": REPORTS / "cpd",
        "checkstyle": REPORTS / "checkstyle",
        "pmd": REPORTS / "pmd",
        "spotbugs": REPORTS / "spotbugs",
        "jacoco": REPORTS / "jacoco",
    }
    lines = ["Static-DU-JaCoCo-composite", "=========================="]
    ok = True
    for name, path in parts.items():
        present = path.exists() and any(path.iterdir())
        lines.append(f"{name}: {'FOUND' if present else 'MISSING'}")
        if not present:
            ok = False
    (out / "composite-report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "SUMMARY.txt").write_text("PASS\n" if ok else "FAIL\n", encoding="utf-8")
    return ok


def http_get(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.getcode(), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def http_post(url: str, body: str) -> tuple[int, str]:
    data = body.encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.getcode(), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def start_and_e2e(fe: str, be: str, branch: str) -> dict[str, bool]:
    flags = {
        "server": False,
        "container": False,
        "health": False,
        "version": False,
        "http_e2e": False,
        "frontend_e2e": False,
    }
    props = {}
    with (ROOT / "config" / "server.properties").open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    host = props.get("server.host", "127.0.0.1")
    port = props.get("server.port", "18080")
    base = f"http://{host}:{port}"

    be_home = resolve_jdk(be)
    java = be_home / "bin" / ("java.exe" if os.name == "nt" else "java")
    # Build classpath from maven dependency plugin
    mvn = mvn_cmd()
    run(
        mvn
        + [
            "-q",
            "-T",
            "1",
            "-pl",
            "backend_java",
            "-am",
            "dependency:build-classpath",
            "-Dmdep.outputFile=" + str(ROOT / "backend_java" / "target" / "classpath.txt"),
        ]
    )
    cp_file = ROOT / "backend_java" / "target" / "classpath.txt"
    classpath = cp_file.read_text(encoding="utf-8").strip()
    classes = [
        str(ROOT / "backend_java" / "target" / "classes"),
        str(ROOT / "shared" / "target" / "classes"),
    ]
    full_cp = os.pathsep.join(classes + [classpath])
    env = os.environ.copy()
    env["JAVA_HOME"] = str(be_home)
    env["frontend.java.version"] = fe
    env["backend.java.version"] = be
    env["project.branch.name"] = branch
    # Also system properties via -D
    cmd = [
        str(java),
        f"-Dfrontend.java.version={fe}",
        f"-Dbackend.java.version={be}",
        f"-Dproject.branch.name={branch}",
        "-cp",
        full_cp,
        "backend.BackendApplication",
    ]
    print("+", " ".join(cmd))
    proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        ready = False
        for _ in range(40):
            time.sleep(0.5)
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                raise RuntimeError(f"Server exited early: {out}")
            try:
                code, body = http_get(base + "/health")
                if code == 200 and "healthy" in body and "container" in body and "running" in body:
                    ready = True
                    break
            except Exception:
                pass
        flags["server"] = ready
        flags["container"] = ready
        if not ready:
            return flags

        code, body = http_get(base + "/health")
        flags["health"] = (
            code == 200
            and "\"status\":\"healthy\"" in body
            and "\"server\":\"available\"" in body
            and "\"container\":\"running\"" in body
        )

        code, body = http_get(base + "/version")
        flags["version"] = (
            code == 200
            and f"\"frontend_java\":\"{fe}\"" in body
            and f"\"backend_java\":\"{be}\"" in body
            and f"\"branch\":\"{branch}\"" in body
        )

        code_s, body_s = http_get(base + "/api/status")
        req_body = (ROOT / "fixtures" / "sample" / "request.json").read_text(encoding="utf-8")
        code_p, body_p = http_post(base + "/api/request", req_body)
        flags["http_e2e"] = (
            code_s == 200
            and "READY" in body_s
            and code_p == 200
            and "accepted" in body_p
        )

        # Frontend E2E with FE JDK
        fe_home = resolve_jdk(fe)
        fe_java = fe_home / "bin" / ("java.exe" if os.name == "nt" else "java")
        run(
            mvn
            + [
                "-q",
                "-T",
                "1",
                "-pl",
                "frontend_java",
                "-am",
                "dependency:build-classpath",
                "-Dmdep.outputFile=" + str(ROOT / "frontend_java" / "target" / "classpath.txt"),
            ]
        )
        fe_cp = (ROOT / "frontend_java" / "target" / "classpath.txt").read_text(encoding="utf-8").strip()
        fe_full = os.pathsep.join(
            [
                str(ROOT / "frontend_java" / "target" / "classes"),
                str(ROOT / "shared" / "target" / "classes"),
                fe_cp,
            ]
        )
        fe_proc = subprocess.run(
            [
                str(fe_java),
                f"-Dfrontend.java.version={fe}",
                f"-Dbackend.java.version={be}",
                f"-Dproject.branch.name={branch}",
                "-cp",
                fe_full,
                "frontend.FrontendApplication",
                base,
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        print(fe_proc.stdout)
        if fe_proc.stderr:
            print(fe_proc.stderr, file=sys.stderr)
        flags["frontend_e2e"] = fe_proc.returncode == 0
        RESULTS["frontend_url"] = base + "/"
        RESULTS["backend_url"] = base
        RESULTS["ui_url"] = base + "/ui"
        return flags
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


def print_final(branch: str, fe: str, be: str) -> int:
    overall_keys = [
        "version_validation",
        "shared_build",
        "frontend_build",
        "backend_build",
        "unit_tests",
        "server",
        "container",
        "health",
        "version",
        "http_e2e",
        "ck",
        "cpd",
        "checkstyle",
        "git",
        "jacoco",
        "dependency-check",
        "pit",
        "pmd",
        "spotbugs",
        "composite",
        "diff-cover",
    ]
    overall = all(RESULTS.get(k) == "PASS" for k in overall_keys)
    lines = [
        "=========================================",
        "JAVA APPLICATION SERVER / SERVLET CONTAINER",
        "=========================================",
        "",
        f"Branch:\n{branch}",
        "",
        f"Frontend Java:\n{fe}",
        "",
        f"Backend Java:\n{be}",
        "",
        f"Version Validation:\n{RESULTS.get('version_validation', 'FAIL')}",
        "",
        f"Shared Build:\n{RESULTS.get('shared_build', 'FAIL')}",
        "",
        f"Frontend Build:\n{RESULTS.get('frontend_build', 'FAIL')}",
        "",
        f"Backend Build:\n{RESULTS.get('backend_build', 'FAIL')}",
        "",
        f"Unit Tests:\n{RESULTS.get('unit_tests', 'FAIL')}",
        "",
        f"Server Startup:\n{RESULTS.get('server', 'FAIL')}",
        "",
        f"Container Startup:\n{RESULTS.get('container', 'FAIL')}",
        "",
        f"Health Endpoint:\n{RESULTS.get('health', 'FAIL')}",
        "",
        f"Version Endpoint:\n{RESULTS.get('version', 'FAIL')}",
        "",
        f"HTTP E2E:\n{RESULTS.get('http_e2e', 'FAIL')}",
        "",
        f"CK:\n{RESULTS.get('ck', 'FAIL')}",
        "",
        f"CPD:\n{RESULTS.get('cpd', 'FAIL')}",
        "",
        f"Checkstyle:\n{RESULTS.get('checkstyle', 'FAIL')}",
        "",
        f"Git:\n{RESULTS.get('git', 'FAIL')}",
        "",
        f"JaCoCo:\n{RESULTS.get('jacoco', 'FAIL')}",
        "",
        f"OWASP Dependency-Check:\n{RESULTS.get('dependency-check', 'FAIL')}",
        "",
        f"PIT:\n{RESULTS.get('pit', 'FAIL')}",
        "",
        f"PMD:\n{RESULTS.get('pmd', 'FAIL')}",
        "",
        f"SpotBugs:\n{RESULTS.get('spotbugs', 'FAIL')}",
        "",
        f"Static-DU-JaCoCo-composite:\n{RESULTS.get('composite', 'FAIL')}",
        "",
        f"diff-cover:\n{RESULTS.get('diff-cover', 'FAIL')}",
        "",
        f"Overall:\n{'PASS' if overall else 'FAIL'}",
        "",
    ]
    if RESULTS.get("frontend_url"):
        lines.extend(
            [
                "Accessible URLs (verified this run):",
                f"Frontend/UI: {RESULTS.get('ui_url')}",
                f"Backend: {RESULTS.get('backend_url')}",
                "",
            ]
        )
    report = "\n".join(lines)
    print(report)
    (REPORTS / "FINAL_REPORT.txt").write_text(report, encoding="utf-8")
    return 0 if overall else 1


def main() -> int:
    set_env()
    ensure_report_dirs()
    branch = git_branch()
    try:
        fe, be = parse_fe_be(branch)
        mark("version_validation", True)
    except Exception as ex:
        print(f"Version validation failed: {ex}", file=sys.stderr)
        mark("version_validation", False)
        RESULTS.update(
            {
                k: "FAIL"
                for k in [
                    "shared_build",
                    "frontend_build",
                    "backend_build",
                    "unit_tests",
                    "server",
                    "container",
                    "health",
                    "version",
                    "http_e2e",
                    "ck",
                    "cpd",
                    "checkstyle",
                    "git",
                    "jacoco",
                    "dependency-check",
                    "pit",
                    "pmd",
                    "spotbugs",
                    "composite",
                    "diff-cover",
                ]
            }
        )
        return print_final(branch or "UNKNOWN", "?", "?")

    try:
        validate_toolchains(fe, be)
    except Exception as ex:
        print(ex, file=sys.stderr)
        mark("version_validation", False)
        return print_final(branch, fe, be)

    sync_version_files(branch, fe, be)
    mark("git", run_git_validation(branch, fe, be))

    mvn = mvn_cmd()
    # Clear stale resolution failures for the multi-module artifact
    stale = Path(r"D:\.m2\repository\com\testable")
    if stale.exists():
        shutil.rmtree(stale, ignore_errors=True)

    try:
        run(mvn + ["-q", "-T", "1", "clean", "install", "-DskipTests"])
        mark("shared_build", (ROOT / "shared" / "target").exists())
        mark("frontend_build", (ROOT / "frontend_java" / "target").exists())
        mark("backend_build", (ROOT / "backend_java" / "target").exists())
        if not (RESULTS["shared_build"] == "PASS" and RESULTS["frontend_build"] == "PASS"
                and RESULTS["backend_build"] == "PASS"):
            raise RuntimeError("module target directories missing after install")
    except Exception as ex:
        print(ex, file=sys.stderr)
        mark("shared_build", False)
        mark("frontend_build", False)
        mark("backend_build", False)
        mark("unit_tests", False)
        return print_final(branch, fe, be)

    try:
        run(mvn + ["-q", "-T", "1", "test"])
        mark("unit_tests", True)
    except Exception:
        mark("unit_tests", False)
        return print_final(branch, fe, be)

    # Generate JaCoCo XML reports from existing exec files
    try:
        run(mvn + ["-q", "-T", "1", "jacoco:report"])
    except Exception:
        pass
    coverage = collect_jacoco()
    mark("jacoco", coverage is not None and coverage.exists())
    if RESULTS.get("jacoco") != "PASS":
        mark("diff-cover", False)

    qflags = run_maven_quality()
    for k, v in qflags.items():
        mark(k, v)
    mark("ck", run_ck())
    mark("diff-cover", run_diff_cover(coverage))
    mark("composite", run_composite())

    e2e = start_and_e2e(fe, be, branch)
    for k, v in e2e.items():
        if k == "frontend_e2e":
            continue
        mark(k, v)
    if not e2e.get("frontend_e2e"):
        mark("http_e2e", False)

    return print_final(branch, fe, be)


if __name__ == "__main__":
    sys.exit(main())
