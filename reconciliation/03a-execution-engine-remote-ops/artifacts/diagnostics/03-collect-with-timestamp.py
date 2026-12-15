import os
import subprocess
from pathlib import Path
from datetime import datetime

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
    p = os.environ.get("KNOWN_HOSTS_PATH", "").strip()
    if p:
        return p
    return str(Path.home() / ".ssh" / "known_hosts")


def _target_host_part(target: str) -> str:
    if "@" in target:
        return target.split("@", 1)[1]
    return target


def _verify_remote_host_pinned(target: str) -> None:
    expected = os.environ.get("TARGET_HOSTKEY_SHA256", "").strip()
    if not expected:
        raise RuntimeError(
            "Remote target requires pinning: set TARGET_HOSTKEY_SHA256 to the expected SSH host key fingerprint "
            "(format like 'SHA256:...')."
        )

    known_hosts = _get_known_hosts_path()
    host = _target_host_part(target)

    if not Path(known_hosts).exists():
        raise RuntimeError(f"known_hosts not found at {known_hosts}")

    found = subprocess.run(
        ["ssh-keygen", "-F", host, "-f", known_hosts],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if found.returncode != 0 or not found.stdout.strip():
        raise RuntimeError(f"No pinned host key for '{host}' in {known_hosts}")

    fp = subprocess.run(
        ["ssh-keygen", "-lf", "-"],
        input=found.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if expected not in fp.stdout:
        raise RuntimeError(f"Host key fingerprint mismatch for '{host}'")


def _ssh_argv(target: str, remote_cmd: str) -> list[str]:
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
        _verify_remote_host_pinned(TARGET)
        remote_cmd = cmd_argv[2] if cmd_argv[:2] == ["bash", "-lc"] else " ".join(cmd_argv)
        return subprocess.check_output(_ssh_argv(TARGET, remote_cmd), text=True, errors="ignore")
    return subprocess.check_output(cmd_argv, text=True, errors="ignore")


results = {}

for name, cmd_argv in COMMANDS.items():
    print(f"Running {name}...")
    try:
        results[name] = run(cmd_argv)
    except Exception as e:
        results[name] = f"ERROR: {e}\n"

# --- Timestamp header ---
utc_now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
local_now = datetime.now().isoformat(timespec="seconds")

with open("xps_diagnostics.txt", "w", encoding="utf-8") as f:
    f.write("=== AI DIAGNOSTIC SNAPSHOT ===\n")
    f.write(f"UTC Time:   {utc_now}\n")
    f.write(f"Local Time: {local_now}\n")
    if TARGET:
        f.write(f"Target:     {TARGET}\n")
    else:
        f.write("Target:     local\n")
    f.write("\n")

    for section, text in results.items():
        f.write(f"\n=== {section.upper()} ===\n{text}")

print("Diagnostics collected into xps_diagnostics.txt")
if TARGET:
    print(f"(Collected remotely from {TARGET})")