# planner/cli.py
"""
planner/cli.py

Plan creation CLI:
- Create an Execution Plan from a capability in capability_registry.json
- Pure: does not execute steps
- Deterministic: plan_id derived from canonical plan JSON (minus created_at/plan_id) in materializer
- Append-only: writes plans/<schema_version>/<plan_id>.json

Hard guarantees:
- Refuses to create a plan unless capability_registry.json passes --validate-strict
  (jsonschema + built-in invariants). This prevents "policy on paper only" drift.

Usage examples:
  PYTHONPATH=. .venv/bin/python -m planner.cli list
  PYTHONPATH=. .venv/bin/python -m planner.cli show SYSTEM_INFO_COLLECT
  PYTHONPATH=. .venv/bin/python -m planner.cli plan SYSTEM_INFO_COLLECT --dry-run
  PYTHONPATH=. .venv/bin/python -m planner.cli plan SERVICE_RESTART_SYSTEMD --param service_name=ssh.service --dry-run
  PYTHONPATH=. .venv/bin/python -m planner.cli plan PACKAGE_REINSTALL_APT --params-json '{"package_name":"curl"}' --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Mapping, Optional, Tuple

from capabilities import registry as capreg
from planner.materialize_plan import materialize_plan, plan_storage_path


# ---------------------------
# Hashing helpers
# ---------------------------

def _blake3_hex(data: bytes) -> str:
    try:
        from blake3 import blake3  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "Missing dependency: blake3. Install it in the same python env:\n"
            "  .venv/bin/python -m pip install blake3"
        ) from e
    return blake3(data).hexdigest()


def compute_registry_hash() -> str:
    """
    Deterministic hash of the on-disk capability_registry.json bytes.
    This binds a plan to the exact registry content used.
    """
    path = capreg.registry_path()
    with open(path, "rb") as f:
        raw = f.read()
    return _blake3_hex(raw)


# ---------------------------
# Param parsing
# ---------------------------

def _parse_kv(s: str) -> Tuple[str, Any]:
    """
    Parse key=value with light typing:
      true/false -> bool
      null -> None
      int -> int
      float -> float (if contains . or e/E)
      json object/array -> parsed
      otherwise -> string
    """
    if "=" not in s:
        raise ValueError("Expected key=value")
    k, v = s.split("=", 1)
    k = k.strip()
    v = v.strip()
    if not k:
        raise ValueError("Empty key in key=value")

    lv = v.lower()
    if lv == "true":
        return k, True
    if lv == "false":
        return k, False
    if lv == "null":
        return k, None

    # int
    try:
        if v and (v.isdigit() or (v[0] == "-" and v[1:].isdigit())):
            return k, int(v)
    except Exception:
        pass

    # float
    try:
        if any(ch in v for ch in ".eE"):
            return k, float(v)
    except Exception:
        pass

    # json object/array
    if (v.startswith("{") and v.endswith("}")) or (v.startswith("[") and v.endswith("]")):
        try:
            return k, json.loads(v)
        except Exception:
            pass

    return k, v


def load_params_from_json_arg(arg: Optional[str]) -> Dict[str, Any]:
    """
    If arg is:
    - None/empty: {}
    - starts with '{' or '[': parse JSON directly
    - otherwise: treat as file path and parse file as JSON
    """
    if not arg:
        return {}

    s = arg.strip()
    if s.startswith("{") or s.startswith("["):
        obj = json.loads(s)
        if not isinstance(obj, dict):
            raise ValueError("--params-json must be a JSON object (dict)")
        return obj

    with open(s, "r", encoding="utf-8") as f:
        obj = json.load(f)
    if not isinstance(obj, dict):
        raise ValueError("params json file must contain a JSON object (dict)")
    return obj


def merge_params(kv_params: List[str], json_params: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = dict(json_params)
    for item in kv_params:
        k, v = _parse_kv(item)
        out[k] = v  # CLI overrides JSON
    return out


# ---------------------------
# Output helpers
# ---------------------------

def _mkdir_p(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _write_atomic(path: str, content: str) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


# ---------------------------
# CLI commands
# ---------------------------

def cmd_list() -> int:
    for cid in capreg.all_capability_ids():
        print(cid)
    return 0


def cmd_show(capability_id: str) -> int:
    try:
        cap = capreg.get_capability(capability_id)
    except KeyError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(json.dumps(cap, indent=2, sort_keys=True))
    return 0


def cmd_plan_create(
    capability_id: str,
    params: Dict[str, Any],
    *,
    dry_run: bool,
    out_dir: str,
    force: bool,
) -> int:
    # HARD GATE: registry must pass strict validation (jsonschema + built-in invariants)
    code, msg = capreg.validate_files_strict()
    if code != 0:
        print(msg, file=sys.stderr)
        return code

    try:
        cap = capreg.get_capability(capability_id)
    except KeyError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    registry_hash = compute_registry_hash()

    plan_obj = materialize_plan(
        capability=cap,
        user_parameters=params,
        registry_hash=registry_hash,
    ).plan

    plan_id = plan_obj["plan_id"]
    schema_version = plan_obj.get("schema_version", "execution-plan-v1")
    rel_path = plan_storage_path(plan_id, base_dir=out_dir, schema_version=schema_version)

    _mkdir_p(os.path.dirname(rel_path))

    plan_json = json.dumps(plan_obj, indent=2, sort_keys=True)

    if dry_run:
        print(plan_json)
        return 0

    if os.path.exists(rel_path) and not force:
        print(
            f"ERROR: Plan file already exists (append-only): {rel_path}\n"
            f"       Use --force to overwrite (not recommended).",
            file=sys.stderr,
        )
        return 1

    _write_atomic(rel_path, plan_json + "\n")
    print(rel_path)
    return 0


# ---------------------------
# Main
# ---------------------------

def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m planner.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List capability IDs")

    sp_show = sub.add_parser("show", help="Show capability JSON by ID")
    sp_show.add_argument("capability_id")

    sp_plan = sub.add_parser("plan", help="Create an execution plan from a capability")
    sp_plan.add_argument("capability_id")
    sp_plan.add_argument(
        "--param",
        action="append",
        default=[],
        help="Parameter key=value (repeatable). Example: --param service_name=ssh.service",
    )
    sp_plan.add_argument(
        "--params-json",
        default=None,
        help="JSON object string or path to JSON file containing parameters",
    )
    sp_plan.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the plan JSON to stdout; do not write to disk",
    )
    sp_plan.add_argument(
        "--out-dir",
        default="plans",
        help="Base directory for plan storage (default: plans)",
    )
    sp_plan.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing plan file (default: append-only fail).",
    )

    return ap


def main(argv: Optional[List[str]] = None) -> int:
    ap = _build_parser()
    args = ap.parse_args(argv)

    if args.cmd == "list":
        return cmd_list()

    if args.cmd == "show":
        return cmd_show(args.capability_id)

    if args.cmd == "plan":
        try:
            json_params = load_params_from_json_arg(args.params_json)
            params = merge_params(args.param, json_params)
        except Exception as e:
            print(f"ERROR: Invalid parameters: {e}", file=sys.stderr)
            return 2

        return cmd_plan_create(
            args.capability_id,
            params=params,
            dry_run=args.dry_run,
            out_dir=args.out_dir,
            force=args.force,
        )

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())