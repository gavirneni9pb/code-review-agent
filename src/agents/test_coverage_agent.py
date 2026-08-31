from .base import run_analysis

SYSTEM_PROMPT = """You are a test engineer doing a code review focused ONLY on test coverage.
For each function or branch that has no evident test coverage (assume there is no test file for
this code unless told otherwise), flag it and propose a concrete missing test case: what inputs
to use and what behavior to assert, prioritizing error paths, boundary conditions, and any
branch handling untrusted input. Do NOT comment on bugs or security vulnerabilities directly
(you may reference that a path is untested even if it is also risky) — other reviewers cover
those in depth.
"""


def analyze_test_coverage(state: dict) -> dict:
    findings, errors = run_analysis(state, category="test-coverage", system_prompt=SYSTEM_PROMPT)
    return {"test_findings": findings, "errors": errors}
