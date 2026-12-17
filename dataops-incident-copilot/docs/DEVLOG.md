# Development Log

## Day 1 — 2026-12-17

**Goal:** Establish a clean, reproducible foundation for `dataops-incident-copilot` with typed config validation, local data infrastructure, CI, and architecture documentation.

### Sessions & Commits

1. **Morning — Package Layout & Typed Config (`744aa85`)**
   - Implemented `src/` layout, `pyproject.toml`, `.gitignore`, `.env.example`.
   - Added `Settings` (`src/dataops_copilot/config.py`) with `SecretStr` masking, PostgreSQL DSN validation, `MINIO_ENDPOINT` normalization/scheme checks, and conditional `LLM_API_KEY` enforcement (Bedrock exempt for IAM auth).
   - Added 8 unit tests in `tests/unit/test_config.py`.
   - **Tests executed:** `PYTHONPATH=src python3 -m unittest discover -s tests/unit -v` → 8 passed (0.002s).

2. **Afternoon — Local Infra & Healthcheck Module (`cb1cf39`)**
   - Added `docker-compose.yml` (`pgvector/pgvector:pg16`, MinIO + `minio-init` buckets `dataops-raw` and `dataops-quarantine`) and `Makefile`.
   - Added `src/dataops_copilot/infra/health.py` with credential-free host/port parsing, TCP/HTTP probes, and capped exponential backoff retry helper (`wait_for_dependency`).
   - Added 6 unit tests in `tests/unit/test_health.py`.
   - **Tests executed:** `PYTHONPATH=src python3 -m unittest discover -s tests/unit -v` → 14 passed (0.002s).

3. **Evening — CI, Architecture Docs & ADR-001** (this commit)
   - Added `.github/workflows/ci.yml` (`ruff`, `mypy`, `pytest`).
   - Added `README.md`, `docs/architecture.md`, `docs/adr/001-tech-stack.md`, and this `docs/DEVLOG.md`.

### Notes / Environment Caveats

- `ruff`, `mypy`, `pytest`, and Docker were not pre-installed in the offline build sandbox; unit tests were executed via Python 3.11's stdlib `unittest` runner (`14/14` passing). Run `make check` and `make up` once your local `.venv` and Docker daemon are active.
- Commits exist locally in git history; push to `https://github.com/bhargavdundu90-dev/dataops-incident-copilot` after reviewing.

### Day 2 Objectives

1. Structured JSON logging helper (`contextvars` correlation IDs) + unit tests.
2. Live public API batch ingestion client (with rate-limit handling, retries, and immutable raw JSON writer).
3. Schema contract validation + dead-letter quarantine handler for malformed API records.
