# planner/materialize_plan.py
"""
Capability → Execution Plan materialization (pure function).

This module:
- Validates user parameters (optionally against capability-provided JSON Schema)
- Normalizes parameters deterministically
- Resolves argv templates (strict {param} substitution)
- Binds risk/approval metadata
- Binds evidence pre/postconditions (if present on capability)
- Computes deterministic plan_id = BLAKE3(canonical_json(plan_without_plan_id_and_created_at))

No side effects:
- No filesystem access
- No command execution
- No prompting / IO (except caller serialization)

Design constraints:
- argv-only execution model (no shell, no inline sudo)
- Plan is immutable and hash-addressable
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional, Tuple
import json
import re


# ---------------------------
# Exceptions (hard-fail)
# ---------------------------

class PlanMaterializationError(Exception):
    """Base error for any materialization failure."""


class CapabilityShapeError(PlanMaterializationError):
    """Capability missing required fields or has invalid structure."""


class ParameterValidationError(PlanMaterializationError):
    """User parameters invalid under declared schema or rules."""


class TemplateResolutionError(PlanMaterializationError):
    """Failed to resolve argv templates (missing keys, invalid format)."""


class UnsafeArgvError(PlanMaterializationError):
    """Argv violates safety constraints (e.g., contains sudo)."""


# ---------------------------
# Hashing (BLAKE3 preferred)
# ---------------------------

def blake3_hex(data: bytes) -> str:
    """
    Compute BLAKE3 hex digest.
    Prefers the `blake3` package if available; hard-fails if not installed.
    """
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
    """
    Deterministic JSON encoding:
    - sorted keys
    - compact separators
    - UTF-8
    - no NaN/Infinity
    """
    return json.dumps(
        obj,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


# ---------------------------
# Normalization
# ---------------------------

_PATH_LIKE_KEYS = re.compile(r"(path|dir|file)$", re.IGNORECASE)

def _normalize_scalar(v: Any) -> Any:
    # Keep types stable and JSON-safe.
    if v is None:
        return None
    if isinstance(v, (bool, int, float, str)):
        return v
    # Convert common scalars deterministically.
    if isinstance(v, (datetime,)):
        # Always serialize as RFC3339 UTC
        return v.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    # Fallback: stringify (but caller should avoid passing complex objects)
    return str(v)

def normalize_parameters(params: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Normalize user parameters deterministically:
    - keys sorted (by virtue of canonicalization later)
    - scalar normalization
    - lists normalized element-wise
    - dicts normalized recursively
    - (optional) path normalization via simple string cleanup (no filesystem)
    """
    def norm(v: Any, key: Optional[str] = None) -> Any:
        if isinstance(v, Mapping):
            return {str(k): norm(vv, str(k)) for k, vv in v.items()}
        if isinstance(v, list):
            return [norm(x, key) for x in v]
        if isinstance(v, tuple):
            return [norm(x, key) for x in v]  # tuples become JSON arrays
        # Simple path cleanup if key looks path-like and value is string
        vv = _normalize_scalar(v)
        if key and isinstance(vv, str) and _PATH_LIKE_KEYS.search(key):
            # No filesystem calls; keep semantics minimal.
            # Strip trailing whitespace; preserve leading/trailing slashes.
            return vv.strip()
        return vv

    return {str(k): norm(v, str(k)) for k, v in params.items()}


# ---------------------------
# Capability shape helpers
# ---------------------------

_REQUIRED_CAP_FIELDS = ("id", "version", "risk", "approval", "steps")

def _require_fields(cap: Mapping[str, Any]) -> None:
    missing = [k for k in _REQUIRED_CAP_FIELDS if k not in cap]
    if missing:
        raise CapabilityShapeError(f"Capability missing required fields: {missing}")

def _get_str(cap: Mapping[str, Any], key: str) -> str:
    v = cap.get(key)
    if not isinstance(v, str) or not v:
        raise CapabilityShapeError(f"Capability field '{key}' must be a non-empty string.")
    return v

