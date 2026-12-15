# execution/transcript.py
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import os
import socket
from typing import Any, Dict

_ENV_RUN_ID = "AIAGENT_RUN_ID"
_ENV_RUN_DIR = "AIAGENT_RUN_DIR"


class ExecutionTranscript:
    """Human-readable transcript writer.

    Writes:
      data/runs/<RUN_ID>/transcript.log

    Compatibility:
      - provides .write(str) used by existing code
      - provides .render_event(dict) used by newer logger/event flows
    """

    def __init__(self, base_dir: Path | str = "data/runs"):
        run_dir = os.environ.get(_ENV_RUN_DIR)
        run_id = os.environ.get(_ENV_RUN_ID)

        if run_dir and run_id:
            self.run_id = run_id
            self.path = Path(run_dir) / "transcript.log"
        else:
            # Fallback: create a timestamped local folder
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            hostname = socket.gethostname()
            self.run_id = f"{timestamp}-{hostname}"
            self.path = Path(base_dir) / self.run_id / "transcript.log"
            self.path.parent.mkdir(parents=True, exist_ok=True)
            os.environ[_ENV_RUN_ID] = self.run_id
            os.environ[_ENV_RUN_DIR] = str(self.path.parent)

        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._write_header()

    # --- lowest level writer ---
    def _write(self, line: str) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip("\n") + "\n")

    # --- compatibility API (existing code calls transcript.write(...)) ---
    def write(self, line: str) -> None:
        self._write(line)

    def _write_header(self) -> None:
        self._write("=" * 72)
        self._write("AI Diagnostic & Repair Agent — Execution Transcript")
        self._write(f"run_id: {self.run_id}")
        self._write(f"UTC Start Time: {datetime.now(timezone.utc).isoformat().replace('+00:00','Z')}")
        target = os.environ.get("TARGET") or "local"
        self._write(f"target: {target}")
        hostkey = os.environ.get("TARGET_HOSTKEY_SHA256")
        if hostkey:
            self._write(f"target_hostkey_sha256: {hostkey}")
        self._write("=" * 72)
        self._write("")

    # --- optional helpers used by some flows ---
    def render_command(
        self,
        command: str,
        *,
        sudo: bool,
        dry_run: bool,
        result: str | None = None,
    ) -> None:
        self._write(f"COMMAND: {command}")
        self._write(f"  sudo: {sudo}")
        self._write(f"  dry_run: {dry_run}")
        if result is not None:
            self._write(f"  result: {result}")

    def _render_approval_record(self, record: Dict[str, Any]) -> None:
        self._write(f"approval_id: {record.get('approval_id')}")
        self._write(f"approval_ts_utc: {record.get('ts_utc')}")
        self._write(f"approval_scope: {record.get('scope')}")
        self._write(f"approval_target: {record.get('target') or 'local'}")
        self._write(f"approval_capability: {record.get('capability')}")
        if record.get("step_index") is not None:
            self._write(f"approval_step_index: {record.get('step_index')}")
        if record.get("step_label"):
            self._write(f"approval_step_label: {record.get('step_label')}")
        self._write(f"approval_decision: {record.get('decision')}")
        self._write(f"approval_sudo: {record.get('sudo')}")

        cmds = record.get("commands") or []
        self._write(f"approval_commands_count: {len(cmds)}")
        for i, c in enumerate(cmds, start=1):
            self._write(f"  [{i}] hash: {c.get('hash')}")
            argv = c.get("argv") or []
            self._write(f"      argv: {' '.join(argv)}")

    def render_event(self, event: Dict[str, Any]) -> None:
        etype = event.get("event", "unknown")

        if etype == "capability":
            name = str(event.get("name", ""))
            self._write("")
            self._write(f"[CAPABILITY {name}]")
            self._write("-" * (12 + len(name)))

        elif etype == "approval":
            self._write(f"approval: {event.get('decision')}")

        elif etype == "approval_record":
            self._write("approval_record:")
            rec = event.get("record") or {}
            self._render_approval_record(rec)

        elif etype == "step":
            step = event.get("step")
            if step is not None:
                self._write(f"step: {step}")

        elif etype == "command":
            command = event.get("command", "")
            self._write(f"COMMAND: {command}")
            if event.get("argv"):
                self._write(f"  argv: {' '.join(event.get('argv') or [])}")
            if event.get("hash"):
                self._write(f"  hash: {event.get('hash')}")
            self._write(f"  sudo: {event.get('sudo')}")
            self._write(f"  dry_run: {event.get('dry_run')}")
            self._write(f"  result: {event.get('result')}")

        elif etype == "blocked":
            self._write(f"BLOCKED: {event.get('command')}")
            self._write(f"  reason: {event.get('reason')}")

        elif etype == "error":
            self._write(f"ERROR: {event.get('message')}")

        else:
            self._write(f"EVENT: {etype} {event}")
