from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from fix_classifier import Fix, FixClass
from capabilities.registry import all_capability_ids

# Local llama.cpp server (OpenAI-compatible)
LLAMA_SERVER_URL = os.environ.get("AI_AGENT_LLAMA_URL", "http://127.0.0.1:8080").rstrip("/")
LLAMA_MODEL = os.environ.get("AI_AGENT_LLAMA_MODEL", "tinyllama")

def _clip_text_for_ctx(text: str, *, max_chars: int) -> str:
    """
    Context guardrail for small n_ctx models/servers.
    Keeps head+tail so we retain both system summary and most recent errors.
    """
    text = text.strip()
    if max_chars <= 0:
        return ""
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    return text[:half] + "\n\n...[snip]...\n\n" + text[-half:]



def _capability_values() -> list[str]:
    # Source of truth is capability_registry.json
    return all_capability_ids()


def _safe_fallback(diagnostics_text: str) -> list[Fix]:
    """
    Safe fallback if LLM is unavailable or output is invalid.
    Uses registry-era capability_id strings (from capability_registry.json),
    not Enum values.
    """
    fixes: list[Fix] = []
    fix_id = 1

    text = diagnostics_text.lower()
    valid_caps = set(_capability_values())

    def _cap_or_none(cap_id: str) -> str:
        # Fail-closed: if registry doesn't contain the capability, don't emit it.
        return cap_id if cap_id in valid_caps else "NONE"

    if any(keyword in text for keyword in [
        "battery", "power_supply", "charge", "acpi", "upower", "energy", "capacity"
    ]):
        fixes.append(Fix(
            id=fix_id,
            title="Analyze battery and power health",
            command=_cap_or_none("BATTERY_STATUS"),
            fix_class=FixClass.AUTO_SAFE,
            rationale="Diagnostics indicate battery or power-related data (fallback matcher)",
        ))
        fix_id += 1

    if any(keyword in text for keyword in [
        "thermal", "throttle", "cpu frequency", "governor", "power save", "power mode"
    ]):
        fixes.append(Fix(
            id=fix_id,
            title="Apply safe power management tuning",
            command=_cap_or_none("POWER_TUNING"),
            fix_class=FixClass.AUTO_SAFE,
            rationale="System shows signs of power or thermal inefficiency (fallback matcher)",
        ))
        fix_id += 1

    if any(keyword in text for keyword in [
        "corrupt", "failed", "missing", "integrity", "fsck", "sfc", "dism", "package"
    ]):
        fixes.append(Fix(
            id=fix_id,
            title="Check system integrity",
            command=_cap_or_none("SYSTEM_INTEGRITY"),
            fix_class=FixClass.AUTO_DANGEROUS,
            rationale="Diagnostics indicate possible system or package corruption (fallback matcher)",
        ))
        fix_id += 1

    # Remove any NONE entries we accidentally produced due to missing registry IDs
    fixes = [f for f in fixes if f.command != "NONE"]

    if not fixes:
        fixes.append(Fix(
            id=1,
            title="No automated fixes applicable",
            command="NONE",
            fix_class=FixClass.IGNORE,
            rationale="No known diagnostic patterns matched (fallback matcher)",
        ))

    return fixes


import urllib.error

def _post_json(url: str, payload: dict[str, Any], timeout_s: int = 60) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM HTTP {e.code}: {body}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"LLM connection error: {e}")


def _extract_json_object(text: str) -> dict[str, Any]:
    """
    Extract first JSON object from model output (in case it adds extra text).
    """
    text = text.strip()

    if text.startswith("{") and text.endswith("}"):
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        obj = json.loads(text[start:end + 1])
        if isinstance(obj, dict):
            return obj

    raise ValueError("No valid JSON object found in model output")


def _clip_text_for_ctx(text: str, *, max_chars: int = 6000) -> str:
    """
    Cheap context guardrail: limits input size so we don't exceed small n_ctx (e.g. 2048).
    We keep the *end* because it often contains the most recent errors + battery info.
    """
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[-max_chars:]


