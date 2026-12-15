import os
import shlex
import subprocess
from pathlib import Path
from typing import Iterable, Any

from capabilities.registry import Capability
from capabilities.resolver import resolve_capabilities
from execution.safety import safety_check
from execution.approval import (
    prompt_approval,
    prompt_step_approval,
    ApprovalDecision,
    build_approval_record,
    command_hash,
)
from execution.logger import RunLogger
from execution.transcript import ExecutionTranscript


def _policy_allows(argv: list[str], use_sudo: bool, target: str | None) -> tuple[bool, str]:
    """
    HARD GATE: if this returns (False, reason), nothing executes.

    Conservative by design. Expand later; don't weaken casually.
    """
    banned_tools = {"tar", "rsync", "scp", "sftp", "dd", "nc", "netcat", "base64", "curl", "wget"}
    banned_paths = {"/home", "/root", "/etc/shadow"}
    banned_substrings = {".ssh/", "id_rsa", "id_ed25519", "authorized_keys", "known_hosts"}

    if not argv:
        return False, "Empty argv"

    prog = argv[0].split("/")[-1]

    if prog in {"bash", "sh", "zsh", "fish", "dash", "ksh"}:
        return False, f"Blocked shell execution: {prog}"

    if prog in banned_tools:
        return False, f"Blocked dangerous tool: {prog}"

    for a in argv[1:]:
        for p in banned_paths:
            if a == p or a.startswith(p + "/"):
                return False, f"Blocked sensitive path access: {a}"
        for s in banned_substrings:
            if s in a:
                return False, f"Blocked sensitive reference: {a}"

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


