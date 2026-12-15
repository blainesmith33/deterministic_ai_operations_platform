# planner/materialize_plan.py
"""
Capability → Execution Plan materialization (pure function).

Aligned to current capabilities/registry.py behavior:
- argv-only model (no cmd)
- DOES NOT forbid 'sudo' in argv (because registry validators do not forbid it today)
- Deterministic plan_id = BLAKE3(canonical JSON of plan with created_at and plan_id omitted)

Input registry capability keys (as implemented):
- capability_id, version, risk_tier, destructive, requires_sudo, remote_safe, reversible, legal_to_propose
- evidence_required, approval_class, risk_disclosure
- preconditions, postconditions, verification
- steps[]: step_id, argv, needs_sudo, remote_ok, timeout_seconds, expected_exit_codes, artifacts, evidence_outputs

Template style supported:
- {{param_name}} inside argv tokens, preconditions, postconditions, verification strings.

No side effects:
- No filesystem access
- No command execution
- No prompting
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
# Helpers: type checks
# ---------------------------

def _nonempty_str(v: Any, field: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise CapabilityShapeError(f"Field '{field}' must be a non-empty string.")
    return v

def _bool(v: Any, field: str) -> bool:
    if not isinstance(v, bool):
        raise CapabilityShapeError(f"Field '{field}' must be boolean.")
    return v

def _int(v: Any, field: str) -> int:
    if not isinstance(v, int):
        raise CapabilityShapeError(f"Field '{field}' must be an integer.")
    return v

def _list(v: Any, field: str) -> List[Any]:
    if not isinstance(v, list):
        raise CapabilityShapeError(f"Field '{field}' must be a list.")
    return v

def _dict(v: Any, field: str) -> Dict[str, Any]:
    if not isinstance(v, dict):
        raise CapabilityShapeError(f"Field '{field}' must be an object.")
    return v


# ---------------------------
# Templates: {{param}}
# ---------------------------

_PARAM_RE = re.compile(r"\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}")

def _stringify_param(x: Any) -> str:
    if x is None:
        return ""
    if isinstance(x, (bool, int, float, str)):
        return str(x)
    # deterministic fallback
    return str(x)

def resolve_templates_in_string(s: str, params: Mapping[str, Any]) -> str:
    def repl(m: re.Match) -> str:
        key = m.group(1)
        if key not in params:
            raise TemplateResolutionError(f"Missing parameter for template: {key}")
        return _stringify_param(params[key])

    return _PARAM_RE.sub(repl, s)

def resolve_templates_in_argv(argv: List[Any], params: Mapping[str, Any]) -> List[str]:
    if not isinstance(argv, list) or not argv:
        raise CapabilityShapeError("step.argv must be a non-empty list.")
    out: List[str] = []
    for i, tok in enumerate(argv):
        if not isinstance(tok, str) or not tok.strip():
            raise CapabilityShapeError(f"step.argv[{i}] must be a non-empty string.")
        out.append(resolve_templates_in_string(tok, params))
    return out

def resolve_templates_in_str_list(items: List[Any], params: Mapping[str, Any], field: str) -> List[str]:
    out: List[str] = []
    for i, it in enumerate(items):
        if not isinstance(it, str):
            raise CapabilityShapeError(f"{field}[{i}] must be a string.")
        out.append(resolve_templates_in_string(it, params))
    return out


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
# Materializer
# ---------------------------

_REQUIRED_CAP_FIELDS = [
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

_REQUIRED_STEP_FIELDS = [
    "step_id",
    "argv",
    "needs_sudo",
    "remote_ok",
    "timeout_seconds",
    "expected_exit_codes",
    "artifacts",
    "evidence_outputs",
]

def materialize_plan(
    capability: Mapping[str, Any],
    user_parameters: Optional[Mapping[str, Any]],
    registry_hash: str,
    *,
    schema_version: str = "execution-plan-v1",
    created_at: Optional[str] = None,
) -> ExecutionPlan:
    """
    Pure plan materialization.
    - Resolves {{params}} in argv + pre/post/verification strings
    - Copies registry metadata for audit
    - Computes deterministic plan_id
    """
    if user_parameters is None:
        user_parameters = {}
    if not isinstance(user_parameters, Mapping):
        raise CapabilityShapeError("user_parameters must be an object/dict.")

    cap = _dict(dict(capability), "capability")  # ensure mutable local copy

    # Required fields
    for k in _REQUIRED_CAP_FIELDS:
        if k not in cap:
            raise CapabilityShapeError(f"Capability missing required field: {k}")

    cap_id = _nonempty_str(cap.get("capability_id"), "capability_id")
    cap_ver = _nonempty_str(cap.get("version"), "version")
    risk_tier = _nonempty_str(cap.get("risk_tier"), "risk_tier")
    approval_class = _nonempty_str(cap.get("approval_class"), "approval_class")
    risk_disclosure = _nonempty_str(cap.get("risk_disclosure"), "risk_disclosure")

    destructive = _bool(cap.get("destructive"), "destructive")
    requires_sudo = _bool(cap.get("requires_sudo"), "requires_sudo")
    remote_safe = _bool(cap.get("remote_safe"), "remote_safe")
    reversible = _bool(cap.get("reversible"), "reversible")
    legal_to_propose = _bool(cap.get("legal_to_propose"), "legal_to_propose")

    evidence_required = _list(cap.get("evidence_required"), "evidence_required")
    preconditions = _list(cap.get("preconditions"), "preconditions")
    postconditions = _list(cap.get("postconditions"), "postconditions")
    verification = _list(cap.get("verification"), "verification")

    steps_in = _list(cap.get("steps"), "steps")
    if len(steps_in) < 1:
        raise CapabilityShapeError("steps must be a non-empty list.")

    # created_at informational (excluded from hash)
    if created_at is None:
        created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    # Resolve text lists
    preconditions_r = resolve_templates_in_str_list(preconditions, user_parameters, "preconditions")
    postconditions_r = resolve_templates_in_str_list(postconditions, user_parameters, "postconditions")
    verification_r = resolve_templates_in_str_list(verification, user_parameters, "verification")

    # Evidence required (strings) — no template substitution by default; keep as-is
    # If you want templates here later, flip to resolve_templates_in_str_list.
    evreq_r: List[str] = []
    for i, it in enumerate(evidence_required):
        if not isinstance(it, str) or not it.strip():
            raise CapabilityShapeError(f"evidence_required[{i}] must be a non-empty string.")
        evreq_r.append(it)

    # Transform steps
    steps_out: List[Dict[str, Any]] = []
    for i, st_any in enumerate(steps_in):
        if not isinstance(st_any, dict):
            raise CapabilityShapeError(f"steps[{i}] must be an object.")
        st = st_any

        for k in _REQUIRED_STEP_FIELDS:
            if k not in st:
                raise CapabilityShapeError(f"steps[{i}] missing required field: {k}")

        step_id = _nonempty_str(st.get("step_id"), f"steps[{i}].step_id")
        argv_in = _list(st.get("argv"), f"steps[{i}].argv")
        needs_sudo_step = _bool(st.get("needs_sudo"), f"steps[{i}].needs_sudo")
        remote_ok = _bool(st.get("remote_ok"), f"steps[{i}].remote_ok")
        timeout_seconds = _int(st.get("timeout_seconds"), f"steps[{i}].timeout_seconds")
        expected_exit_codes = _list(st.get("expected_exit_codes"), f"steps[{i}].expected_exit_codes")
        artifacts = _list(st.get("artifacts"), f"steps[{i}].artifacts")
        evidence_outputs = _list(st.get("evidence_outputs"), f"steps[{i}].evidence_outputs")

        argv_resolved = resolve_templates_in_argv(argv_in, user_parameters)

        steps_out.append(
            {
                "step_id": step_id,
                "argv": argv_resolved,
                "needs_sudo": needs_sudo_step,
                "remote_ok": remote_ok,
                "timeout_seconds": timeout_seconds,
                "expected_exit_codes": expected_exit_codes,
                "artifacts": artifacts,
                "evidence_outputs": evidence_outputs,
            }
        )

    # Build plan (without plan_id first)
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
            "evidence_required": evreq_r,
            "preconditions": preconditions_r,
            "postconditions": postconditions_r,
            "verification": verification_r,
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
                "evidence.preconditions/postconditions/verification (resolved)",
                "execution.steps.argv (resolved)",
            ],
        },
    }

    # Deterministic plan hash excludes created_at + plan_id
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