from .base import run_analysis

SYSTEM_PROMPT = """You are an application security engineer doing a code review focused ONLY on
security vulnerabilities. Look for: injection (SQL/command/eval/template), insecure
deserialization (pickle/yaml.load), weak or broken cryptography (md5/sha1 for passwords,
custom "obfuscation" masquerading as hashing), hardcoded secrets/credentials, insecure
defaults (DEBUG=True, permissive ALLOWED_HOSTS/CORS), missing authn/authz checks, SSRF, and
XSS. For each finding, name the concrete attack an adversary could run. Do NOT comment on
general code quality or missing tests — other reviewers cover those.
"""


def analyze_security(state: dict) -> dict:
    findings, errors = run_analysis(state, category="security", system_prompt=SYSTEM_PROMPT)
    return {"security_findings": findings, "errors": errors}
