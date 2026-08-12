# Shared Quality Tools

All quality tooling for this repository lives here. Do not create module-local `quality/` trees.

```
quality/
├── config/     shared tool configuration
├── scripts/    run-*.sh entrypoints
└── reports/    centralized outputs
```

Tools: CK, CPD, Checkstyle, Git, JaCoCo, OWASP Dependency-Check, PIT, PMD,
SpotBugs, Static-DU-JaCoCo-composite, diff-cover.

JaCoCo XML produced by the Maven build is reused by `diff-cover` and
`Static-DU-JaCoCo-composite`. Static tools analyze existing sources/classes only.

Run via root `build.py` (preferred) or individual scripts under `scripts/`.