def _verify_remote_host_pinned(target: str, transcript: ExecutionTranscript) -> None:
    """
    Fail-closed remote identity pinning.

    Requires:
      - TARGET_HOSTKEY_SHA256 env var set to expected fingerprint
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

    transcript.render_event(
        {"event": "remote_identity_verified", "target": target, "known_hosts": known_hosts, "fingerprint": expected}
    )


def _ssh_argv(target: str, argv: list[str]) -> list[str]:
    """
    Non-interactive, locked-down SSH transport.

    - No agent forwarding
    - No any port forwarding (local/remote/dynamic)
    - No local commands via ssh config
    - No TTY
    - Key-based only (no passwords, no keyboard-interactive)
    - Strict host key checking with explicit known_hosts path
    """
    known_hosts = _get_known_hosts_path()
    remote_cmd = " ".join(shlex.quote(a) for a in argv)

    return [
        "ssh",
        "-T",  # disable TTY allocation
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


def _step_approval_enabled() -> bool:
    """
    STEP_APPROVAL=1 enables per-command approvals.
    Default is OFF (0).
    """
    return os.environ.get("STEP_APPROVAL", "0").strip() == "1"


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
    step_approval = _step_approval_enabled()

    print(f"\n=== MODE: {mode}{target_str} ===\n")
    transcript.write(f"mode: {mode}{target_str}")
    transcript.write(f"step_approval: {'enabled' if step_approval else 'disabled'}")

    if target:
        _verify_remote_host_pinned(target, transcript)

    for capability, commands in resolved.items():
        logger.emit("capability", {"name": capability.value})
        transcript.render_event({"event": "capability", "name": capability.value})

        # Normalize commands once
        normalized: list[tuple[str | None, list[str]]] = []
        raw_commands: list[str] = []
        for item in commands:
            label, argv = _normalize_command_item(item)
            normalized.append((label, argv))
            raw_commands.append(" ".join(argv))

        safety_check(raw_commands, allow_sudo=allow_sudo)

        # Capability-level approval always happens
        cap_decision = prompt_approval(f"Execute commands for capability '{capability.value}'?")

        logger.emit("approval", {"capability": capability.value, "decision": cap_decision.name})
        transcript.render_event({"event": "approval", "decision": cap_decision.name})

        if cap_decision == ApprovalDecision.SKIP:
            transcript.write("status: skipped")
            continue

        cap_wants_sudo = cap_decision == ApprovalDecision.RUN_WITH_SUDO

        if cap_wants_sudo and not allow_sudo:
            transcript.write("status: blocked (sudo not allowed)")
            logger.emit(
                "error",
                {
                    "capability": capability.value,
                    "message": "sudo requested but policy disallows allow_sudo",
                },
            )
            continue

        # Record capability-level approval record (planned commands)
        planned_argvs = [((["sudo"] + argv) if cap_wants_sudo else argv) for _, argv in normalized]
        cap_record = build_approval_record(
            scope="capability",
            capability=capability.value,
            decision=cap_decision,
            target=target,
            sudo=cap_wants_sudo,
            planned_argvs=planned_argvs,
        )
        transcript.render_event({"event": "approval_record", "record": cap_record.to_dict()})
        logger.emit("approval_record", cap_record.to_dict())

        # If step approvals are disabled: execute all steps using cap_wants_sudo
        if not step_approval:
            for label, argv in normalized:
                if label:
                    print(f"\n>>> {label}")
                    transcript.write(f"step: {label}")

                final_argv = (["sudo"] + argv) if cap_wants_sudo else argv
                printable = (f"[{target}] " if target else "") + " ".join(final_argv)

                allowed, reason = _policy_allows(final_argv, cap_wants_sudo, target)
                if not allowed:
                    print(f">>> {printable}")
                    logger.emit("error", {"command": printable, "message": f"POLICY BLOCK: {reason}"})
                    transcript.render_event({"event": "blocked", "command": printable, "reason": reason})
                    raise RuntimeError(f"Execution blocked by policy: {reason}")

                h = command_hash(target=target, argv=final_argv, sudo=cap_wants_sudo)
                exec_argv = _ssh_argv(target, final_argv) if target else final_argv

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
                    {"command": printable, "hash": h, "sudo": cap_wants_sudo, "dry_run": dry_run, "result": result, "target": target or "local"},
                )
                transcript.render_event(
                    {"event": "command", "command": printable, "hash": h, "sudo": cap_wants_sudo, "dry_run": dry_run, "result": result, "target": target or "local"},
                )

            continue  # next capability

        # Step approvals enabled: one prompt per command
        for idx, (label, argv) in enumerate(normalized, start=1):
            if label:
                print(f"\n>>> {label}")
                transcript.write(f"step: {label}")

            default_final = (["sudo"] + argv) if cap_wants_sudo else argv
            default_printable = (f"[{target}] " if target else "") + " ".join(default_final)

            step_decision = prompt_step_approval(
                capability=capability.value,
                step_index=idx,
                step_label=label,
                printable_cmd=default_printable,
                target=target,
            )

            transcript.render_event(
                {"event": "step_decision", "decision": step_decision.name, "step_index": idx, "step_label": label, "command": default_printable}
            )
            logger.emit(
                "step_decision",
                {"capability": capability.value, "decision": step_decision.name, "step_index": idx, "step_label": label, "command": default_printable, "target": target or "local"},
            )

            if step_decision == ApprovalDecision.SKIP:
                continue

            step_use_sudo = step_decision == ApprovalDecision.RUN_WITH_SUDO

            if step_use_sudo and not allow_sudo:
                transcript.render_event(
                    {"event": "blocked", "command": default_printable, "reason": "sudo not allowed by policy (allow_sudo=False)"}
                )
                logger.emit("error", {"command": default_printable, "message": "sudo requested but policy disallows allow_sudo"})
                continue

            final_argv = (["sudo"] + argv) if step_use_sudo else argv
            printable = (f"[{target}] " if target else "") + " ".join(final_argv)

            step_record = build_approval_record(
                scope="step",
                capability=capability.value,
                decision=step_decision,
                target=target,
                sudo=step_use_sudo,
                planned_argvs=[final_argv],
                step_index=idx,
                step_label=label,
            )
            transcript.render_event({"event": "approval_record", "record": step_record.to_dict()})
            logger.emit("approval_record", step_record.to_dict())

            allowed, reason = _policy_allows(final_argv, step_use_sudo, target)
            if not allowed:
                print(f">>> {printable}")
                logger.emit("error", {"command": printable, "message": f"POLICY BLOCK: {reason}"})
                transcript.render_event({"event": "blocked", "command": printable, "reason": reason})
                raise RuntimeError(f"Execution blocked by policy: {reason}")

            h = command_hash(target=target, argv=final_argv, sudo=step_use_sudo)
            exec_argv = _ssh_argv(target, final_argv) if target else final_argv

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
                {"command": printable, "hash": h, "sudo": step_use_sudo, "dry_run": dry_run, "result": result, "target": target or "local"},
            )
            transcript.render_event(
                {"event": "command", "command": printable, "hash": h, "sudo": step_use_sudo, "dry_run": dry_run, "result": result, "target": target or "local"},
            )


def run_fix(capability_id: str, *, dry_run: bool = True, allow_sudo: bool = False) -> None:
    cap = Capability(capability_id)
    run_fixes([cap], dry_run=dry_run, allow_sudo=allow_sudo)