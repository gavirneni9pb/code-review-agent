from ..state import Finding

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def prioritize(findings: list[Finding]) -> list[Finding]:
    return sorted(
        findings,
        key=lambda f: (SEVERITY_RANK.get(f.get("severity", "low"), 3), f["file"], f.get("line") or 0),
    )


def render_report(findings: list[Finding], errors: dict) -> str:
    lines = ["# Code Review Report", ""]

    counts = {sev: 0 for sev in SEVERITY_RANK}
    for f in findings:
        counts[f.get("severity", "low")] = counts.get(f.get("severity", "low"), 0) + 1
    lines.append(
        f"**{len(findings)} findings** — "
        f"{counts.get('critical', 0)} critical, {counts.get('high', 0)} high, "
        f"{counts.get('medium', 0)} medium, {counts.get('low', 0)} low"
    )
    lines.append("")

    if errors:
        lines.append("## Reviewer errors (degraded, not blocking)")
        for key, message in errors.items():
            lines.append(f"- `{key}`: {message}")
        lines.append("")

    if not findings:
        lines.append("No findings.")
        return "\n".join(lines)

    lines.append("## Findings (prioritized by severity)")
    lines.append("")
    for f in prioritize(findings):
        location = f["file"] + (f":{f['line']}" if f.get("line") else "")
        lines.append(f"### [{f.get('severity', 'low').upper()}] {f.get('category')} — {location}")
        lines.append(f"{f.get('summary', '')}")
        lines.append("")
        lines.append(f.get("detail", ""))
        lines.append("")

    return "\n".join(lines)


def orchestrate(state: dict) -> dict:
    all_findings = (
        state.get("bug_findings", [])
        + state.get("security_findings", [])
        + state.get("test_findings", [])
    )
    report = render_report(all_findings, state.get("errors", {}))
    return {"report": report}
