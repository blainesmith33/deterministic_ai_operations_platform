# planner/materialize_plan.py
"""
Capability → Execution Plan materialization (pure function).

Input registry entry keys (as provided):
- capability_id, version, risk_tier, destructive, requires_sudo, remote_safe, reversible, legal_to_propose
- evidence_required, approval_class, risk_disclosure, preconditions, postconditions, verification
- steps[]: step_id, needs_sudo, remote_ok, timeout_seconds, expected_exit_codes, artifacts, evidence_outputs, argv[]

This module is PURE:
- No filesystem access
- No command execution
- No prompting

Determinism:
- plan_id = BLAKE3(canonical JSON of plan with created_at and plan_id omitted)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional
import json
import re


# ---------------------------
# Exceptions
# ---------------------------

class PlanMaterializationError(Exception):
    pass

class CapabilityShapeError(PlanMaterializationError):
    pass

class TemplateResolutionError(PlanMaterializationError):
    pass

class UnsafeArgvError(PlanMaterializationError):
    pass


# ---------------------------
# Hashing (BLAKE3)
# ---------------------------

def blake3_hex(data: bytes) -> str:
    try:
        from blake3 import blake3  # type: ignore
    except Exception as e:  # pragma: no cover
        raise PlanMaterializationError(
            "Missing dependency: blake3. Install the 'blake3' Python package."
        ) from e
    return blake3(data).hexdigest()


# ---------------------------
# Canonical JSON
# ---------------------------

def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


# ---------------------------
# Shape validation helpers
# ---------------------------

_REQUIRED_CAP_FIELDS = (
    "capability_id",
    "version",
    "risk_tier",
    "approval_class",
    "risk_disclosure",
    "steps",
    "preconditions",
    "postconditions",
    "verification",
    "evidence_required",
)

_REQUIRED_STEP_FIELDS = (
    "step_id",
    "needs_sudo",
    "remote_ok",
    "timeout_seconds",
    "expected_exit_codes",
    "artifacts",
    "evidence_outputs",
    "argv",
)

def _require_fields(obj: Mapping[str, Any], fields: tuple, what: str) -> None:
    missing = [k for k in fields if k not in obj]
    if missing:
        raise CapabilityShapeError(f"{what} missing required fields: {missing}")

def _nonempty_str(v: Any, field: str) -> str:
    if not isinstance(v, str) or not v:
        raise CapabilityShapeError(f"Field '{field}' must be a non-empty string.")
    return v

def _bool(v: Any, field: str) -> bool:
    if not isinstance(v, bool):
        raise CapabilityShapeError(f"Field '{field}' must be boolean.")
    return v

def _list(v: Any, field: str) -> List[Any]:
    if not isinstance(v, list):
        raise CapabilityShapeError(f"Field '{field}' must be an array.")
    return v

def _int(v: Any, field: str) -> int:
    if not isinstance(v, int):
        raise CapabilityShapeError(f"Field '{field}' must be an integer.")
    return v


# ---------------------------
# Template resolution ({{param}})
# ---------------------------

_PARAM_RE = re.compile(r"\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}")

def resolve_double_brace_templates(argv: List[Any], params: Mapping[str, Any]) -> List[str]:
    if not isinstance(argv, list) or not argv:
        raise CapabilityShapeError("step.argv must be a non-empty array.")
    resolved: List[str] = []

    def stringify(x: Any) -> str:
        if x is None:
            return ""
        if isinstance(x, (bool, int, float, str)):
            return str(x)
        return str(x)

    for tok in argv:
        if not isinstance(tok, str):
            raise CapabilityShapeError("step.argv tokens must be strings.")

        def repl(m: re.Match) -> str:
            key = m.group(1)
            if key not in params:
                raise TemplateResolutionError(f"Missing parameter for template: {key}")
            return stringify(params[key])

        out = _PARAM_RE.sub(repl, tok)
        resolved.append(out)

    return resolved


# ---------------------------
# Optional sudo enforcement
# ---------------------------

def assert_no_sudo_in_argv(argv: List[str]) -> None:
    for tok in argv:
        if tok.strip().lower() == "sudo":
            raise UnsafeArgvError("argv contains forbidden token 'sudo'.")
        if re.search(r"(^|\s)sudo(\s|$)", tok, flags=re.IGNORECASE):
            raise UnsafeArgvError("argv contains forbidden sudo-like content.")


# ---------------------------
# Plan container
# ---------------------------

@dataclass(frozen=True)
class ExecutionPlan:
    plan: Dict[str, Any]

    @property
    def plan_id(self) -> str:
        return str(self.plan.get("plan_id", ""))


# ---------------------------
# Public API
# ---------------------------

def materialize_plan(
    capability: Mapping[str, Any],
    user_parameters: Optional[Mapping[str, Any]],
    registry_hash: str,
    *,
    schema_version: str = "execution-plan-v1",
    created_at: Optional[str] = None,
    enforce_no_sudo_in_argv: bool = False,
) -> ExecutionPlan:
    """
    Materialize an execution plan from a single capability entry.

    enforce_no_sudo_in_argv:
      - False (default): materializer mirrors your current registry content, even if it contains 'sudo'
      - True: hard-fails if any argv token includes sudo
    """
    if user_parameters is None:
        user_parameters = {}
    if not isinstance(user_parameters, Mapping):
        raise CapabilityShapeError("user_parameters must be an object/dict.")

    _require_fields(capability, _REQUIRED_CAP_FIELDS, "Capability")

    cap_id = _nonempty_str(capability.get("capability_id"), "capability_id")
    cap_ver = _nonempty_str(capability.get("version"), "version")

    risk_tier = _nonempty_str(capability.get("risk_tier"), "risk_tier")
    if risk_tier not in ("green", "yellow", "red"):
        raise CapabilityShapeError(f"Unknown risk_tier: {risk_tier!r}")

    approval_class = _nonempty_str(capability.get("approval_class"), "approval_class")
    risk_disclosure = _nonempty_str(capability.get("risk_disclosure"), "risk_disclosure")

    # audit properties (copied through)
    destructive = _bool(capability.get("destructive"), "destructive")
    requires_sudo = _bool(capability.get("requires_sudo"), "requires_sudo")
    remote_safe = _bool(capability.get("remote_safe"), "remote_safe")
    reversible = _bool(capability.get("reversible"), "reversible")
    legal_to_propose = _bool(capability.get("legal_to_propose"), "legal_to_propose")

    evidence_required = _list(capability.get("evidence_required"), "evidence_required")
    preconditions = _list(capability.get("preconditions"), "preconditions")
    postconditions = _list(capability.get("postconditions"), "postconditions")
    verification = _list(capability.get("verification"), "verification")

    steps_in = _list(capability.get("steps"), "steps")

    if created_at is None:
        created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    steps_out: List[Dict[str, Any]] = []
    for i, step in enumerate(steps_in):
        if not isinstance(step, Mapping):
            raise CapabilityShapeError(f"steps[{i}] must be an object.")
        _require_fields(step, _REQUIRED_STEP_FIELDS, f"steps[{i}]")

        step_id = _nonempty_str(step.get("step_id"), "step_id")
        needs_sudo_step = _bool(step.get("needs_sudo"), "needs_sudo")
        remote_ok = _bool(step.get("remote_ok"), "remote_ok")
        timeout_seconds = _int(step.get("timeout_seconds"), "timeout_seconds")

        expected_exit_codes = _list(step.get("expected_exit_codes"), "expected_exit_codes")
        artifacts = _list(step.get("artifacts"), "artifacts")
        evidence_outputs = _list(step.get("evidence_outputs"), "evidence_outputs")
        argv_in = _list(step.get("argv"), "argv")

        argv = resolve_double_brace_templates(argv_in, user_parameters)

        if enforce_no_sudo_in_argv:
            assert_no_sudo_in_argv(argv)

        steps_out.append(
            {
                "step_id": step_id,
                "timeout_seconds": timeout_seconds,
                "expected_exit_codes": expected_exit_codes,
                "artifacts": artifacts,
                "evidence_outputs": evidence_outputs,
                "remote_ok": remote_ok,
                "needs_sudo": bool(needs_sudo_step),
                "argv": argv,
            }
        )

    plan_body: Dict[str, Any] = {
        "schema_version": schema_version,
        "created_at": created_at,

        "capability": {
            "capability_id": cap_id,
            "version": cap_ver,
            "registry_hash": registry_hash,
        },

        "risk": {
            "risk_tier": risk_tier,
            "approval_class": approval_class,
            "risk_disclosure": risk_disclosure,
        },

        "properties": {
            "destructive": destructive,
            "requires_sudo": requires_sudo,
            "remote_safe": remote_safe,
            "reversible": reversible,
            "legal_to_propose": legal_to_propose,
        },

        "intent": {
            "parameters": dict(user_parameters),
        },

        "evidence": {
            "evidence_required": evidence_required,
            "preconditions": preconditions,
            "postconditions": postconditions,
            "verification": verification,
        },

        "execution": {
            "engine": "argv",
            "steps": steps_out,
        },

        "approvals": {
            "required": True if risk_tier in ("yellow", "red") else False,
            "satisfied": False,
        },

        "forensics": {
            "derivation_inputs": [
                "capability.capability_id",
                "capability.version",
                "intent.parameters",
                "schema_version",
                "registry_hash",
            ],
        },
    }

    # Deterministic hash excludes created_at and plan_id
    hash_material = dict(plan_body)
    hash_material.pop("created_at", None)
    hash_material.pop("plan_id", None)
    if isinstance(hash_material.get("forensics"), dict):
        f = dict(hash_material["forensics"])
        f.pop("plan_hash", None)
        hash_material["forensics"] = f

    plan_hash = blake3_hex(canonical_json_bytes(hash_material))
    plan_body["plan_id"] = plan_hash
    plan_body["forensics"]["plan_hash"] = plan_hash

    return ExecutionPlan(plan=plan_body)


def plan_storage_path(plan_id: str, *, base_dir: str = "plans", schema_version: str = "execution-plan-v1") -> str:
    if not isinstance(plan_id, str) or not plan_id:
        raise ValueError("plan_id must be non-empty.")
    return f"{base_dir}/{schema_version}/{plan_id}.json"