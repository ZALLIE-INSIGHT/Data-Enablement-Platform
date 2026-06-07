# CLAUDE.md - Fleet Developer Guide

## Execution Commands
- Run ETL Pipeline: `uv run python src/fleet/cli.py`
- Run Test Suite: `uv run pytest`

## Architecture Requirements
- Follow decoupled 4-layer bounds (`cli.py`, `io.py`, `transform.py`, `validate.py`).
- No DuckDB or file I/O operations inside `transform.py` or `validate.py`.