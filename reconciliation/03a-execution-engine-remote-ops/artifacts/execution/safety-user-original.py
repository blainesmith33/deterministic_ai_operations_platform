from typing import Iterable

# Extremely conservative denylist
DENYLIST = [
    "rm -rf /",
    "mkfs",
    "dd if=",
    "shutdown",
    "reboot",
    ":(){",  # fork bomb
]

def is_dangerous(command: str) -> bool:
    return any(bad in command for bad in DENYLIST)

def requires_sudo(command: str) -> bool:
    # Safety policy is about the requested command, not transport wrappers.
    return command.strip().startswith("sudo ")

def safety_check(
    commands: Iterable[str],
    *,
    allow_sudo: bool,
) -> None:
    """
    Raises RuntimeError if a command violates safety policy.
    Checks the raw commands defined by capabilities (not ssh wrappers).
    """
    for command in commands:
        if is_dangerous(command):
            raise RuntimeError(f"Blocked dangerous command: {command}")

        if requires_sudo(command) and not allow_sudo:
            raise RuntimeError(f"Sudo not permitted: {command}")