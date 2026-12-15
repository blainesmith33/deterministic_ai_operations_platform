import os
import platform
from typing import Any, Dict, List, Tuple

from capabilities.registry import get_capability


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

        if os_id == "steamos" or "steamos" in id_like:
            return "linux-steamos"
        if os_id == "arch" or "arch" in id_like:
            return "linux-arch"
        if os_id in ("debian", "ubuntu", "linuxmint", "pop") or any(x in id_like for x in ("debian", "ubuntu")):
            return "linux-debian"
        if os_id in ("fedora", "rhel", "centos", "rocky", "almalinux") or any(x in id_like for x in ("fedora", "rhel", "centos")):
            return "linux-fedora"

        return "linux-other"

    raise UnsupportedOSError(f"Unsupported OS: {system}")


def _is_remote_run() -> bool:
    return bool(os.environ.get("TARGET", "").strip())


def _coerce_commands_from_registry(cap: Dict[str, Any]) -> List[Dict[str, Any] | str]:
    """
    Convert registry 'steps' into the command-item format consumed by fixes.py:
      - either "cmd string"
      - or {"label": "...", "cmd": "..."} / {"label": "...", "argv": [...]}

    We output dict items so you get stable step labels in transcripts.
    """
    steps = cap.get("steps")
    if not isinstance(steps, list) or not steps:
        raise UnsupportedCapabilityError(f"{cap.get('capability_id')} has no steps")

    out: List[Dict[str, Any] | str] = []
    for st in steps:
        if not isinstance(st, dict):
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step is not an object")

        step_id = st.get("step_id")
        cmd = st.get("cmd")
        if not isinstance(step_id, str) or not step_id.strip():
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step missing step_id")
        if not isinstance(cmd, str) or not cmd.strip():
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step {step_id} missing cmd")

        # label will show up in your fixes.py transcript as ">>> label"
        out.append({"label": step_id, "cmd": cmd})

    return out


def _enforce_remote_ok(capability_id: str, cap: Dict[str, Any]) -> None:
    """
    Remote Trust Model enforcement:
    If TARGET is set, every step must be remote_ok=true OR we fail-closed.
    """
    if not _is_remote_run():
        return

    steps = cap.get("steps")
    if not isinstance(steps, list):
        raise UnsupportedCapabilityError(f"{capability_id} invalid registry: steps not a list")

    for st in steps:
        if not isinstance(st, dict):
            continue
        step_id = st.get("step_id")
        remote_ok = st.get("remote_ok")
        if remote_ok is not True:
            raise UnsupportedCapabilityError(
                f"{capability_id} step '{step_id}' is not remote_ok=true, refusing remote execution"
            )


def resolve_capabilities(capabilities: List[Any]) -> Dict[Any, List[Dict[str, Any] | str]]:
    """
    Maps approved capabilities to command lists using the JSON registry as source of truth.
    NEVER executes commands.

    Input supports:
      - list[str] of capability_id
      - list of Enum-like objects with a .value string (backwards compatible)

    Returns: dict keyed by the same type passed in (string in practice),
             values are command items (strings or dicts).
    """
    _ = detect_os()  # currently informational; kept for future OS-specific registry overlays

    resolved: Dict[Any, List[Dict[str, Any] | str]] = {}

    for cap_in in capabilities:
        capability_id = getattr(cap_in, "value", None) or str(cap_in)

        try:
            cap_obj = get_capability(capability_id)
        except KeyError:
            raise UnsupportedCapabilityError(f"{capability_id} is not present in capability_registry.json")

        # Remote Trust Model: enforce registry remote_ok flags if TARGET is set
        _enforce_remote_ok(capability_id, cap_obj)

        # Convert registry steps -> executable command items
        commands = _coerce_commands_from_registry(cap_obj)
        resolved[cap_in] = commands

    return resolved
