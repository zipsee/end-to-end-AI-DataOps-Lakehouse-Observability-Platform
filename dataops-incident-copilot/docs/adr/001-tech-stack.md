# ADR-001: Core Technology Stack

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

We need a single interconnected platform that demonstrates production Data Engineering and AI Engineering on a solo developer's local machine while preserving a realistic AWS deployment path.

## Decisions

1. **PostgreSQL 16 + `pgvector` as warehouse and vector store**
   - *Why:* Eliminates operating a separate vector database during early scale, supports real analytical SQL (`EXPLAIN ANALYZE`, window functions, partitioning), and combines `tsvector` lexical search with cosine vector search in one ACID transaction.
   - *Trade-off:* Very large vector workloads (tens of millions of embeddings) would later justify migrating embeddings to a dedicated engine (e.g., Qdrant or OpenSearch).

2. **dbt Core for SQL transformations**
   - *Why:* Industry standard for layered ELT, schema/data tests, and auto-generated lineage artifacts that downstream Documentation and RCA agents can index.

3. **Dagster for orchestration**
   - *Why:* Asset-centric lineage fits Python ingestion, dbt models, and RAG indexing cleanly with stronger local ergonomics than Airflow.

4. **MinIO locally / S3 in cloud**
   - *Why:* Keeps S3 object-store contracts identical between local development and AWS production.

5. **Pure Pydantic v2 config without extra settings wrapper**
   - *Why:* Minimizes dependency surface while providing strict type validation, `SecretStr` masking, and deterministic `.env` precedence testing.

6. **Provider-agnostic LLM adapter**
   - *Why:* Avoids vendor lock-in and keeps unit tests and CI runs independent of live API keys.
