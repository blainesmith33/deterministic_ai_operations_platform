import os
import subprocess
from pathlib import Path

# If TARGET is set to user@host, run commands remotely over SSH.
# If unset, run locally.
TARGET = os.environ.get("TARGET", "").strip()

COMMANDS = {
    "uptime": ["uptime"],
    "memory": ["free", "-h"],
    "disk": ["df", "-h"],
    "cpu": ["lscpu"],
    "top": ["bash", "-lc", "top -b -n 1 | head -n 20"],
    "errors": ["journalctl", "-p", "3", "-xb", "--no-pager"],

    "battery_upower": ["bash", "-lc", "upower -d || true"],
    "battery_acpi": ["bash", "-lc", "command -v acpi >/dev/null && acpi -V || echo 'acpi not installed'"],
    "power_supplies": ["bash", "-lc", "ls -l /sys/class/power_supply || true"],
    "battery_capacity": ["bash", "-lc", "cat /sys/class/power_supply/BAT*/capacity 2>/dev/null || true"],
    "battery_status": ["bash", "-lc", "cat /sys/class/power_supply/BAT*/status 2>/dev/null || true"],
    "battery_full_vs_design": ["bash", "-lc", "paste /sys/class/power_supply/BAT*/energy_full /sys/class/power_supply/BAT*/energy_full_design 2>/dev/null || true"],
}


def _get_known_hosts_path() -> str:
    """
    Allow overriding known_hosts for safety & portability.
    Default to ~/.ssh/known_hosts.
    """
    p = os.environ.get("KNOWN_HOSTS_PATH", "").strip()
    if p:
        return p
    return str(Path.home() / ".ssh" / "known_hosts")


def _target_host_part(target: str) -> str:
    """
    Convert TARGET like 'user@host' to 'host' for known_hosts lookup.
    """
    if "@" in target:
        return target.split("@", 1)[1]
    return target


def _verify_remote_host_pinned(target: str) -> None:
    """
    Fail-closed remote identity pinning.

    Requires:
      - TARGET_HOSTKEY_SHA256 env var set to expected fingerprint (format 'SHA256:...')
      - known_hosts contains an entry for this host that matches that fingerprint
    """
    expected = os.environ.get("TARGET_HOSTKEY_SHA256", "").strip()
    if not expected:
        raise RuntimeError(
            "Remote target requires pinning: set TARGET_HOSTKEY_SHA256 to the expected SSH host key fingerprint "
            "(format like 'SHA256:...')."
        )

    known_hosts = _get_known_hosts_path()
    host = _target_host_part(target)

    if not Path(known_hosts).exists():
        raise RuntimeError(
            f"known_hosts not found at {known_hosts}. Create it and pin the host key, then rerun."
        )

    found = subprocess.run(
        ["ssh-keygen", "-F", host, "-f", known_hosts],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if found.returncode != 0 or not found.stdout.strip():
        raise RuntimeError(
            f"No pinned host key for '{host}' in {known_hosts}. "
            "Add it (after verifying out-of-band), then rerun."
        )

    fp = subprocess.run(
        ["ssh-keygen", "-lf", "-"],
        input=found.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if fp.returncode != 0:
        raise RuntimeError(
            f"Failed to compute host key fingerprint from known_hosts: {fp.stderr.strip()}"
        )

    if expected not in fp.stdout:
        raise RuntimeError(
            f"Host key fingerprint mismatch for '{host}'. Expected {expected} but known_hosts has:\n{fp.stdout.strip()}"
        )


def _ssh_argv(target: str, remote_cmd: str) -> list[str]:
    """
    Locked-down, non-interactive SSH transport for diagnostics.

    - Strict host key checking with explicit known_hosts
    - No agent forwarding, no any forwarding
    - No TTY
    - Key-based only (no passwords / keyboard-interactive)
    """
    known_hosts = _get_known_hosts_path()
    return [
        "ssh",
        "-T",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={known_hosts}",
        "-o", "IdentitiesOnly=yes",
        "-o", "ForwardAgent=no",
        "-o", "ClearAllForwardings=yes",
        "-o", "PermitLocalCommand=no",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "RequestTTY=no",
        "-o", "KbdInteractiveAuthentication=no",
        "-o", "PasswordAuthentication=no",
        "-o", "ConnectTimeout=10",
        "-o", "ServerAliveInterval=15",
        "-o", "ServerAliveCountMax=2",
        target,
        remote_cmd,
    ]


def run(cmd_argv: list[str]) -> str:
    if TARGET:
        # HARD TRUST BOUNDARY: verify pinned host identity before any remote command runs.
        _verify_remote_host_pinned(TARGET)

        # Send a single shell string to the remote machine (diagnostics only).
        remote_cmd = cmd_argv[2] if cmd_argv[:2] == ["bash", "-lc"] else " ".join(cmd_argv)
        return subprocess.check_output(_ssh_argv(TARGET, remote_cmd), text=True, errors="ignore")

    return subprocess.check_output(cmd_argv, text=True, errors="ignore")


results = {}

for name, cmd_argv in COMMANDS.items():
    print(f"Running {name}...")
    try:
        results[name] = run(cmd_argv)
    except subprocess.CalledProcessError as e:
        results[name] = f"ERROR: {e}\n"
    except Exception as e:
        results[name] = f"ERROR: {e.__class__.__name__}: {e}\n"

with open("xps_diagnostics.txt", "w", encoding="utf-8") as f:
    for section, text in results.items():
        f.write(f"\n=== {section.upper()} ===\n{text}")

print("Diagnostics collected into xps_diagnostics.txt")
if TARGET:
    print(f"(Collected remotely from {TARGET})")