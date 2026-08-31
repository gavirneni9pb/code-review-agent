# Code Review Agent

A multi-agent code review system built with LangChain + LangGraph. Three specialist agents
(bugs/anti-patterns, security vulnerabilities, test-coverage gaps) analyze files in parallel;
an orchestrator merges their findings into a single severity-prioritized report; a human
approves the report before it's written to disk.

See [docs/framework.md](docs/framework.md) for the full agent design (one-liner + framework
table) and [docs/PROJECT_NOTES.md](docs/PROJECT_NOTES.md) for build notes, prompts, and
iterations.

## Architecture

```
                 ┌──────────┐
        ┌───────▶│  bugs    │───────┐
        │        └──────────┘       │
┌───────┴──┐     ┌──────────┐       ▼      ┌──────────────┐     ┌────────────────┐     ┌─────────────┐
│  START   │────▶│ security │──────────────▶│ orchestrator │────▶│ human_approval  │────▶│ save_report │
└───────┬──┘     └──────────┘       ▲      │ (merge+rank) │     │  (interrupt)    │     └─────────────┘
        │        ┌──────────┐       │      └──────────────┘     └────────────────┘
        └───────▶│  tests   │───────┘
                 └──────────┘
```

Each analysis node (`src/agents/bugs_agent.py`, `security_agent.py`,
`test_coverage_agent.py`) shares one helper (`src/agents/base.py`) that loops over the target
files, calls the LLM with a category-specific system prompt, retries once on failure, and
degrades gracefully (records the error, keeps going) rather than crashing the run.

The orchestrator (`src/agents/orchestrator.py`) is pure Python — no LLM call — since merging
and sorting findings by severity is deterministic logic, not something worth spending a model
call on. It's covered by unit tests in `tests/test_orchestrator.py`.

`src/graph.py` wires it together with LangGraph, including an `interrupt()` before the only
write action in the whole agent (saving the report file), backed by a `MemorySaver`
checkpointer so the graph can pause and resume across the human's decision.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
pip install -r requirements.txt

cp .env.example .env          # then fill in NEBIUS_API_KEY
```

Get a key at [tokenfactory.nebius.com](https://tokenfactory.nebius.com/). The default model
is `meta-llama/Llama-3.3-70B-Instruct`; run `python -c "from openai import OpenAI; ..."` (or
check the Nebius console) if you want to see the full current model list.

## Run

```bash
# Review the 3 bundled samples (from OWASP's PyGoat training app), with an interactive
# approve/reject prompt before the report is saved:
python -m src.cli

# Review specific files:
python -m src.cli path/to/file1.py path/to/file2.py

# Skip the interactive prompt (for CI/demo runs):
python -m src.cli --auto-approve
```

The approved report is written to `outputs/review_report.md`.

## Test

```bash
pytest tests/ -v
```

## Sample data

`samples/` contains 3 excerpts from
[adeyosemanputra/pygoat](https://github.com/adeyosemanputra/pygoat), OWASP's intentionally
vulnerable Django app used for security training. They were chosen so the security agent has
real vulnerabilities to find (SQL injection, insecure deserialization, command injection,
`eval()`-based RCE, hardcoded secrets, `DEBUG=True`) rather than needing hand-written bugs.
