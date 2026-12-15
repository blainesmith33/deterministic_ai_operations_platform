import os
import hashlib
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Optional


class ApprovalDecision(Enum):
    RUN = "run"
    SKIP = "skip"
    RUN_WITH_SUDO = "run_with_sudo"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def command_hash(*, target: str | None, argv: list[str], sudo: bool) -> str:
    """
    Stable hash of (target, sudo flag, argv tokens). Used for audit trails.
    """
    h = hashlib.sha256()
    h.update(("target=" + (target or "local")).encode("utf-8"))
    h.update(b"\n")
    h.update(("sudo=" + ("1" if sudo else "0")).encode("utf-8"))
    h.update(b"\n")
    for a in argv:
        h.update(a.encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()


@dataclass(frozen=True)
class ApprovalRecord:
    approval_id: str
    ts_utc: str
    target: str | None
    scope: str              # "capability" or "step"
    capability: str | None
    decision: str           # ApprovalDecision.value
    sudo: bool
    step_index: int | None = None
    step_label: str | None = None
    commands: list[dict[str, Any]] = None  # [{"hash":..., "argv":[...]}]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if d.get("commands") is None:
            d["commands"] = []
        return d


def build_approval_record(
    *,
    scope: str,
    capability: str | None,
    decision: ApprovalDecision,
    target: str | None,
    sudo: bool,
    planned_argvs: list[list[str]],
    step_index: int | None = None,
    step_label: str | None = None,
) -> ApprovalRecord:
    ts = _utc_now()
    digest = hashlib.sha256(
        (ts + "|" + scope + "|" + (target or "local") + "|" + (capability or "") + "|" + decision.value).encode("utf-8")
    ).hexdigest()[:12]
    approval_id = f"appr-{digest}"

    commands = [{"hash": command_hash(target=target, argv=argv, sudo=sudo), "argv": argv} for argv in planned_argvs]

    return ApprovalRecord(
        approval_id=approval_id,
        ts_utc=ts,
        target=target,
        scope=scope,
        capability=capability,
        decision=decision.value,
        sudo=sudo,
        step_index=step_index,
        step_label=step_label,
        commands=commands,
    )


def prompt_approval(message: str, *, context: Optional[dict[str, Any]] = None) -> ApprovalDecision:
    """
    Capability-level approval prompt. Default behavior is SKIP.
    """
    target = os.environ.get("TARGET", "").strip()
    ctx = context or {}

    print("\nCommand:")
    if target:
        print(f"  Target: {target}")
    print(f"  {message}")

    cap = ctx.get("capability")
    if cap:
        print(f"  Capability: {cap}")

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


def prompt_step_approval(
    *,
    capability: str,
    step_index: int,
    step_label: str | None,
    printable_cmd: str,
    target: str | None,
) -> ApprovalDecision:
    """
    Step-level approval prompt. Default is SKIP.
    """
    print("\nStep approval:")
    if target:
        print(f"  Target: {target}")
    print(f"  Capability: {capability}")
    print(f"  Step: {step_index}" + (f" — {step_label}" if step_label else ""))
    print(f"  Command: {printable_cmd}")

    print("\nChoose action for THIS STEP:")
    print("  [1] Run step")
    print("  [2] Skip step (default)")
    print("  [3] Run step with sudo")

    choice = input("Selection: ").strip()
    if choice == "1":
        return ApprovalDecision.RUN
    if choice == "3":
        return ApprovalDecision.RUN_WITH_SUDO
    return ApprovalDecision.SKIP