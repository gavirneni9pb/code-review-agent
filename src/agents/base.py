from langchain_core.messages import HumanMessage, SystemMessage

from ..config import get_llm
from ..llm_utils import call_with_retry, extract_json_array
from ..state import Finding

RESPONSE_FORMAT_INSTRUCTIONS = """
Respond with ONLY a JSON array of findings, no prose, no markdown fences. Each finding is an
object with exactly these keys:
  "line": integer line number the issue starts at, or null if it does not apply to one line
  "severity": one of "critical", "high", "medium", "low"
  "summary": one sentence, <=120 characters
  "detail": 1-3 sentences explaining the concrete risk or failure scenario and a fix
If you find nothing worth flagging, respond with an empty JSON array: []
"""


def run_analysis(state: dict, category: str, system_prompt: str) -> dict:
    llm = get_llm()
    findings: list[Finding] = []
    errors: dict = {}

    for code_file in state["files"]:
        messages = [
            SystemMessage(content=system_prompt + RESPONSE_FORMAT_INSTRUCTIONS),
            HumanMessage(
                content=f"File: {code_file['path']}\n\n```\n{code_file['content']}\n```"
            ),
        ]
        try:
            response = call_with_retry(llm, messages, retries=1)
        except Exception as exc:  # noqa: BLE001
            errors[f"{category}:{code_file['path']}"] = str(exc)
            continue

        for item in extract_json_array(response.content):
            if not isinstance(item, dict):
                continue
            findings.append(
                Finding(
                    file=code_file["path"],
                    line=item.get("line"),
                    category=category,
                    severity=str(item.get("severity", "low")).lower(),
                    summary=item.get("summary", "").strip(),
                    detail=item.get("detail", "").strip(),
                )
            )

    return findings, errors
