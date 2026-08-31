import json
import re

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
JSON_ARRAY = re.compile(r"\[.*\]", re.DOTALL)


def extract_json_array(raw_text: str) -> list:
    """Best-effort extraction of a JSON array from an LLM response.

    Reasoning models (e.g. DeepSeek-R1) prepend a <think>...</think> block before
    the actual answer, and models in general like to wrap JSON in prose or code
    fences. Strip those layers before parsing, and fall back to an empty list
    rather than raising, so one malformed response never crashes the whole review.
    """
    text = THINK_BLOCK.sub("", raw_text).strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = JSON_ARRAY.search(text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return []


def call_with_retry(llm, messages, retries: int = 1):
    """Invoke the LLM, retrying once on transport/API errors before giving up."""
    last_error = None
    for attempt in range(retries + 1):
        try:
            return llm.invoke(messages)
        except Exception as exc:  # noqa: BLE001 - genuinely want to catch any provider error
            last_error = exc
    raise last_error
