import operator
from typing import Annotated, Optional, TypedDict


class CodeFile(TypedDict):
    path: str
    content: str


class Finding(TypedDict):
    file: str
    line: Optional[int]
    category: str  # e.g. "bug", "security", "test-coverage"
    severity: str  # "critical" | "high" | "medium" | "low"
    summary: str
    detail: str


def merge_dicts(left: dict, right: dict) -> dict:
    merged = dict(left or {})
    merged.update(right or {})
    return merged


class ReviewState(TypedDict):
    files: list[CodeFile]
    bug_findings: list[Finding]
    security_findings: list[Finding]
    test_findings: list[Finding]
    errors: Annotated[dict, merge_dicts]
    report: str
    approval_decision: Optional[str]
    saved_path: Optional[str]
