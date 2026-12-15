import os
import subprocess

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

def run(cmd_argv: list[str]) -> str:
    if TARGET:
        # Send a single shell string to the remote machine (diagnostics only for now).
        remote_cmd = cmd_argv[2] if cmd_argv[:2] == ["bash", "-lc"] else " ".join(cmd_argv)
        return subprocess.check_output(["ssh", TARGET, remote_cmd], text=True, errors="ignore")
    return subprocess.check_output(cmd_argv, text=True, errors="ignore")

results = {}

for name, cmd_argv in COMMANDS.items():
    print(f"Running {name}...")
    try:
        results[name] = run(cmd_argv)
    except subprocess.CalledProcessError as e:
        results[name] = f"ERROR: {e}\n"

with open("xps_diagnostics.txt", "w", encoding="utf-8") as f:
    for section, text in results.items():
        f.write(f"\n=== {section.upper()} ===\n{text}")

print("Diagnostics collected into xps_diagnostics.txt")
if TARGET:
    print(f"(Collected remotely from {TARGET})")

this is my current file, please fix and return