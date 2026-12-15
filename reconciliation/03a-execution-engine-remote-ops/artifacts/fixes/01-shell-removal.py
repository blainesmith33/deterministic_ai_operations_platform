import os
import shlex
import subprocess
from typing import Iterable, Any

from capabilities.registry import Capability
from capabilities.resolver import resolve_capabilities
from execution.safety import safety_check
from execution.approval import prompt_approval, ApprovalDecision
from execution.logger import RunLogger
from execution.transcript import ExecutionTranscript


def _policy_allows(command: str, use_sudo: bool, target: str | None) -> tuple[bool, str]:
    banned_tools = ["tar", "rsync", "scp", "sftp", "dd", "nc", "netcat", "base64", "curl", "wget"]
    banned_paths = ["/home", "/root", ".ssh", "id_rsa", "id_ed25519", "/etc/shadow"]

    for tool in banned_tools:
        if tool in command:
            return False, f"Blocked dangerous tool: {tool}"

    for path in banned_paths:
        if path in command:
            return False, f"Blocked sensitive path access: {path}"

    if "bash" in command or "sh " in command:
        return False, "Blocked interactive shell execution"

    if target and any(x in command for x in ["scp", "rsync", "tar"]):
        return False, "Blocked remote data exfiltration attempt"

    return True, "Allowed"


def _normalize_command_item(item: Any) -> tuple[str | None, str]:
    if isinstance(item, str):
        return None, item
    if isinstance(item, dict):
        cmd = item.get("cmd")
        if not isinstance(cmd, str) or not cmd.strip():
            raise ValueError(f"Invalid command item (missing/empty cmd): {item!r}")
        label = item.get("label")
        label = label.strip() if isinstance(label, str) and label.strip() else None
        return label, cmd
    raise ValueError(f"Invalid command item type: {type(item).__name__}: {item!r}")


def _get_target() -> str | None:
    t = os.environ.get("TARGET", "").strip()
    return t or None


def _ssh_argv(target: str, cmd: str) -> list[str]:
    return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", target, cmd]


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

        raw_commands: list[str] = []
        for item in commands:
            _, cmd = _normalize_command_item(item)
            raw_commands.append(cmd)

        safety_check(raw_commands, allow_sudo=allow_sudo)

        decision = prompt_approval(
            f"Execute all commands for capability '{capability.value}'?"
        )

        logger.emit("approval", {"capability": capability.value, "decision": decision.name})
        transcript.render_event({"event": "approval", "decision": decision.name})

        if decision == ApprovalDecision.SKIP:
            transcript.write("status: skipped")
            continue

        use_sudo = decision == ApprovalDecision.RUN_WITH_SUDO

        if use_sudo and not allow_sudo:
            transcript.write("status: blocked (sudo not allowed)")
            logger.emit("error", {
                "capability": capability.value,
                "message": "sudo requested but policy disallows allow_sudo",
            })
            continue

        for item in commands:
            label, command = _normalize_command_item(item)

            if label:
                print(f"\n>>> {label}")
                transcript.write(f"step: {label}")

            final_command = f"sudo {command}" if use_sudo else command

            allowed, reason = _policy_allows(final_command, use_sudo, target)
            if not allowed:
                logger.emit("error", {"command": final_command, "message": f"POLICY BLOCK: {reason}"})
                transcript.render_event({"event": "blocked", "command": final_command, "reason": reason})
                raise RuntimeError(f"Execution blocked by policy: {reason}")

            if target:
                printable = f"[{target}] {final_command}"
                exec_argv = _ssh_argv(target, final_command)
            else:
                printable = final_command
                exec_argv = shlex.split(final_command)

            print(f">>> {printable}")

            if dry_run:
                result = "dry-run"
            else:
                try:
                    subprocess.run(exec_argv, check=True)
                    result = "success"
                except subprocess.CalledProcessError as e:
                    logger.emit("error", {"command": printable, "message": f"exit {e.returncode}"})
                    transcript.render_event({"event": "error", "message": f"{printable} failed"})
                    raise

            logger.emit("command", {
                "command": printable,
                "sudo": use_sudo,
                "dry_run": dry_run,
                "result": result,
                "target": target or "local",
            })
            transcript.render_event({
                "event": "command",
                "command": printable,
                "sudo": use_sudo,
                "dry_run": dry_run,
                "result": result,
                "target": target or "local",
            })


def run_fix(capability_id: str, *, dry_run: bool = True, allow_sudo: bool = False) -> None:
    cap = Capability(capability_id)
    run_fixes([cap], dry_run=dry_run, allow_sudo=allow_sudo)