# execution/run_artifact.py
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from .schemas import ExecutionEvent


class RunArtifactError(RuntimeError):
    pass


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _canonical_json_bytes(obj: Any) -> bytes:
    # Canonical-ish encoding: stable keys, stable whitespace, utf-8
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


@dataclass
class RunArtifact:
    """
    RunArtifact writes and validates the per-run directory contract.

    Strict mode (fail-closed):
      - known JSON files are validated against schemas in schemas/run_artifacts/
      - JSONL files validate each line against a line schema
      - hashes.json is generated with a root hash

    Backward-compatible with your current usage:
      - log_event(event)
      - write_json(name, data)
    """

    run_dir: Path
    schemas_dir: Optional[Path] = None

    def __post_init__(self) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        if self.schemas_dir is None:
            # Default: ai-agent/schemas/run_artifacts relative to this file
            # execution/run_artifact.py -> execution/ -> ai-agent/
            self.schemas_dir = (Path(__file__).resolve().parent.parent / "schemas" / "run_artifacts").resolve()

        if not self.schemas_dir.exists():
            raise RunArtifactError(
                f"Schemas directory not found: {self.schemas_dir}\n"
                f"Expected: ai-agent/schemas/run_artifacts/*.schema.json"
            )

        # Load jsonschema lazily but early-fail if not present
        try:
            import jsonschema  # noqa: F401
        except Exception as e:
            raise RunArtifactError(
                "Missing dependency: jsonschema\n"
                "Install it (recommended): pip install jsonschema\n"
                f"Original error: {e}"
            )

        # Cache validators
        self._validators: Dict[str, Any] = {}

    # ---------- Paths ----------

    @property
    def events_path(self) -> Path:
        return self.run_dir / "events.jsonl"

    @property
    def evidence_path(self) -> Path:
        return self.run_dir / "evidence.jsonl"

    # ---------- Schema loading / validation ----------

    def _schema_path_for_output(self, filename: str) -> Path:
        mapping = {
            "metadata.json": "run_metadata.schema.json",
            "plan.json": "plan.schema.json",
            "approvals.json": "approvals.schema.json",
            "replay.json": "replay.schema.json",
            "hashes.json": "hashes.schema.json",
        }
        if filename not in mapping:
            raise RunArtifactError(f"No schema mapping defined for output file: {filename}")
        return self.schemas_dir / mapping[filename]

    def _schema_path_for_jsonl(self, filename: str) -> Path:
        mapping = {
            "events.jsonl": "events_line.schema.json",
            "evidence.jsonl": "evidence_line.schema.json",
        }
        if filename not in mapping:
            raise RunArtifactError(f"No JSONL schema mapping defined for: {filename}")
        return self.schemas_dir / mapping[filename]

    def _get_validator(self, schema_path: Path) -> Any:
        key = str(schema_path)
        if key in self._validators:
            return self._validators[key]

        if not schema_path.exists():
            raise RunArtifactError(f"Schema file missing: {schema_path}")

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        import jsonschema

        validator = jsonschema.Draft202012Validator(schema)
        self._validators[key] = validator
        return validator

    def _validate_json(self, filename: str, data: Dict[str, Any]) -> None:
        schema_path = self._schema_path_for_output(filename)
        validator = self._get_validator(schema_path)
        errors = sorted(validator.iter_errors(data), key=lambda e: e.path)
        if errors:
            msg_lines = [f"Schema validation failed for {filename} using {schema_path.name}:"]
            for e in errors[:20]:
                loc = "$"
                if e.path:
                    loc += "." + ".".join(str(p) for p in e.path)
                msg_lines.append(f"  - {loc}: {e.message}")
            if len(errors) > 20:
                msg_lines.append(f"  ... and {len(errors) - 20} more errors")
            raise RunArtifactError("\n".join(msg_lines))

    def _validate_jsonl_line(self, filename: str, line_obj: Dict[str, Any]) -> None:
        schema_path = self._schema_path_for_jsonl(filename)
        validator = self._get_validator(schema_path)
        errors = sorted(validator.iter_errors(line_obj), key=lambda e: e.path)
        if errors:
            msg_lines = [f"JSONL line validation failed for {filename} using {schema_path.name}:"]
            for e in errors[:10]:
                loc = "$"
                if e.path:
                    loc += "." + ".".join(str(p) for p in e.path)
                msg_lines.append(f"  - {loc}: {e.message}")
            raise RunArtifactError("\n".join(msg_lines))

    # ---------- Writers ----------

    def log_event(self, event: ExecutionEvent) -> None:
        """
        Append one JSON object per line to events.jsonl.
        Strict: validates each line against events_line.schema.json.
        """
        obj = json.loads(event.model_dump_json())

        # Validate JSONL line (fail closed)
        self._validate_jsonl_line("events.jsonl", obj)

        with self.events_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, separators=(",", ":"), ensure_ascii=False))
            f.write("\n")

    def log_evidence(self, evidence_obj: Dict[str, Any]) -> None:
        """
        Append one evidence object per line to evidence.jsonl.
        Strict: validates each line against evidence_line.schema.json.
        """
        if not isinstance(evidence_obj, dict):
            raise RunArtifactError("evidence_obj must be a dict")
        self._validate_jsonl_line("evidence.jsonl", evidence_obj)
        with self.evidence_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(evidence_obj, separators=(",", ":"), ensure_ascii=False))
            f.write("\n")

    def write_json(self, name: str, data: Dict[str, Any]) -> None:
        """
        Write a JSON file into the run directory.
        Strict: validates known files (metadata.json, plan.json, approvals.json, replay.json).
        """
        if not isinstance(data, dict):
            raise RunArtifactError(f"{name} must be a dict")

        # Validate if it’s one of the schema-bound outputs
        if name in ("metadata.json", "plan.json", "approvals.json", "replay.json"):
            self._validate_json(name, data)

        path = self.run_dir / name
        path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

    # ---------- Finalization / Hashing ----------

    def finalize_hashes(self) -> Dict[str, Any]:
        """
        Compute hashes for core run artifacts and write hashes.json (schema-validated).
        Returns the hashes.json object.
        """
        # Required files for a "complete" run bundle:
        required = ["metadata.json", "plan.json", "approvals.json", "events.jsonl"]
        for fn in required:
            if not (self.run_dir / fn).exists():
                raise RunArtifactError(f"Cannot finalize hashes: missing required file {fn}")

        # Optional files
        optional = ["evidence.jsonl", "transcript.log", "replay.json"]

        hashes: Dict[str, str] = {}

        def add_hash(key: str, filename: str) -> None:
            p = self.run_dir / filename
            if p.exists():
                hashes[key] = _sha256_file(p)

        add_hash("metadata", "metadata.json")
        add_hash("plan", "plan.json")
        add_hash("approvals", "approvals.json")
        add_hash("events", "events.jsonl")
        add_hash("evidence", "evidence.jsonl")
        add_hash("transcript", "transcript.log")
        add_hash("replay", "replay.json")

        # Registry & policy hashes belong in metadata.json (authoritative),
        # but hashes.json wants them too. Prefer reading from metadata to avoid drift.
        metadata = json.loads((self.run_dir / "metadata.json").read_text(encoding="utf-8"))

        # Best-effort copy-through
        policy_hash = metadata.get("policy", {}).get("sha256")
        registry_hash = metadata.get("registry", {}).get("sha256")

        # Compose root hash deterministically
        root_material = {
            "metadata": hashes.get("metadata"),
            "plan": hashes.get("plan"),
            "approvals": hashes.get("approvals"),
            "events": hashes.get("events"),
            "evidence": hashes.get("evidence"),
            "transcript": hashes.get("transcript"),
            "replay": hashes.get("replay"),
            "policy": policy_hash,
            "registry": registry_hash,
        }
        root_hash = _sha256_bytes(_canonical_json_bytes(root_material))

        hashes_obj: Dict[str, Any] = {
            "schema_version": "1.0",
            "run_id": metadata.get("run_id", ""),
            "created_utc": metadata.get("created_utc", ""),
            "hashes": {
                "metadata": hashes.get("metadata"),
                "policy": policy_hash,
                "registry": registry_hash,
                "plan": hashes.get("plan"),
                "approvals": hashes.get("approvals"),
                "events": hashes.get("events"),
                "evidence": hashes.get("evidence") or "0" * 64,
                "transcript": hashes.get("transcript") or "0" * 64,
            },
            "root_hash": root_hash,
        }

        # Validate & write hashes.json
        self._validate_json("hashes.json", hashes_obj)
        (self.run_dir / "hashes.json").write_text(json.dumps(hashes_obj, indent=2, sort_keys=True), encoding="utf-8")
        return hashes_obj