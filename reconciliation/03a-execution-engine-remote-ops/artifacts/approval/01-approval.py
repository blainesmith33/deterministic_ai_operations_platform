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
    Stable hash for audit trails. This is what lets you prove:
      'this exact command on this target with/without sudo was what got approved/executed'
    """
    h = hashlib.sha256()
    h.update(("target=" + (target or "local")).encode("utf-8"))
    h.update(b"\n")
    h.update(("sudo=" + ("1" if sudo else "0")).encode("utf-8"))
    h.update(b"\n")
    # Use NUL separators to avoid ambiguity
    for a in argv:
        h.update(a.encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()


@dataclass(frozen=True)
class ApprovalRecord:
    approval_id: str
    ts_utc: str
    target: str | None
    scope: str  # e.g. "capability"
    capability: str | None
    decision: str  # ApprovalDecision.value
    sudo: bool
    commands: list[dict[str, Any]]  # [{"hash":..., "argv":[...]}]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_approval_record(
    *,
    capability: str | None,
    decision: ApprovalDecision,
    target: str | None,
    sudo: bool,
    planned_argvs: list[list[str]],
    scope: str = "capability",
) -> ApprovalRecord:
    """
    Build a structured approval record that can be logged to transcript + logger.
    """
    ts = _utc_now()
    # deterministic-ish id: timestamp + short hash
    digest = hashlib.sha256((ts + "|" + (target or "local") + "|" + (capability or "") + "|" + decision.value).encode("utf-8")).hexdigest()[:12]
    approval_id = f"appr-{digest}"

    commands: list[dict[str, Any]] = []
    for argv in planned_argvs:
        commands.append({
            "hash": command_hash(target=target, argv=argv, sudo=sudo),
            "argv": argv,
        })

    return ApprovalRecord(
        approval_id=approval_id,
        ts_utc=ts,
        target=target,
        scope=scope,
        capability=capability,
        decision=decision.value,
        sudo=sudo,
        commands=commands,
    )


def prompt_approval(message: str, *, context: Optional[dict[str, Any]] = None) -> ApprovalDecision:
    """
    Ask the human what to do.
    Default behavior is SKIP.

    If TARGET is set, display it so it's obvious which machine will be affected.
    'context' is optional and exists so the caller can show richer info later
    without breaking older call sites.
    """
    target = os.environ.get("TARGET", "").strip()
    ctx = context or {}

    print("\nCommand:")
    if target:
        print(f"  Target: {target}")
    print(f"  {message}")

    # Optional extra context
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