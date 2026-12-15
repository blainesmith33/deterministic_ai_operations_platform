# execution/run_artifact.py
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from .schemas import ExecutionEvent


@dataclass
class RunArtifact:
    run_dir: Path

    def __post_init__(self) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)

    @property
    def events_path(self) -> Path:
        return self.run_dir / "events.jsonl"

    def log_event(self, event: ExecutionEvent) -> None:
        # Append one JSON object per line
        with self.events_path.open("a", encoding="utf-8") as f:
            f.write(event.model_dump_json())
            f.write("\n")

    def write_json(self, name: str, data: Dict[str, Any]) -> None:
        path = self.run_dir / name
        path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

this is my current file, please give me a replacement