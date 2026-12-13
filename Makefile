.PHONY: setup dev test lint build demo smoke-test
setup:
	uv sync --extra dev
dev:
	uv run uvicorn cineagent.api:app --host 127.0.0.1 --port 8000 --no-access-log
test:
	uv run pytest -q
lint:
	uv run ruff check --select E9,F63,F7,F82 cineagent tests
build:
	uv run python -m compileall -q cineagent
	node --check web/studio.js
demo:
	AGENT_RUNTIME=demo VIDEO_PROVIDER=mock uv run uvicorn cineagent.api:app --host 127.0.0.1 --port 8000 --no-access-log
smoke-test:
	uv run pytest -q tests/test_agent_live.py
