import os
import shlex
import subprocess
from pathlib import Path
from typing import Iterable, Any

from capabilities.registry import Capability
from capabilities.resolver import resolve_capabilities
from execution.safety import safety_check
from execution.approval import prompt_approval, ApprovalDecision, build_approval_record, command_hash
from execution.logger import RunLogger
from execution.transcript import ExecutionTranscript


def _policy_allows(argv: list[str], use_sudo: bool, target: str | None) -> tuple[bool, str]:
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
    t = os.environ.get("TARGET", "").strip()
    return t or None


def _get_known_hosts_path() -> str:
    p = os.environ.get("KNOWN_HOSTS_PATH", "").strip()
    if p:
        return p
    return str(Path.home() / ".ssh" / "known_hosts")


def _target_host_part(target: str) -> str:
    if "@" in target:
        return target.split("@", 1)[1]
    return target


def _verify_remote_host_pinned(target: str, transcript: ExecutionTranscript) -> None:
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
    known_hosts = _get_known_hosts_path()
    remote_cmd = " ".join(shlex.quote(a) for a in argv)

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

    if target:
        _verify_remote_host_pinned(target, transcript)

    for capability, commands in resolved.items():
        logger.emit("capability", {"name": capability.value})
        transcript.render_event({"event": "capability", "name": capability.value})

        # existing safety_check takes strings for now
        raw_commands: list[str] = []
        normalized_items: list[tuple[str | None, list[str]]] = []
        for item in commands:
            label, argv = _normalize_command_item(item)
            normalized_items.append((label, argv))
            raw_commands.append(" ".join(argv))
        safety_check(raw_commands, allow_sudo=allow_sudo)

        decision = prompt_approval(
            f"Execute all commands for capability '{capability.value}'?",
            context={"capability": capability.value},
        )

        transcript.render_event({"event": "approval", "decision": decision.name})
        logger.emit("approval", {"capability": capability.value, "decision": decision.name})

        if decision == ApprovalDecision.SKIP:
            transcript.write("status: skipped")
            continue

        use_sudo = decision == ApprovalDecision.RUN_WITH_SUDO

        if use_sudo and not allow_sudo:
            transcript.write("status: blocked (sudo not allowed)")
            logger.emit("error", {"capability": capability.value, "message": "sudo requested but policy disallows allow_sudo"})
            continue

        # Build & record audit-grade approval record for THIS capability
        planned_argvs = [((["sudo"] + argv) if use_sudo else argv) for _, argv in normalized_items]
        appr = build_approval_record(
            capability=capability.value,
            decision=decision,
            target=target,
            sudo=use_sudo,
            planned_argvs=planned_argvs,
            scope="capability",
        )
        transcript.render_event({"event": "approval_record", "record": appr.to_dict()})
        logger.emit("approval_record", appr.to_dict())

        # Execute commands
        for (label, argv) in normalized_items:
            if label:
                print(f"\n>>> {label}")
                transcript.write(f"step: {label}")

            final_argv = (["sudo"] + argv) if use_sudo else argv

            # HARD POLICY GATE
            allowed, reason = _policy_allows(final_argv, use_sudo, target)
            printable = (f"[{target}] " if target else "") + " ".join(final_argv)

            if not allowed:
                print(f">>> {printable}")
                logger.emit("error", {"command": printable, "message": f"POLICY BLOCK: {reason}"})
                transcript.render_event({"event": "blocked", "command": printable, "reason": reason})
                raise RuntimeError(f"Execution blocked by policy: {reason}")

            # Hash is computed from argv + sudo + target (stable)
            h = command_hash(target=target, argv=final_argv, sudo=use_sudo)

            # Record planned command (audit)
            transcript.render_event({"event": "command_planned", "command": printable, "hash": h, "sudo": use_sudo, "target": target or "local"})
            logger.emit("command_planned", {"command": printable, "hash": h, "sudo": use_sudo, "target": target or "local"})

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

            # Record executed command (audit)
            logger.emit("command", {"command": printable, "hash": h, "sudo": use_sudo, "dry_run": dry_run, "result": result, "target": target or "local"})
            transcript.render_event({"event": "command", "command": printable, "hash": h, "sudo": use_sudo, "dry_run": dry_run, "result": result, "target": target or "local"})


def run_fix(capability_id: str, *, dry_run: bool = True, allow_sudo: bool = False) -> None:
    cap = Capability(capability_id)
    run_fixes([cap], dry_run=dry_run, allow_sudo=allow_sudo)