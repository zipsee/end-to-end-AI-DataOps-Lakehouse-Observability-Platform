# Architecture Overview

## Design Principles

- **Fail fast at boundaries:** Validate environment config, API payloads, and tool arguments before running downstream compute.
- **Immutable raw data:** Never mutate landed files in object storage; reprocess deterministically from `raw`.
- **Least-privilege agents:** Every AI agent interacts with warehouses and logs strictly through validated, read-only tools.
- **Deterministic tests:** Business rules, retry logic, and config validation are unit-tested without external network calls or live LLM tokens.

## Layer Responsibilities

| Layer | Responsibility | Planned Stack |
| --- | --- | --- |
| Raw Lake | Immutable landed JSON/Parquet + quarantine bucket | MinIO (local) / AWS S3 |
| Ingestion | Public API batch extractors + streaming consumers | Python, Kafka (KRaft), PySpark |
| Warehouse | Curated analytical tables, run metadata, vector index | PostgreSQL 16 + `pgvector` |
| Transformations | SQL modeling (`staging -> intermediate -> marts`), tests | dbt Core |
| Orchestration | Asset scheduling, retries, backfills, lineage | Dagster |
| Retrieval (RAG) | Runbook & dbt artifact chunking, hybrid BM25 + vector search | `tsvector` + `pgvector` + RRF |
| Agent Runtime | Read-only tool-calling agents (DQ, RCA, SQL, Monitoring, Docs) | Python + Pydantic schemas |
| Service & Ops | REST/SSE API, structured logs, metrics, eval harness | FastAPI, Docker, GitHub Actions |

## Current Implementation Status (Day 1)

- Package layout (`src/dataops_copilot`) and `pyproject.toml`
- Typed configuration loader with secret masking (`src/dataops_copilot/config.py`)
- Local Docker stack (`postgres+pgvector`, `minio`, bucket init)
- Retry/backoff TCP & HTTP healthcheck helpers (`src/dataops_copilot/infra/health.py`)
- GitHub Actions CI workflow (`.github/workflows/ci.yml`)
