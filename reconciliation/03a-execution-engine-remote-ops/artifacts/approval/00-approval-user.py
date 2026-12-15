import os
from enum import Enum


class ApprovalDecision(Enum):
    RUN = "run"
    SKIP = "skip"
    RUN_WITH_SUDO = "run_with_sudo"


def prompt_approval(message: str) -> ApprovalDecision:
    """
    Ask the human what to do.
    Default behavior is SKIP.
    If TARGET is set, display it so it's obvious which machine will be affected.
    """
    target = os.environ.get("TARGET", "").strip()

    print("\nCommand:")
    if target:
        print(f"  Target: {target}")
    print(f"  {message}")
    print("\nChoose action:")
    print("  [1] Run")
    print("  [2] Skip (default)")
    print("  [3] Run with sudo")

    choice = input("Selection: ").strip()

    if choice == "1":
        return ApprovalDecision.RUN
    if choice == "3":
        return ApprovalDecision.RUN_WITH_SUDO
    return ApprovalDecision.SKIP

that is approval.py

the next is transcript.py

from datetime import datetime
from pathlib import Path
import socket
from typing import Any, Dict


class ExecutionTranscript:
    def __init__(self, base_dir: Path | str = "data/runs"):
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        hostname = socket.gethostname()
        self.path = Path(base_dir) / f"{timestamp}-{hostname}.log"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._write_header()

    def _write_header(self) -> None:
        self._write("=" * 72)
        self._write("AI Diagnostic & Repair Agent — Execution Transcript")
        self._write(f"UTC Start Time: {datetime.utcnow().isoformat()}Z")
        self._write("=" * 72)
        self._write("")

    def _write(self, line: str) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip() + "\n")

    # Public, stable API used by the rest of the system
    def write(self, line: str) -> None:
        self._write(line)

    def section(self, title: str) -> None:
        """
        Backwards-compatible helper: writes a section header.
        """
        self._write("")
        self._write(f"[{title}]")
        self._write("-" * len(title))

    def command(
        self,
        command: str,
        *,
        sudo: bool,
        dry_run: bool,
        result: str | None = None,
    ) -> None:
        """
        Backwards-compatible helper: logs one command entry.
        """
        self._write(f"COMMAND: {command}")
        self._write(f"  sudo: {sudo}")
        self._write(f"  dry_run: {dry_run}")
        if result is not None:
            self._write(f"  result: {result}")

    def render_event(self, event: Dict[str, Any]) -> None:
        etype = event.get("event", "unknown")

        if etype == "capability":
            name = str(event.get("name", ""))
            self._write("")
            self._write(f"[CAPABILITY {name}]")
            self._write("-" * (12 + len(name)))

        elif etype == "approval":
            self._write(f"approval: {event.get('decision')}")

        elif etype == "command":
            self._write(f"COMMAND: {event.get('command')}")
            self._write(f"  sudo: {event.get('sudo')}")
            self._write(f"  dry_run: {event.get('dry_run')}")
            self._write(f"  result: {event.get('result')}")

        elif etype == "error":
            self._write(f"ERROR: {event.get('message')}")

        else:
            # Unknown events are still recorded instead of crashing
            self._write(f"EVENT: {etype} {event}")