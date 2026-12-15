# execution/safety.py
from __future__ import annotations

from typing import Any, Iterable, Sequence, Union


CommandLike = Union[str, Sequence[str]]


def requires_sudo(command: CommandLike) -> bool:
    """Return True if a command requires sudo.

    Supports:
      - string commands (legacy): "sudo apt update"
      - argv commands (preferred): ["sudo", "apt", "update"]
    """
    if isinstance(command, str):
        return command.strip().startswith("sudo ")
    # argv / sequence
    try:
        return len(command) > 0 and str(command[0]).strip() == "sudo"
    except Exception:
        return False


def safety_check(commands: Iterable[CommandLike], *, allow_sudo: bool) -> None:
    """Basic safety checks that run BEFORE policy gating.

    NOTE: This is intentionally minimal. The authoritative enforcement is:
      - PolicyGate (deny tools / paths / exfil)
      - Capability step allowlist & hashing
      - Approval system
    """
    for command in commands:
        if requires_sudo(command) and not allow_sudo:
            raise PermissionError("Sudo requested but AI_AGENT_ALLOW_SUDO is not enabled.")
