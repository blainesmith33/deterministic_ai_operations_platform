from enum import Enum


class Capability(Enum):
    """
    Canonical list of all actions the agent is ever allowed to perform.

    If a capability is not listed here, it is not executable.
    """

    # Diagnostics (read-only)
    BATTERY_STATUS = "BATTERY_STATUS"

    # Repairs / changes
    POWER_TUNING = "POWER_TUNING"
    SYSTEM_INTEGRITY = "SYSTEM_INTEGRITY"


def all_capability_ids() -> list[str]:
    return [c.value for c in Capability]

this is my current file