def analyze_diagnostics(diagnostics_text: str) -> list[Fix]:
    """
    Uses local llama.cpp server to propose capability-based fixes.
    Never emits shell commands; only selects from Capability enum values.

    If the server is down or output is invalid -> safe fallback matcher.
    """
    caps = _capability_values()
    max_chars = int(os.environ.get("AI_AGENT_MAX_DIAG_CHARS", "1500"))
    diagnostics_text = _clip_text_for_ctx(diagnostics_text, max_chars=max_chars)
    caps_set = set(caps)

    system_prompt = (
        "You are a cautious Linux diagnostic assistant embedded in a local-first repair tool. "
        "You must ONLY propose actions by selecting from the allowed capability strings. "
        "Never output shell commands, package installs, or destructive actions. "
        "Return STRICT JSON only—no prose."
    )

    # Make the model’s job easy: pick from a menu, and keep output schema strict.
    user_prompt = (
        "Choose up to 5 next diagnostic actions based on the diagnostics text.\n\n"
        f"Allowed capabilities (use EXACT strings or NONE): {caps}\n\n"
        "Return STRICT JSON matching exactly:\n"
        "{\n"
        '  "fixes": [\n'
        "    {\n"
        '      "title": "short title",\n'
        '      "capability": "EXACT capability string from allowed list, or NONE",\n'
        '      "fix_class": "AUTO_SAFE|AUTO_DANGEROUS|MANUAL_ONLY|IGNORE",\n'
        '      "rationale": "one concise sentence referencing diagnostics"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "Diagnostics:\n-----\n"
        f"{diagnostics_text}\n"
        "-----\n"
    )

    try:
        resp = _post_json(
            f"{LLAMA_SERVER_URL}/v1/chat/completions",
            {
                "model": LLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 600,
            },
            timeout_s=90,
        )

        content = resp["choices"][0]["message"]["content"]
        obj = _extract_json_object(content)

        fixes_in = obj.get("fixes", [])
        if not isinstance(fixes_in, list):
            raise ValueError("JSON schema error: fixes is not a list")

        fixes: list[Fix] = []
        fix_id = 1

        for item in fixes_in:
            if not isinstance(item, dict):
                continue

            title = str(item.get("title", "")).strip() or "Suggested action"
            capability = str(item.get("capability", "")).strip()
            fix_class_s = str(item.get("fix_class", "IGNORE")).strip()
            rationale = str(item.get("rationale", "")).strip() or "No rationale provided"

            # Fix class validation
            try:
                fix_class = FixClass(fix_class_s)
            except Exception:
                fix_class = FixClass.IGNORE

            # Capability validation
            if capability == "NONE":
                cmd = "NONE"
            elif capability in caps_set:
                cmd = capability
            else:
                # Skip invalid capability strings entirely
                continue

            # De-dupe repeated capabilities (common with small models)
            if cmd != "NONE" and any(f.command == cmd for f in fixes):
                continue

            fixes.append(Fix(
                id=fix_id,
                title=title,
                command=cmd,
                fix_class=fix_class,
                rationale=rationale,
            ))
            fix_id += 1

            if len(fixes) >= 5:
                break

        if not fixes:
            return _safe_fallback(diagnostics_text)

        return fixes

    except Exception as e:
        # Make the real failure visible in console + logs
        print(f"\nLLM ERROR (raw): {e}\n")

        # Keep it safe and useful: try heuristic fallback first
        fallback = _safe_fallback(diagnostics_text)
        if any(f.command != "NONE" for f in fallback):
            return fallback

        # Otherwise return a single IGNORE fix that contains the full error
        return [Fix(
            id=1,
            title="LLM unavailable; no automated fixes",
            command="NONE",
            fix_class=FixClass.IGNORE,
            rationale=f"LLM error: {e}",
        )]



def main() -> None:
    with open("xps_diagnostics.txt", "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    fixes = analyze_diagnostics(text)

    executable = [fx.command for fx in fixes if fx.command != "NONE"]

    with open("suggested_fixes.txt", "w", encoding="utf-8") as f:
        for cmd in executable:
            f.write(cmd + "\n")

    print("Wrote suggested_fixes.txt")
    for fx in fixes:
        print(f"- {fx.title}: {fx.command} ({fx.fix_class.value})")


if __name__ == "__main__":
    main()