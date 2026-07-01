# AI Worker (Python / FastAPI)

Stateless worker: consumes tasks from RabbitMQ, calls Ollama, publishes results. No DB,
no decisions, no peril calls. See `../docs/LLD.md` §5, `../.claude/rules/ai-worker-python.md`.

## Run
1. Infra + Ollama up (see `../.claude/skills/run-local-stack/SKILL.md`).
2. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. `uvicorn app.main:app --port 8001 --reload`
4. Check `http://localhost:8001/health`.

## What's scaffolded (A3)
`app/main.py` (health + startup hooks), `app/config.py`, `app/schemas.py` (message
contract). Stubs with TODOs: `llm_adapter.py` (A3/C*), `consumer.py` (B3),
`handlers/*` (C1–C3), `prompts/*` (C1–C3).

## Invariants (do not break)
Single consumer, `prefetch=1`; ack-after-success; app-level retry -> DLQ. See ADR-0010.
