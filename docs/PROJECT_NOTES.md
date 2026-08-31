# Project Documentation — Code Review Agent (Week 3)

## Overview

Multi-agent code review system: 3 specialist LangGraph nodes (bugs/anti-patterns, security
vulnerabilities, test-coverage) run in parallel over a set of files, an orchestrator node
merges and prioritizes their findings by severity into a Markdown report, and a human approval
gate (LangGraph `interrupt()`) sits between the drafted report and the one write action in the
whole system (saving it to disk). Built on Track 2 (LangChain + LangGraph), model calls routed
through Nebius Token Factory.

Full architecture and the filled-out agent framework: [framework.md](framework.md). Setup/run
instructions: [../README.md](../README.md).

## Datasets used

Rather than hand-write buggy sample code, I pulled 3 real files from
[adeyosemanputra/pygoat](https://github.com/adeyosemanputra/pygoat) — OWASP's intentionally
vulnerable Django training app:

- `samples/sample_1_pygoat_views.py` — curated excerpt of `introduction/views.py` covering the
  SQL injection, insecure deserialization, command injection, and weak-crypto lab views.
- `samples/sample_2_pygoat_utility.py` — `introduction/utility.py` in full (58 lines): dead
  code, a no-op "filter" function, an unclosed file handle, and a broken custom hash.
- `samples/sample_3_pygoat_settings.py` — `pygoat/settings.py` in full: hardcoded
  `SECRET_KEY`, `DEBUG=True`, a malformed `ALLOWED_HOSTS` entry.

This gave the security agent real vulnerabilities to catch instead of contrived ones, which
made it possible to actually score the agent (did it find the known issues, yes/no) rather than
just eyeballing plausibility.

## Prompts used during vibe coding

Working with Claude Code in this session, the prompt sequence was roughly:

1. Reviewed the Week 3 handout PDF and confirmed the Code Review Agent use case.
2. Asked two blocking questions up front rather than guessing: which LLM backend (chose Nebius
   Token Factory, since the handout calls it out for cohort comparison) and what the 3 test
   samples should be (chose "a public open-source repo" over synthetic samples, for realism).
3. Had it scaffold the LangGraph app: state schema, 3 analysis agents sharing one helper
   (`run_analysis`) parameterized by a category-specific system prompt, a pure-Python
   orchestrator (deliberately no LLM call for merging/sorting — that's deterministic logic),
   and the graph wiring with an `interrupt()`-gated save step.
4. Asked it to write unit tests for the orchestrator's merge/priority logic and the JSON
   extraction utility *before* running anything against the live API, so the deterministic
   parts were verified cheaply first.

## Iterations / things that broke

- **Wrong default model name.** Nebius's own quickstart doc gives `deepseek-ai/DeepSeek-R1-0528`
  as the example model, but that ID 404'd against the actual Token Factory API. Queried
  `client.models.list()` directly and switched the default to
  `meta-llama/Llama-3.3-70B-Instruct` — a plain instruct model, which also sidesteps having to
  parse `<think>...</think>` reasoning blocks out of R1's output.
- **LLM output isn't reliably clean JSON.** Even with an explicit "respond with ONLY a JSON
  array" instruction, models wrap it in prose or code fences sometimes. `extract_json_array()`
  strips `<think>` blocks, strips code fences, and falls back to regex-extracting the first
  `[...]` block, returning `[]` (not raising) if all of that fails — so one malformed response
  degrades that finding, not the whole run.
- **Fan-in works without extra reducers.** Each of the 3 analysis nodes writes to its own state
  key (`bug_findings`, `security_findings`, `test_findings`), so LangGraph's default
  last-write-wins is fine for those; only the shared `errors` dict (any node can write to it)
  needed a custom merge reducer to avoid a concurrent-update conflict on the parallel branches.
- **Tested the human-in-the-loop path both ways**, not just the happy path: ran once with
  `--auto-approve` (report saved) and once piping `n` into the interactive prompt (report
  correctly *not* written, prior saved report left untouched) — confirms the write gate
  actually gates, rather than just existing for show.

## Result / observations

On the 3-sample run: 52 total findings, 13 flagged critical. All 4 of the seeded critical
vulnerabilities (SQL injection via string concatenation, `pickle.loads` on a user-controlled
cookie, `subprocess(shell=True)` command injection, `eval()`-based RCE) were caught by the
security agent with correct file/line attribution, plus the hardcoded `SECRET_KEY` and
`DEBUG=True` misconfiguration. Zero unhandled crashes across the run. Biggest limitation
observed: with 3 independent agents reading full file context, redundant/overlapping findings
across categories are common (e.g. bugs, security, and test-coverage all flagging the same
`eval()` line from their own angle) — the report doesn't currently dedupe near-identical
findings across agents, which would be the natural next iteration.
