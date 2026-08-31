from src.agents.orchestrator import orchestrate, prioritize
from src.llm_utils import extract_json_array


def make_finding(severity, file="a.py", line=1, category="bug"):
    return {
        "file": file,
        "line": line,
        "category": category,
        "severity": severity,
        "summary": f"{severity} issue",
        "detail": "detail",
    }


def test_prioritize_orders_by_severity_then_file_then_line():
    findings = [
        make_finding("low", file="b.py"),
        make_finding("critical", file="b.py"),
        make_finding("critical", file="a.py"),
        make_finding("high"),
    ]
    ordered = prioritize(findings)
    assert [f["severity"] for f in ordered] == ["critical", "critical", "high", "low"]
    assert ordered[0]["file"] == "a.py"  # critical + a.py sorts before critical + b.py


def test_orchestrate_merges_all_three_agents_and_counts_severities():
    state = {
        "bug_findings": [make_finding("medium", category="bug")],
        "security_findings": [make_finding("critical", category="security")],
        "test_findings": [make_finding("low", category="test-coverage")],
        "errors": {},
    }
    result = orchestrate(state)
    report = result["report"]
    assert "3 findings" in report
    assert "1 critical, 0 high, 1 medium, 1 low" in report
    assert "SECURITY" in report or "security" in report


def test_orchestrate_surfaces_agent_errors_without_crashing():
    state = {
        "bug_findings": [],
        "security_findings": [],
        "test_findings": [],
        "errors": {"security:a.py": "API timeout"},
    }
    report = orchestrate(state)["report"]
    assert "Reviewer errors" in report
    assert "API timeout" in report


def test_extract_json_array_strips_reasoning_model_think_block():
    raw = "<think>let me consider this...</think>\n[{\"line\": 1, \"severity\": \"high\"}]"
    parsed = extract_json_array(raw)
    assert parsed == [{"line": 1, "severity": "high"}]


def test_extract_json_array_falls_back_to_empty_list_on_garbage():
    assert extract_json_array("not json at all") == []


def test_extract_json_array_pulls_array_out_of_surrounding_prose():
    raw = 'Here are the findings:\n[{"severity": "low"}]\nThat is all.'
    assert extract_json_array(raw) == [{"severity": "low"}]