def _get_mapping(cap: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    v = cap.get(key)
    if not isinstance(v, Mapping):
        raise CapabilityShapeError(f"Capability field '{key}' must be an object.")
    return v

def _get_list(cap: Mapping[str, Any], key: str) -> List[Any]:
    v = cap.get(key)
    if not isinstance(v, list):
        raise CapabilityShapeError(f"Capability field '{key}' must be an array.")
    return v


# ---------------------------
# Validation (parameters_schema)
# ---------------------------

def validate_parameters(user_params: Mapping[str, Any], capability: Mapping[str, Any]) -> None:
    """
    Validates user parameters. If capability provides 'parameters_schema' (JSON Schema),
    validate against it with jsonschema.

    Hard-fails on:
    - schema invalid
    - params invalid
    """
    schema = capability.get("parameters_schema")
    if schema is None:
        return  # no schema declared; caller may enforce requireds elsewhere

    if not isinstance(schema, Mapping):
        raise CapabilityShapeError("'parameters_schema' must be a JSON object if present.")

    try:
        import jsonschema  # type: ignore
    except Exception as e:  # pragma: no cover
        raise PlanMaterializationError(
            "Missing dependency: jsonschema. It is required to validate parameters_schema."
        ) from e

    try:
        jsonschema.Draft202012Validator(schema).validate(user_params)
    except jsonschema.exceptions.ValidationError as e:
        raise ParameterValidationError(f"Parameter validation failed: {e.message}") from e
    except jsonschema.exceptions.SchemaError as e:
        raise CapabilityShapeError(f"Capability parameters_schema is invalid: {e.message}") from e


# ---------------------------
# Argv template resolution
# ---------------------------

_SUDO_PATTERN = re.compile(r"(^|/)\s*sudo(\s|$)", re.IGNORECASE)

def _assert_no_sudo(argv: List[str]) -> None:
    for token in argv:
        # Hard rule: argv must not contain 'sudo' as a token, or embedded command text.
        if token.strip().lower() == "sudo":
            raise UnsafeArgvError("argv contains forbidden token: 'sudo'")
        if _SUDO_PATTERN.search(token):
            raise UnsafeArgvError("argv contains forbidden sudo-like content")

def resolve_argv_templates(argv: List[Any], params: Mapping[str, Any]) -> List[str]:
    """
    Resolve {param} placeholders within each argv token using str.format_map.
    - Strict: missing keys hard-fail.
    - Only performs formatting; does not interpret shell syntax.
    """
    if not isinstance(argv, list) or not argv:
        raise CapabilityShapeError("Each step must have a non-empty 'argv' array.")

    resolved: List[str] = []
    # format_map expects string values; we stringify scalars deterministically
    fmt_params = {k: _normalize_scalar(v) for k, v in params.items()}

    for i, tok in enumerate(argv):
        if not isinstance(tok, str):
            raise CapabilityShapeError(f"argv[{i}] must be a string.")
        try:
            # Use format_map for {key} substitution; disallow attribute access via format strings
            # by rejecting suspicious patterns.
            if "{" in tok:
                # block advanced format exploits like "{x.__class__}"
                if re.search(r"\{[^}]*\.[^}]*\}", tok):
                    raise TemplateResolutionError("Disallowed attribute access in argv template.")
                if re.search(r"\{[^}]*\[[^}]*\]\}", tok):
                    raise TemplateResolutionError("Disallowed indexing in argv template.")
            out = tok.format_map(_StrictDict(fmt_params))
        except KeyError as e:
            raise TemplateResolutionError(f"Missing parameter for argv template: {e}") from e
        except TemplateResolutionError:
            raise
        except Exception as e:
            raise TemplateResolutionError(f"Failed resolving argv template token '{tok}': {e}") from e

        if not isinstance(out, str):
            out = str(out)
        resolved.append(out)

    _assert_no_sudo(resolved)
    return resolved


class _StrictDict(dict):
    """dict that raises KeyError for missing keys (default dict would already), kept explicit."""
    def __missing__(self, key):
        raise KeyError(key)


# ---------------------------
# Plan dataclass (optional convenience)
# ---------------------------

@dataclass(frozen=True)
class ExecutionPlan:
    plan: Dict[str, Any]

    @property
    def plan_id(self) -> str:
        return str(self.plan.get("plan_id", ""))

    def to_canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.plan)


# ---------------------------
# Materializer (public API)
# ---------------------------

