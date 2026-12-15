"""
capabilities/registry.py

Capability Registry (authoritative, machine-readable)

- Loads capabilities from capability_registry.json (next to this file)
- Provides lookup helpers
- Implements `python -m capabilities.registry --validate` using ONLY stdlib
  (works on Steam Deck read-only root / no pip)

This file is intended to be the *single source of truth interface* for:
- which capabilities exist (IDs)
- their metadata (risk tier, sudo, remote safety, etc.)
- their execution plan (steps, preconditions, verification)

The JSON file is the source of truth; do not hardcode capability IDs elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import argparse
import json
import os
import re
import sys


# -----------------------------
# Backwards compatibility shim
# -----------------------------
# Older parts of the codebase still do:
#   from capabilities.registry import Capability
# and expect an object with a `.value` attribute.
# We are now registry-json driven, but we keep this tiny type to avoid import breakage.

@dataclass(frozen=True)
class Capability:
    value: str

    def __str__(self) -> str:
        return self.value


# -----------------------------
# Paths
# -----------------------------

def _here() -> str:
    return os.path.dirname(__file__)


def registry_path() -> str:
    return os.path.join(_here(), "capability_registry.json")


def schema_path() -> str:
    return os.path.join(_here(), "capability_registry.schema.json")


# -----------------------------
# Small helpers
# -----------------------------

def _load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# -----------------------------
# Public API
# -----------------------------

def load_registry() -> List[Dict[str, Any]]:
    """
    Load the capability registry JSON (list[capability]).
    Raises FileNotFoundError / JSONDecodeError on failure.
    """
    path = registry_path()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Registry root must be a list, got {type(data).__name__}")
    return data


def all_capability_ids() -> List[str]:
    """Return all capability IDs from the registry (source of truth)."""
    return [c.get("capability_id", "") for c in load_registry()]


def get_capability(capability_id: str) -> Dict[str, Any]:
    """Lookup a capability by ID. Raises KeyError if not found."""
    for c in load_registry():
        if c.get("capability_id") == capability_id:
            return c
    raise KeyError(f"Unknown capability_id: {capability_id}")


def has_capability(capability_id: str) -> bool:
    """True if capability exists in registry."""
    try:
        get_capability(capability_id)
        return True
    except KeyError:
        return False


# -----------------------------
# Built-in validation (stdlib only)
# -----------------------------

CAP_ID_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,64}$")
VER_RE = re.compile(r"^[0-9]+\.[0-9]+$")
STEP_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,64}$")

ALLOWED_TIERS = {"green", "yellow", "red"}
ALLOWED_APPROVAL = {"auto", "human_confirm", "explicit_phrase", "dual_control"}


@dataclass
class ValidationErrorItem:
    path: str
    message: str


def validate_registry_data(reg: Any) -> List[ValidationErrorItem]:
    """
    Validate registry content against key Safety Constitution invariants
    using only stdlib.

    Returns: list of errors; empty list means OK.
    """
    errors: List[ValidationErrorItem] = []

    def err(path: str, msg: str) -> None:
        errors.append(ValidationErrorItem(path=path, message=msg))

    if not isinstance(reg, list) or len(reg) < 1:
        err("$", "Registry must be a non-empty list")
        return errors

    seen_ids: set[str] = set()

    required_cap_fields = [
        "capability_id",
        "version",
        "risk_tier",
        "destructive",
        "requires_sudo",
        "remote_safe",
        "reversible",
        "legal_to_propose",
        "evidence_required",
        "approval_class",
        "risk_disclosure",
        "preconditions",
        "steps",
        "postconditions",
        "verification",
    ]

    required_step_fields = [
        "step_id",
        "argv",
        "needs_sudo",
        "remote_ok",
        "timeout_seconds",
        "expected_exit_codes",
        "artifacts",
        "evidence_outputs",
    ]

    for i, cap in enumerate(reg):
        p = f"$[{i}]"
        if not isinstance(cap, dict):
            err(p, "Capability entry must be an object")
            continue

        for k in required_cap_fields:
            if k not in cap:
                err(f"{p}.{k}", "Missing required field")

        cid = cap.get("capability_id")
        if not isinstance(cid, str):
            err(f"{p}.capability_id", "Must be a string")
        else:
            if not CAP_ID_RE.match(cid):
                err(f"{p}.capability_id", "Must match ^[A-Z][A-Z0-9_]{2,64}$")
            if cid in seen_ids:
                err(f"{p}.capability_id", "Duplicate capability_id")
            seen_ids.add(cid)

        ver = cap.get("version")
        if not isinstance(ver, str) or not VER_RE.match(ver):
            err(f"{p}.version", "Must be 'MAJOR.MINOR' like 1.0")

        tier = cap.get("risk_tier")
        if tier not in ALLOWED_TIERS:
            err(f"{p}.risk_tier", "Must be one of: green, yellow, red")

        appr = cap.get("approval_class")
        if appr not in ALLOWED_APPROVAL:
            err(f"{p}.approval_class", "Must be one of: auto, human_confirm, explicit_phrase, dual_control")

        # Safety Constitution invariants
        if tier == "red":
            if cap.get("remote_safe") is not False:
                err(f"{p}.remote_safe", "RED must have remote_safe=false")
            if appr not in {"explicit_phrase", "dual_control"}:
                err(f"{p}.approval_class", "RED must be explicit_phrase or dual_control")
            steps = cap.get("steps")
            if isinstance(steps, list):
                for j, st in enumerate(steps):
                    if isinstance(st, dict) and st.get("remote_ok") is True:
                        err(f"{p}.steps[{j}].remote_ok", "RED steps must not be remote_ok=true")

        if tier == "green" and appr in {"explicit_phrase", "dual_control"}:
            err(f"{p}.approval_class", "GREEN should not require explicit_phrase/dual_control")

        rd = cap.get("risk_disclosure")
        if not isinstance(rd, str) or len(rd.strip()) < 10:
            err(f"{p}.risk_disclosure", "Must be a meaningful human-facing disclosure (>= 10 chars)")

        evr = cap.get("evidence_required")
        if evr is not None and not isinstance(evr, list):
            err(f"{p}.evidence_required", "Must be a list")
        elif isinstance(evr, list):
            for k, item in enumerate(evr):
                if not isinstance(item, str) or not item.strip():
                    err(f"{p}.evidence_required[{k}]", "Must be a non-empty string")

        steps = cap.get("steps")
        if not isinstance(steps, list) or len(steps) < 1:
            err(f"{p}.steps", "Must be a non-empty list")
        else:
            for j, st in enumerate(steps):
                sp = f"{p}.steps[{j}]"
                if not isinstance(st, dict):
                    err(sp, "Step must be an object")
                    continue

                for k in required_step_fields:
                    if k not in st:
                        err(f"{sp}.{k}", "Missing required field")

                sid = st.get("step_id")
                if not isinstance(sid, str) or not STEP_ID_RE.match(sid):
                    err(f"{sp}.step_id", "Must match ^[a-z][a-z0-9_]{2,64}$")

                # IMPORTANT: enforce argv-only steps; forbid cmd
                if "cmd" in st:
                    err(f"{sp}.cmd", "Forbidden; use argv (array) only")

                argv = st.get("argv")
                if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a.strip() for a in argv):
                    err(f"{sp}.argv", "Must be a non-empty list of strings")

                needs_sudo = st.get("needs_sudo")
                if not isinstance(needs_sudo, bool):
                    err(f"{sp}.needs_sudo", "Must be boolean")

                remote_ok = st.get("remote_ok")
                if not isinstance(remote_ok, bool):
                    err(f"{sp}.remote_ok", "Must be boolean")

                tmo = st.get("timeout_seconds")
                if not isinstance(tmo, int) or not (1 <= tmo <= 7200):
                    err(f"{sp}.timeout_seconds", "Must be integer between 1 and 7200")

                eec = st.get("expected_exit_codes")
                if not isinstance(eec, list) or len(eec) < 1:
                    err(f"{sp}.expected_exit_codes", "Must be a non-empty list of ints")
                else:
                    for k, code in enumerate(eec):
                        if not isinstance(code, int) or not (0 <= code <= 255):
                            err(f"{sp}.expected_exit_codes[{k}]", "Exit code must be int 0..255")

                for arr_field in ["artifacts", "evidence_outputs"]:
                    arr = st.get(arr_field)
                    if not isinstance(arr, list):
                        err(f"{sp}.{arr_field}", "Must be a list")
                    else:
                        for k, item in enumerate(arr):
                            if not isinstance(item, str) or not item.strip():
                                err(f"{sp}.{arr_field}[{k}]", "Must be a non-empty string")

        verif = cap.get("verification")
        if not isinstance(verif, list) or len(verif) < 1:
            err(f"{p}.verification", "Must be a non-empty list")

    return errors


def validate_files() -> Tuple[int, str]:
    """
    Validate the on-disk registry:
    - file exists
    - JSON parses
    - passes built-in invariants

    Returns (exit_code, message)
    """
    path = registry_path()
    if not os.path.exists(path):
        return 2, f"ERROR: Missing registry file: {path}"

    try:
        reg = load_registry()
    except json.JSONDecodeError as e:
        return 1, f"ERROR: Invalid JSON in {path}: {e}"
    except Exception as e:
        return 1, f"ERROR: Failed to load registry {path}: {e}"

    errors = validate_registry_data(reg)
    if errors:
        lines = ["VALIDATION FAILED:"]
        for item in errors:
            lines.append(f" - {item.path}: {item.message}")
        return 1, "\n".join(lines)

    return 0, "OK: capability_registry.json passes built-in safety validation"


def validate_files_strict() -> Tuple[int, str]:
    """
    Strict validation:
    1) Validate registry JSON against capability_registry.schema.json using jsonschema.
    2) Validate built-in safety invariants (the constitutional checks).

    NOTE: This requires you to run under the venv that has jsonschema installed.
    """
    try:
        import jsonschema  # type: ignore
    except Exception as e:
        return 2, f"ERROR: jsonschema not available in this python env: {e}"

    rpath = registry_path()
    spath = schema_path()

    if not os.path.exists(rpath):
        return 2, f"ERROR: Missing registry file: {rpath}"
    if not os.path.exists(spath):
        return 2, f"ERROR: Missing schema file: {spath}"

    try:
        reg = _load_json(rpath)
    except Exception as e:
        return 1, f"ERROR: Failed to parse registry JSON: {e}"

    try:
        sch = _load_json(spath)
    except Exception as e:
        return 1, f"ERROR: Failed to parse schema JSON: {e}"

    try:
        jsonschema.validate(instance=reg, schema=sch)
    except Exception as e:
        return 1, f"VALIDATION FAILED (jsonschema): {e}"

    errors = validate_registry_data(reg)
    if errors:
        lines = ["VALIDATION FAILED (built-in invariants):"]
        for item in errors:
            lines.append(f" - {item.path}: {item.message}")
        return 1, "\n".join(lines)

    return 0, "OK: registry passes jsonschema + built-in safety validation"


# -----------------------------
# CLI
# -----------------------------

def _main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m capabilities.registry")
    ap.add_argument("--validate", action="store_true", help="Validate capability_registry.json (stdlib-only)")
    ap.add_argument(
        "--validate-strict",
        action="store_true",
        help="Validate registry using jsonschema + built-in checks (venv)",
    )
    ap.add_argument("--list", action="store_true", help="List capability IDs")
    ap.add_argument("--show", metavar="CAPABILITY_ID", help="Print a capability object as JSON")
    args = ap.parse_args(argv)

    if args.validate:
        code, msg = validate_files()
        if code == 0:
            print(msg)
        else:
            print(msg, file=sys.stderr)
        return code

    if args.validate_strict:
        code, msg = validate_files_strict()
        if code == 0:
            print(msg)
        else:
            print(msg, file=sys.stderr)
        return code

    if args.list:
        for cid in all_capability_ids():
            print(cid)
        return 0

    if args.show:
        try:
            cap = get_capability(args.show)
        except KeyError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        print(json.dumps(cap, indent=2, sort_keys=True))
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(_main())