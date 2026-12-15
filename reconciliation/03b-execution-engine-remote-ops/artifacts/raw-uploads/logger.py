import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


RUNS_DIR = Path("data/runs")


class RunLogger:
    def __init__(self) -> None:
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        self.path = RUNS_DIR / f"{timestamp}.jsonl"

    def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        record = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event": event_type,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
