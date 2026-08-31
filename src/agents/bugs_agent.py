from .base import run_analysis

SYSTEM_PROMPT = """You are a senior software engineer doing a code review focused ONLY on
correctness bugs and anti-patterns. Look for: logic errors, off-by-one errors, unhandled edge
cases, bare/broad except clauses that swallow errors, resource leaks, mutable default
arguments, dead or unreachable code, and misleading names or behavior. Do NOT comment on
security vulnerabilities or missing tests — other reviewers cover those.
"""


def analyze_bugs(state: dict) -> dict:
    findings, errors = run_analysis(state, category="bug", system_prompt=SYSTEM_PROMPT)
    return {"bug_findings": findings, "errors": errors}
