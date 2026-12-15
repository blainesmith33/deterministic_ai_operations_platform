# execution/logger.py
from __future__ import annotations

import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

RUNS_DIR = Path("data/runs")

_ENV_RUN_ID = "AIAGENT_RUN_ID"
_ENV_RUN_DIR = "AIAGENT_RUN_DIR"


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def _sanitize_label(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s or "target"


def _guess_target_label() -> str:
    # Prefer explicit label, then TARGET host/ip, else local hostname
    return os.environ.get("TARGET_LABEL") or os.environ.get("TARGET") or os.uname().nodename


def _ensure_run_identity() -> tuple[str, Path]:
    """Ensure a stable run_id + run_dir for this process."""
    run_id = os.environ.get(_ENV_RUN_ID)
    run_dir = os.environ.get(_ENV_RUN_DIR)

    if run_id and run_dir:
        return run_id, Path(run_dir)

    ts = _utc_stamp()
    target = _sanitize_label(_guess_target_label())
    short = secrets.token_hex(4)  # 8 chars
    run_id = f"{ts}-{target}-{short}"

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    rd = RUNS_DIR / run_id
    rd.mkdir(parents=True, exist_ok=True)

    os.environ[_ENV_RUN_ID] = run_id
    os.environ[_ENV_RUN_DIR] = str(rd)
    return run_id, rd


class RunLogger:
    """Schema-aware JSONL event logger.

    Writes:
      data/runs/<RUN_ID>/events.jsonl
    """

    def __init__(self, *, schemas_dir: Optional[Path] = None) -> None:
        self.run_id, self.run_dir = _ensure_run_identity()
        self.path = self.run_dir / "events.jsonl"

        # Schema enforcement is optional but recommended.
        if schemas_dir is None:
            schemas_dir = (Path(__file__).resolve().parent.parent / "schemas" / "run_artifacts").resolve()
        self._schemas_dir = schemas_dir

        self._event_validator = None
        schema_path = self._schemas_dir / "events_line.schema.json"
        if schema_path.exists():
            try:
                import jsonschema  # type: ignore
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                self._event_validator = jsonschema.Draft202012Validator(schema)
            except Exception as e:
                raise RuntimeError(f"Failed to initialize events schema validator: {e}")

        self.emit("RUN_START", {})

    def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        record: Dict[str, Any] = {
            "ts_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event": event_type,
            "run_id": self.run_id,
        }

        # Put arbitrary payload in a schema-friendly 'data' object
        if payload:
            record["data"] = payload

        if self._event_validator is not None:
            errors = sorted(self._event_validator.iter_errors(record), key=lambda e: list(e.path))
            if errors:
                e = errors[0]
                loc = "$" + ("." + ".".join(str(p) for p in e.path) if e.path else "")
                raise RuntimeError(f"Event schema validation failed at {loc}: {e.message} (event={event_type})")

        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, separators=(",", ":"), ensure_ascii=False))
            f.write("\n")

    def close(self) -> None:
        self.emit("RUN_END", {})
