# aikit-data-platform

DuckDB ETL, profiling, quality checks, CSV schema validation and SQL intelligence.

10 packages, one repository, one CI, one license. Every package keeps its own `src/` layout, its own tests and its own `pyproject.toml`, so any of them still installs and runs on its own. Importing them side by side is the first step: shared helpers and a common release come next.

Why one repo instead of 10: a dozen separate repositories of one module each gave no shared tests, no CI and no release. Side by side, the suite runs in one job and a change in one package can be tested against the rest.

## Packages

| Package | What it does | Python LOC | Tests |
|---|---|---:|---|
| [`csv-validator-kit`](packages/csv-validator-kit) | Validates CSV rows against a declarative schema — required columns, type checks, regex, length bounds, and choice lists — returning typed violations i | 278 | pass |
| [`data-quality-framework`](packages/data-quality-framework) | Declarative data-quality checks: not-null, uniqueness, ranges, regex formats, and row-count bounds — with severity-aware reports that distinguish hard | 317 | pass |
| [`dataset-profiler`](packages/dataset-profiler) | Instant dataset health-checks: column type inference, missing/uniqueness ratios, numeric summaries, and data-quality warnings — know what's wrong with | 328 | pass |
| [`duckdb-data-platform`](packages/duckdb-data-platform) | A local lakehouse built on DuckDB: batch CSV ingestion with a metadata catalog, read-only SQL querying, streaming reads, and group-by analytics — a da | 335 | pass |
| [`duckdb-pipeline`](packages/duckdb-pipeline) | Single-process DuckDB ETL: serialized writes, typed table writers, streaming extraction, window analytics, and pipeline reporting — the safe pattern f | 409 | pass |
| [`local-ai-infrastructure-platform`](packages/local-ai-infrastructure-platform) | A local AI infrastructure platform: managed service lifecycle, blob storage with persistence, named inference pipelines with per-stage timings — the c | 395 | pass |
| [`mlops-lite-platform`](packages/mlops-lite-platform) | A lightweight MLOps platform: experiment tracking with typed run lifecycles, step-level metric logging, best-run selection, JSON persistence — MLflow' | 369 | pass |
| [`query-intelligence-layer`](packages/query-intelligence-layer) | An intelligence layer over SQL: a safety guard that blocks mutating statements and enforces row limits, an AST profiler, schema-aware column validatio | 353 | pass |
| [`schema-intelligence-engine`](packages/schema-intelligence-engine) | Schema intelligence for text-to-SQL: semantic column-role classification, FK relationship inference with JOIN rendering, sample-driven catalog buildin | 374 | pass |
| [`sql-query-analyzer`](packages/sql-query-analyzer) | AST-level SQL analysis: table access mapping (read/write, joined), WHERE column extraction, complexity scoring, risk pattern detection, and index sugg | 309 | pass |

## Run everything

```bash
make test
```

## Run one package

```bash
PYTHONPATH=packages/<name>/src python -m pytest -q packages/<name>/tests
```

## Layout

```
packages/<name>/
  pyproject.toml
  README.md
  src/<package>/
  tests/
```

Local suite at merge time: 10 of 10 packages passing on Python 3.15, Windows.

Every package is dependency-light on purpose: the standard library carries most of it, and `duckdb` is the only heavier one.

## License

MIT, see [LICENSE](LICENSE).
