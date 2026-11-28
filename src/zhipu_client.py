"""Minimal Zhipu (BigModel) chat client for BuildWatch.

Stdlib only. One call: diagnose a failed build log and return a structured
JSON diagnosis. Mock mode returns a canned diagnosis so the whole loop can
run with no key and no network.
"""

import json
import os
import urllib.request

API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL = "glm-4-flash"

SYSTEM_PROMPT = (
    "You diagnose failed GitHub Actions builds. Reply with JSON only, exactly "
    "these keys: cause (one sentence), confidence (0-1), fixable (bool), "
    "suggested_fix (one concrete step, or empty string), retry_safe (bool). "
    "retry_safe is true ONLY for transient failures (network, runner, timeout, "
    "flaky service). A real code or config error is never retry_safe."
)

MOCK_DIAGNOSIS = {
    "cause": "Gradle build failed: unresolved reference in compileDebugKotlin (mock).",
    "confidence": 0.85,
    "fixable": False,
    "suggested_fix": "Fix the unresolved reference in the failing Kotlin file, then push again.",
    "retry_safe": False,
}


def diagnose(log_text, api_key=None, mock=False, timeout=60):
    """Return a diagnosis dict. Raises RuntimeError on API failure."""
    if mock or not api_key:
        return dict(MOCK_DIAGNOSIS)

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Failed build log:\n\n" + log_text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # network / HTTP error: fail loudly, caller traces it
        raise RuntimeError("zhipu call failed: %s" % exc)
    try:
        content = body["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, ValueError) as exc:
        raise RuntimeError("zhipu returned unparsable diagnosis: %s" % exc)


def load_api_key():
    """Read ZHIPU_API_KEY from the environment or a local .env file."""
    key = os.environ.get("ZHIPU_API_KEY", "").strip()
    if key:
        return key
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("ZHIPU_API_KEY="):
                    return line.split("=", 1)[1].strip()
    return ""
