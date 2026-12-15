import os
import subprocess
from typing import Iterable, Any

from capabilities.registry import Capability
from capabilities.resolver import resolve_capabilities
from execution.safety import safety_check
from execution.approval import prompt_approval, ApprovalDecision
from execution.logger import RunLogger
from execution.transcript import ExecutionTranscript

def _policy_allows(command: str, use_sudo: bool, target: str | None) -> tuple[bool, str]:
    # Absolute kill list – never allowed
    banned_tools = ["tar", "rsync", "scp", "sftp", "dd", "nc", "netcat", "base64", "curl", "wget"]
    banned_paths = ["/home", "/root", ".ssh", "id_rsa", "id_ed25519", "/etc/shadow"]

    for tool in banned_tools:
        if tool in command:
            return False, f"Blocked dangerous tool: {tool}"

    for path in banned_paths:
        if path in command:
            return False, f"Blocked sensitive path access: {path}"

    # No interactive shells ever
    if "bash" in command or "sh " in command or "shell=True" in command:
        return False, "Blocked shell execution"

    # No sudo unless explicitly allowed earlier (you already check allow_sudo)
    if use_sudo and "sudo" not in command:
        pass  # already handled by your logic

    # No remote file exfiltration tools
    if target and any(x in command for x in ["scp", "rsync", "tar"]):
        return False, "Blocked remote data exfiltration attempt"

    return True, "Allowed"

def _normalize_command_item(item: Any) -> tuple[str | None, str]:
    """
    Accept either:
      - "some command string"
      - {"label": "...", "cmd": "..."}

    Returns: (label, cmd)
    """
    if isinstance(item, str):
        return None, item
    if isinstance(item, dict):
        cmd = item.get("cmd")
        if not isinstance(cmd, str) or not cmd.strip():
            raise ValueError(f"Invalid command item (missing/empty cmd): {item!r}")
        label = item.get("label")
        if isinstance(label, str):
            label = label.strip() or None
        else:
            label = None
        return label, cmd
    raise ValueError(f"Invalid command item type: {type(item).__name__}: {item!r}")


def _get_target() -> str | None:
    """
    If set, TARGET should be 'user@host' (or host if ssh config handles user).
    """
    t = os.environ.get("TARGET", "").strip()
    return t or None


def _ssh_argv(target: str, cmd: str) -> list[str]:
    # Let ssh run the command via the remote default shell (same as your collector).
    # Avoid bash -lc because login shell init can break non-interactive runs.
    return ["ssh", target, cmd]


def run_fixes(
    capabilities: Iterable[Capability],
    *,
    dry_run: bool = True,
    allow_sudo: bool = False,
) -> None:
    logger = RunLogger()
    transcript = ExecutionTranscript()

    resolved = resolve_capabilities(list(capabilities))

    mode = "DRY-RUN (no changes will be made)" if dry_run else "LIVE RUN (system may change)"
    target = _get_target()
    target_str = f" (remote: {target})" if target else " (local)"

    print(f"\n=== MODE: {mode}{target_str} ===\n")
    transcript.write(f"mode: {mode}{target_str}")

    for capability, commands in resolved.items():
        logger.emit("capability", {"name": capability.value})
        transcript.render_event({"event": "capability", "name": capability.value})

        # Safety check on raw capability commands (not ssh wrapper)
        raw_commands: list[str] = []
        for item in commands:
            _, cmd = _normalize_command_item(item)
            raw_commands.append(cmd)

        safety_check(raw_commands, allow_sudo=allow_sudo)

        decision = prompt_approval(
            f"Execute all commands for capability '{capability.value}'?"
        )

        logger.emit(
            "approval",
            {"capability": capability.value, "decision": decision.name},
        )
        transcript.render_event(
            {"event": "approval", "decision": decision.name}
        )

        if decision == ApprovalDecision.SKIP:
            transcript.write("status: skipped")
            continue

        use_sudo = decision == ApprovalDecision.RUN_WITH_SUDO

        if use_sudo and not allow_sudo:
            transcript.write("status: blocked (sudo not allowed)")
            logger.emit(
                "error",
                {
                    "capability": capability.value,
                    "message": "sudo requested but policy disallows allow_sudo",
                },
            )
            continue

        for item in commands:
            label, command = _normalize_command_item(item)

            if label:
                print(f"\n>>> {label}")
                transcript.write(f"step: {label}")

            final_command = f"sudo {command}" if use_sudo else command

            if target:
                printable = f"[{target}] {final_command}"
                exec_argv = _ssh_argv(target, final_command)
            else:
                printable = final_command
                exec_argv = None

            print(f">>> {printable}")

            if dry_run:
                result = "dry-run"
            else:
                try:
                    if target:
                        subprocess.run(exec_argv, check=True)
                    else:
                        subprocess.run(final_command, shell=True, check=True)
                    result = "success"
                except subprocess.CalledProcessError as e:
                    logger.emit(
                        "error",
                        {"command": printable, "message": f"exit {e.returncode}"},
                    )
                    transcript.render_event(
                        {"event": "error", "message": f"{printable} failed"}
                    )
                    raise

            logger.emit(
                "command",
                {
                    "command": printable,
                    "sudo": use_sudo,
                    "dry_run": dry_run,
                    "result": result,
                    "target": target or "local",
                },
            )
            transcript.render_event(
                {
                    "event": "command",
                    "command": printable,
                    "sudo": use_sudo,
                    "dry_run": dry_run,
                    "result": result,
                    "target": target or "local",
                }
            )


def run_fix(capability_id: str, *, dry_run: bool = True, allow_sudo: bool = False) -> None:
    """
    Backwards-compatible wrapper for agent.py.
    Executes a single capability by ID string (e.g., 'BATTERY_STATUS').
    If TARGET is set, commands execute remotely over SSH.
    """
    cap = Capability(capability_id)
    run_fixes([cap], dry_run=dry_run, allow_sudo=allow_sudo)

please just fix and return