# dataops-incident-copilot

Production-grade **AI DataOps & Lakehouse Observability Platform** built incrementally to combine real-world Data Engineering (ingestion, lakehouse layers, dbt, Dagster, data quality) with grounded AI Engineering (hybrid RAG, `pgvector`, controlled tool-calling agents, evaluation).

## Architecture Overview

1. **Ingestion & Raw Lake:** Live public APIs and streaming events landed into S3-compatible object storage (MinIO locally, S3 on AWS) as immutable raw files.
2. **Warehouse & Transformations:** PostgreSQL 16 (`pgvector` enabled) with dbt Core models (`raw -> staging -> intermediate -> marts`) and Dagster asset orchestration.
3. **Data Quality & Observability:** Freshness, volume, schema drift, and null-rate checks producing structured incident records.
4. **Hybrid RAG & Multi-Agent Triage:** Chunked runbooks, dbt artifacts, and postmortems indexed with both dense vectors (`pgvector`) and lexical search (`tsvector`) merged via Reciprocal Rank Fusion (RRF), queried by read-only tool-calling agents.

See [`docs/architecture.md`](docs/architecture.md) and [`docs/adr/001-tech-stack.md`](docs/adr/001-tech-stack.md) for full details.

## Quick Start (Local)

```bash
cp .env.example .env
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run local checks
make test
```

When Docker is available locally:

```bash
make up
```

This starts PostgreSQL 16 (`pgvector`) on `:5432` and MinIO on `:9000` (console `:9001`), creating `dataops-raw` and `dataops-quarantine` buckets automatically.

## Progress Log

Tracked daily in [`docs/DEVLOG.md`](docs/DEVLOG.md).

- **Day 1 (2026-12-17):** `src/` package layout, fail-fast typed `Settings`, Docker stack (`postgres+pgvector`, `minio`), retry/backoff healthchecks, GitHub Actions CI, architecture docs, and ADR-001.
