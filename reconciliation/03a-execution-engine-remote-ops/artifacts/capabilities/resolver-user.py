import platform
from typing import Dict, List, Tuple

from capabilities.registry import Capability
from capabilities.linux import LINUX_CAPABILITIES
from capabilities.windows import WINDOWS_CAPABILITIES

# NEW: SteamOS-specific capability map (we'll create this next)
try:
    from capabilities.linux_steamos import LINUX_STEAMOS_CAPABILITIES  # type: ignore
except Exception:
    LINUX_STEAMOS_CAPABILITIES = None  # type: ignore


class UnsupportedCapabilityError(RuntimeError):
    pass


class UnsupportedOSError(RuntimeError):
    pass


def _read_os_release() -> Dict[str, str]:
    """
    Parse /etc/os-release into a dict. Safe on any Linux; returns {} if unavailable.
    """
    data: Dict[str, str] = {}
    try:
        with open("/etc/os-release", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                data[k.strip()] = v
    except Exception:
        return {}
    return data


def detect_os() -> str:
    """
    Returns a normalized OS identifier.

    Possible values:
      - windows
      - linux-steamos
      - linux-arch
      - linux-debian
      - linux-fedora
      - linux-other
    """
    system = platform.system().lower()

    if system == "windows":
        return "windows"

    if system == "linux":
        osr = _read_os_release()
        os_id = (osr.get("ID") or "").lower()
        id_like = (osr.get("ID_LIKE") or "").lower()

        # SteamOS commonly reports ID=steamos (or related).
        if os_id == "steamos" or "steamos" in id_like:
            return "linux-steamos"

        # Arch-like
        if os_id == "arch" or "arch" in id_like:
            return "linux-arch"

        # Debian/Ubuntu-like
        if os_id in ("debian", "ubuntu", "linuxmint", "pop") or any(
            x in id_like for x in ("debian", "ubuntu")
        ):
            return "linux-debian"

        # Fedora/RHEL-like
        if os_id in ("fedora", "rhel", "centos", "rocky", "almalinux") or any(
            x in id_like for x in ("fedora", "rhel", "centos")
        ):
            return "linux-fedora"

        return "linux-other"

    raise UnsupportedOSError(f"Unsupported OS: {system}")


def _select_capability_map(os_name: str) -> Tuple[str, Dict[Capability, Dict[str, List[str]]]]:
    """
    Returns (normalized_os_family, capability_map).
    normalized_os_family is 'linux' or 'windows' for error messages / reporting.
    """
    if os_name == "windows":
        return "windows", WINDOWS_CAPABILITIES

    # Linux flavors
    if os_name == "linux-steamos":
        if LINUX_STEAMOS_CAPABILITIES is not None:
            return "linux", LINUX_STEAMOS_CAPABILITIES
        # If SteamOS map isn't present yet, fall back to generic Linux map
        return "linux", LINUX_CAPABILITIES

    # For now, other Linux variants use the generic map.
    # (If you later want linux_arch.py etc., we can add them.)
    return "linux", LINUX_CAPABILITIES


def resolve_capabilities(
    capabilities: List[Capability],
) -> Dict[Capability, List[str]]:
    """
    Maps approved capabilities to OS-specific command lists.
    NEVER executes commands.
    """
    os_name = detect_os()
    os_family, capability_map = _select_capability_map(os_name)

    resolved: Dict[Capability, List[str]] = {}

    for capability in capabilities:
        if capability not in capability_map:
            raise UnsupportedCapabilityError(
                f"{capability.value} is not supported on {os_name}"
            )

        resolved[capability] = capability_map[capability]["commands"]

    return resolved