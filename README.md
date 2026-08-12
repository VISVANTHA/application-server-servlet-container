# Java Application Server / Servlet Container

Minimal multi-module Maven project demonstrating an embedded Jetty servlet container,
frontend HTTP client, FE/BE Java version matrix, and shared quality tooling.

## Modules

- `shared/` — VersionInfo, RequestInfo, ResponseInfo, BuildContext
- `frontend_java/` — HTTP client / display (no business logic)
- `backend_java/` — Jetty server, RequestRouter, servlets, Service
- `quality/` — shared configs, scripts, reports
- `config/server.properties` — single server config

## Branches

Exactly 20 local branches of the form `Java_FE<FE>_BE<BE>` with FE ≠ BE.
See [docs/version-matrix.md](docs/version-matrix.md).

## Build

```bash
python build.py
# or
./build.sh
```

Requires JDKs 8/11/17/21/25 (toolchains in `D:\.m2\toolchains.xml`) and Maven
(`D:\apache-maven`). Caches use `D:\.m2` and `D:\temp`.

The build validates toolchains, compiles modules, runs tests/JaCoCo, quality tools,
starts the server, and runs HTTP + frontend E2E checks.

## Runtime URLs

After a successful server start (defaults from `config/server.properties`):

- UI / frontend view: `http://127.0.0.1:18080/ui`
- Backend base: `http://127.0.0.1:18080`
- Health: `http://127.0.0.1:18080/health`
- Version: `http://127.0.0.1:18080/version`
