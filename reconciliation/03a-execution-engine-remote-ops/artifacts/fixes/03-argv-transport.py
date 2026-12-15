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


def _policy_allows(argv: list[str], use_sudo: bool, target: str | None) -> tuple[bool, str]:
    """
    HARD GATE: if this returns (False, reason), nothing executes.

    This is intentionally conservative. Expand allow rules later; don't weaken casually.
    """
    banned_tools = {"tar", "rsync", "scp", "sftp", "dd", "nc", "netcat", "base64", "curl", "wget"}
    banned_paths = {"/home", "/root", "/etc/shadow"}
    banned_substrings = {".ssh/", "id_rsa", "id_ed25519", "authorized_keys", "known_hosts"}

    if not argv:
        return False, "Empty argv"

    prog = argv[0].split("/")[-1]

    # Block shells explicitly (remote commands still execute via a shell, so block shell programs)
    if prog in {"bash", "sh", "zsh", "fish", "dash", "ksh"}:
        return False, f"Blocked shell execution: {prog}"

    # Block bulk/exfil tools by default
    if prog in banned_tools:
        return False, f"Blocked dangerous tool: {prog}"

    # Block sensitive paths / key material references in args
    for a in argv[1:]:
        for p in banned_paths:
            if a == p or a.startswith(p + "/"):
                return False, f"Blocked sensitive path access: {a}"
        for s in banned_substrings:
            if s in a:
                return False, f"Blocked sensitive reference: {a}"

    # Remote exfil extra guard (belt & suspenders)
    if target and prog in {"scp", "rsync", "tar"}:
        return False, "Blocked remote data exfiltration attempt"

    return True, "Allowed"


def _normalize_command_item(item: Any) -> tuple[str | None, list[str]]:
    """
    Accept either:
      - "some command string"            -> split into argv (shlex)
      - {"label": "...", "cmd": "..."}   -> cmd split into argv
      - {"label": "...", "argv": [...]}  -> argv used directly (preferred)

    Returns: (label, argv)
    """
    def _clean_label(x: Any) -> str | None:
        if isinstance(x, str) and x.strip():
            return x.strip()
        return None

    if isinstance(item, str):
        argv = shlex.split(item)
        if not argv:
            raise ValueError(f"Empty command string: {item!r}")
        return None, argv

    if isinstance(item, dict):
        label = _clean_label(item.get("label"))

        argv = item.get("argv")
        if argv is not None:
            if not isinstance(argv, list) or not all(isinstance(s, str) and s.strip() for s in argv):
                raise ValueError(f"Invalid argv (must be list[str]): {item!r}")
            return label, [s.strip() for s in argv]

        cmd = item.get("cmd")
        if isinstance(cmd, str) and cmd.strip():
            argv = shlex.split(cmd)
            if not argv:
                raise ValueError(f"Empty cmd after split: {item!r}")
            return label, argv

        raise ValueError(f"Invalid command item (missing cmd/argv): {item!r}")

    raise ValueError(f"Invalid command item type: {type(item).__name__}: {item!r}")


def _get_target() -> str | None:
    """
    If set, TARGET should be 'user@host' (or host if ssh config handles user).
    """
    t = os.environ.get("TARGET", "").strip()
    return t or None


def _ssh_argv(target: str, argv: list[str]) -> list[str]:
    """
    Non-interactive SSH execution.

    SSH requires a single remote command string, so we construct it safely from argv
    using shell quoting (shlex.quote). This prevents remote shell injection via tokens.
    """
    remote_cmd = " ".join(shlex.quote(a) for a in argv)
    return [
        "ssh",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-T",
        target,
        remote_cmd,
    ]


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

        # Safety check on raw capability commands (string form for existing safety_check)
        raw_commands: list[str] = []
        for item in commands:
            _, argv = _normalize_command_item(item)
            raw_commands.append(" ".join(argv))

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
            logger.emit(
                "error",
                {
                    "capability": capability.value,
                    "message": "sudo requested but policy disallows allow_sudo",
                },
            )
            continue

        for item in commands:
            label, argv = _normalize_command_item(item)

            if label:
                print(f"\n>>> {label}")
                transcript.write(f"step: {label}")

            final_argv = (["sudo"] + argv) if use_sudo else argv

            # HARD POLICY GATE (non-bypassable)
            allowed, reason = _policy_allows(final_argv, use_sudo, target)
            printable = (f"[{target}] " if target else "") + " ".join(final_argv)

            if not allowed:
                print(f">>> {printable}")
                logger.emit("error", {"command": printable, "message": f"POLICY BLOCK: {reason}"})
                transcript.render_event({"event": "blocked", "command": printable, "reason": reason})
                raise RuntimeError(f"Execution blocked by policy: {reason}")

            # Build execution argv
            if target:
                exec_argv = _ssh_argv(target, final_argv)
            else:
                exec_argv = final_argv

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