def materialize_plan(
    capability: Mapping[str, Any],
    user_parameters: Mapping[str, Any],
    registry_hash: str,
    *,
    schema_version: str = "execution-plan-v1",
    created_at: Optional[str] = None,
) -> ExecutionPlan:
    """
    Pure materialization:
    - Validates capability shape
    - Validates + normalizes user parameters
    - Resolves argv templates
    - Produces immutable plan dict with deterministic plan_id
    """
    if not isinstance(registry_hash, str) or not registry_hash:
        raise PlanMaterializationError("registry_hash must be a non-empty string.")

    _require_fields(capability)

    cap_id = _get_str(capability, "id")
    cap_ver = _get_str(capability, "version")
    risk = _get_mapping(capability, "risk")
    approval = _get_mapping(capability, "approval")
    steps = _get_list(capability, "steps")

    # Optional disabled flag
    if capability.get("disabled") is True:
        raise CapabilityShapeError(f"Capability '{cap_id}' is disabled.")

    # Validate risk + approval fields exist
    risk_tier = risk.get("tier")
    approval_class = approval.get("class")
    if risk_tier not in ("green", "yellow", "red"):
        raise CapabilityShapeError(f"Unknown risk tier: {risk_tier!r}")
    if not isinstance(approval_class, str) or not approval_class:
        raise CapabilityShapeError("approval.class must be a non-empty string.")

    # Validate parameters (raw), then normalize
    if not isinstance(user_parameters, Mapping):
        raise ParameterValidationError("user_parameters must be an object/dict.")
    validate_parameters(user_parameters, capability)
    norm_params = normalize_parameters(user_parameters)

    # Resolve steps
    exec_steps: List[Dict[str, Any]] = []
    for idx, step in enumerate(steps):
        if not isinstance(step, Mapping):
            raise CapabilityShapeError(f"steps[{idx}] must be an object.")
        argv = step.get("argv")
        if argv is None:
            raise CapabilityShapeError(f"steps[{idx}] missing 'argv'.")

        resolved_argv = resolve_argv_templates(list(argv), norm_params)

        working_dir = step.get("working_dir", "/")
        if not isinstance(working_dir, str) or not working_dir:
            raise CapabilityShapeError(f"steps[{idx}].working_dir must be a non-empty string.")

        env = step.get("env", {})
        if not isinstance(env, Mapping):
            raise CapabilityShapeError(f"steps[{idx}].env must be an object if present.")
        # Normalize env deterministically (stringify values)
        env_norm = {str(k): str(_normalize_scalar(v)) for k, v in env.items()}

        exec_steps.append(
            {
                "argv": resolved_argv,
                "working_dir": working_dir,
                "env": env_norm,
            }
        )

    # Evidence binding (optional)
    evidence = capability.get("evidence", {})
    if evidence is None:
        evidence = {}
    if not isinstance(evidence, Mapping):
        raise CapabilityShapeError("capability.evidence must be an object if present.")
    pre = evidence.get("preconditions", [])
    post = evidence.get("postconditions", [])
    if not isinstance(pre, list) or not isinstance(post, list):
        raise CapabilityShapeError("evidence preconditions/postconditions must be arrays if present.")

    # Privilege declaration (optional, metadata only)
    privilege = capability.get("privilege", "user")
    if not isinstance(privilege, str) or not privilege:
        raise CapabilityShapeError("capability.privilege must be a non-empty string if present.")

    # created_at: caller may pass in; otherwise generate RFC3339 UTC.
    if created_at is None:
        created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(created_at, str) or not created_at:
        raise PlanMaterializationError("created_at must be a non-empty RFC3339 string.")

    # Build plan (without plan_id first)
    plan_body: Dict[str, Any] = {
        "schema_version": schema_version,
        "created_at": created_at,
        "capability": {
            "id": cap_id,
            "version": cap_ver,
            "registry_hash": registry_hash,
        },
        "risk": {
            "tier": risk_tier,
            "approval_class": approval_class,
        },
        "intent": {
            "description": capability.get("description", f"Execute capability {cap_id}"),
            "parameters": norm_params,
        },
        "execution": {
            "engine": "argv",
            "privilege": privilege,
            "steps": exec_steps,
        },
        "evidence": {
            "preconditions": pre,
            "postconditions": post,
        },
        "approvals": {
            "required": True if risk_tier in ("yellow", "red") else bool(approval.get("required", False)),
            "satisfied": False,
        },
        "forensics": {
            # plan_hash will be set after hashing
            "derivation_inputs": [
                "capability.id",
                "capability.version",
                "intent.parameters (normalized)",
                "schema_version",
                "capability.registry_hash",
            ],
        },
    }

    # Deterministic hash excludes created_at and plan_id
    hash_material = dict(plan_body)
    hash_material.pop("created_at", None)
    # Also exclude any prefilled plan_id or plan_hash just in case
    hash_material.pop("plan_id", None)
    if "forensics" in hash_material and isinstance(hash_material["forensics"], dict):
        hash_material["forensics"] = dict(hash_material["forensics"])
        hash_material["forensics"].pop("plan_hash", None)

    plan_hash = blake3_hex(canonical_json_bytes(hash_material))
    plan_id = plan_hash

    # Finalize
    plan_body["plan_id"] = plan_id
    plan_body["forensics"]["plan_hash"] = plan_hash

    return ExecutionPlan(plan=plan_body)


# ---------------------------
# Optional helper: write path
# ---------------------------

def plan_storage_path(plan_id: str, *, base_dir: str = "plans", schema_version: str = "execution-plan-v1") -> str:
    if not isinstance(plan_id, str) or not plan_id:
        raise ValueError("plan_id must be non-empty.")
    return f"{base_dir}/{schema_version}/{plan_id}.json"