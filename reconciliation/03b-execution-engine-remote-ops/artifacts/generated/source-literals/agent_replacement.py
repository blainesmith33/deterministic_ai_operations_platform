# agent.py
from __future__ import annotations

import subprocess
import threading
import sys
import time
import os
import atexit
import urllib.request
import json
import signal
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import socket

from fixes import run_fix
from execution.logger import RunLogger
from execution.transcript import ExecutionTranscript
from execution.run_artifact import RunArtifact, RunArtifactError

# -----------------------------
# Paths (project-root aware)
# -----------------------------
HERE = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, ".."))

# Canonical model location (inside this project folder)
DEFAULT_MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "ai-models",
    "mistral-7b-instruct-v0.2.Q4_K_M.gguf",
)

# llama.cpp binaries (repo-local)
LLAMA_BIN_DIR = os.path.join(HERE, "vendor", "llama.cpp", "build", "bin")
DEFAULT_LLAMA_SERVER_BIN = os.path.join(LLAMA_BIN_DIR, "llama-server")

# -----------------------------
# Config: local llama server
# -----------------------------
LLAMA_THREADS = int(os.environ.get("AI_AGENT_LLAMA_THREADS", "4"))
LLAMA_CTX = int(os.environ.get("AI_AGENT_LLAMA_CTX", "2048"))
LLAMA_PORT = int(os.environ.get("AI_AGENT_LLAMA_PORT", "8080"))

LLAMA_URL = os.environ.get("AI_AGENT_LLAMA_URL", f"http://127.0.0.1:{LLAMA_PORT}").rstrip("/")
LLAMA_MODEL_PATH = os.environ.get("AI_AGENT_MODEL_PATH", DEFAULT_MODEL_PATH)
LLAMA_SERVER_BIN = os.environ.get("AI_AGENT_LLAMA_SERVER_BIN", DEFAULT_LLAMA_SERVER_BIN)

# Default: non-persistent server log (temp). Override if you want audits.
LLAMA_SERVER_LOG = os.environ.get(
    "AI_AGENT_LLAMA_SERVER_LOG",
    f"/tmp/llama-server-{os.getpid()}.log",
)

_llama_proc: subprocess.Popen | None = None
_started_llama_here = False


def _http_get_json(url: str, timeout_s: int = 2) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def llama_server_is_up() -> bool:
    try:
        _http_get_json(f"{LLAMA_URL}/v1/models", timeout_s=2)
        return True
    except Exception:
        return False


def start_llama_server() -> None:
    """
    Start llama-server if it's not already running.
    If it is running, do nothing (we won't kill it on exit).
    """
    global _llama_proc, _started_llama_here

    if llama_server_is_up():
        return

    if not os.path.isfile(LLAMA_MODEL_PATH):
        raise FileNotFoundError(
            f"Model not found at:\n  {LLAMA_MODEL_PATH}\n"
            f"Expected default:\n  {DEFAULT_MODEL_PATH}\n"
            f"You can override with AI_AGENT_MODEL_PATH."
        )

    cmd = [
        LLAMA_SERVER_BIN,
        "--host", "127.0.0.1",
        "--port", str(LLAMA_PORT),
        "-m", LLAMA_MODEL_PATH,
        "-t", str(LLAMA_THREADS),
        "-c", str(LLAMA_CTX),
        "--no-webui",
    ]

    # Ensure shared libs are found (fixes libmtmd.so.0 / local .so loading)
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = f"{LLAMA_BIN_DIR}:{env.get('LD_LIBRARY_PATH', '')}".rstrip(":")

    # Log to file so server doesn't block the terminal
    try:
        os.makedirs(os.path.dirname(LLAMA_SERVER_LOG), exist_ok=True)
    except Exception:
        pass

    log_f = open(LLAMA_SERVER_LOG, "ab", buffering=0)

    try:
        _llama_proc = subprocess.Popen(
            cmd,
            stdout=log_f,
            stderr=log_f,
            start_new_session=True,  # IMPORTANT: enables killpg() cleanup
            env=env,
        )
    except FileNotFoundError:
        print(f"\nERROR: llama-server not found at: {LLAMA_SERVER_BIN}\n")
        print("Set AI_AGENT_LLAMA_SERVER_BIN to the correct path.\n")
        raise

    _started_llama_here = True

    # Wait until ready (up to ~30s)
    deadline = time.time() + 30
    while time.time() < deadline:
        if llama_server_is_up():
            return
        if _llama_proc.poll() is not None:
            print(f"\nERROR: llama-server exited early. Check:\n  {LLAMA_SERVER_LOG}\n")
            raise RuntimeError("llama-server failed to start")
        time.sleep(0.25)

    print(f"\nERROR: llama-server did not become ready. Check:\n  {LLAMA_SERVER_LOG}\n")
    raise TimeoutError("llama-server startup timeout")


def stop_llama_server() -> None:
    """
    Only stop the server if we started it in this run.

    Hardened:
      - because we use start_new_session=True, llama-server is leader of its own
        process group/session. We terminate the *group* to avoid orphaning.
    """
    global _llama_proc, _started_llama_here

    if not _started_llama_here or _llama_proc is None:
        return

    try:
        if _llama_proc.poll() is not None:
            return

        try:
            os.killpg(_llama_proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            return

        try:
            _llama_proc.wait(timeout=5)
        except Exception:
            try:
                os.killpg(_llama_proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    finally:
        _llama_proc = None
        _started_llama_here = False


atexit.register(stop_llama_server)


def _signal_handler(signum, frame):
    # Ensure we don't leave llama-server running on Ctrl+C / SIGTERM
    stop_llama_server()
    raise KeyboardInterrupt


signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)

# -----------------------------
# Spinner with total timer
# -----------------------------
stop_spinner = False
start_time = None


def spinner(msg="AI is analyzing"):
    symbols = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    i = 0
    while not stop_spinner:
        elapsed = int(time.time() - start_time)
        minutes = elapsed // 60
        seconds = elapsed % 60
        sys.stdout.write(
            f"\r{msg} {symbols[i % len(symbols)]} "
            f"[total {minutes:02d}:{seconds:02d}]"
        )
        sys.stdout.flush()
        i += 1
        time.sleep(0.25)
    sys.stdout.write("\n")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _utc_now_z() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _try_git_commit() -> str | None:
    try:
        p = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=HERE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=True,
        )
        sha = p.stdout.strip()
        return sha if sha else None
    except Exception:
        return None


def _write_metadata_bundle(artifact: RunArtifact) -> None:
    # Determine run mode
    dry_run = os.environ.get("AI_AGENT_DRY_RUN", "1").strip() not in ("0", "false", "False")
    mode = "DRY_RUN" if dry_run else "LIVE"

    # Determine target binding (LOCAL vs SSH)
    target = os.environ.get("TARGET", "").strip()
    hostkey = os.environ.get("TARGET_HOSTKEY_SHA256", "").strip()

    if target:
        t_type = "SSH"
        host = target
        user = os.environ.get("TARGET_USER", "").strip() or os.environ.get("USER", "").strip() or "unknown"
        port = int(os.environ.get("TARGET_PORT", "22"))
        label = os.environ.get("TARGET_LABEL", "").strip() or target
        target_obj = {
            "type": t_type,
            "label": label,
            "host": host,
            "user": user,
            "port": port,
            "hostkey_sha256": hostkey or "SHA256:UNKNOWN",
        }
    else:
        t_type = "LOCAL"
        label = os.environ.get("TARGET_LABEL", "").strip() or socket.gethostname()
        target_obj = {
            "type": t_type,
            "label": label,
        }

    # Registry hash (best-effort)
    registry_path = Path("capabilities") / "capability_registry.json"
    if not registry_path.exists():
        registry_path = Path("capabilities") / "capability_registry.v2.json"
    if not registry_path.exists():
        # last resort, keep path but mark zero hash
        registry_sha = "0" * 64
        registry_path_str = str(registry_path)
    else:
        registry_sha = _sha256_file(registry_path)
        registry_path_str = str(registry_path)

    # Policy hash (best-effort)
    policy_path = Path("approval_policy.json")
    if not policy_path.exists():
        policy_path = Path("policies") / "approval_policy.json"
    policy_sha = _sha256_file(policy_path) if policy_path.exists() else ("0" * 64)

    engine = {
        "name": "ai-agent",
        "version": os.environ.get("AI_AGENT_VERSION", "dev"),
    }
    commit = _try_git_commit()
    if commit:
        engine["git_commit"] = commit

    metadata = {
        "schema_version": "1.0",
        "run_id": os.environ.get("AIAGENT_RUN_ID", artifact.run_dir.name),
        "created_utc": _utc_now_z(),
        "mode": mode,
        "engine": engine,
        "registry": {"path": registry_path_str, "sha256": registry_sha},
        "policy": {"sha256": policy_sha, "name": "approval_policy.json"},
        "target": target_obj,
    }

    artifact.write_json("metadata.json", metadata)


def _run_analyze_with_spinner() -> None:
    """
    Runs analyze.py with the spinner, and guarantees:
      - spinner is stopped
      - llama-server is stopped immediately after analysis
    (prevents lag while waiting for approvals)
    """
    global stop_spinner, start_time

    print("\n=== STEP 2: Starting local model (if needed) ===\n")
    start_llama_server()

    print("\n=== STEP 3: Analyzing diagnostics ===\n")
    stop_spinner = False
    start_time = time.time()
    t = threading.Thread(target=spinner, daemon=True)
    t.start()

    try:
        subprocess.run([sys.executable, "analyze.py"], check=True)
    finally:
        # Always stop spinner + stop llama-server right after analysis
        stop_spinner = True
        try:
            t.join(timeout=5)
        except Exception:
            pass
        stop_llama_server()


def main() -> None:
    # Initialize run identity + outputs early so all subprocesses inherit it.
    logger = RunLogger()
    transcript = ExecutionTranscript()

    # Bind artifact folder to schemas (schemas-first route)
    run_dir = Path(os.environ.get("AIAGENT_RUN_DIR", "data/runs") ) / os.environ.get("AIAGENT_RUN_ID", "run")
    # If logger created it, these env vars will exist; otherwise, transcript set them.
    run_dir = Path(os.environ.get("AIAGENT_RUN_DIR", str(run_dir)))
    artifact = RunArtifact(run_dir)

    # Write metadata.json now (plan/approvals come later when wired in)
    try:
        _write_metadata_bundle(artifact)
    except RunArtifactError as e:
        # Fail closed: if schemas are installed and we don't comply, stop immediately.
        print(f"\nFATAL: run metadata validation failed:\n{e}\n")
        raise

    logger.emit("SESSION_OPEN", {"run_dir": str(run_dir)})

    # -----------------------------
    # STEP 1: Collect diagnostics
    # -----------------------------
    print("\n=== STEP 1: Collecting diagnostics ===\n")
    subprocess.run([sys.executable, "collect_diagnostics.py"], check=True)

    # -----------------------------
    # STEP 2/3: Ensure model server + analyze (with guaranteed shutdown)
    # -----------------------------
    _run_analyze_with_spinner()

    # -----------------------------
    # STEP 4: Load fixes / capabilities
    # -----------------------------
    fixes: list[str] = []
    try:
        with open("suggested_fixes.txt") as f:
            fixes = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print("\nNo suggested fixes file found. Exiting.\n")
        logger.emit("ERROR", {"message": "suggested_fixes.txt not found"})
        sys.exit(1)

    if not fixes:
        print("\nNo fixes suggested. Exiting.\n")
        logger.emit("RUN_END", {"reason": "no_fixes"})
        sys.exit(0)

    print("\n=== STEP 4: Approval Required ===\n")
    for i, fix in enumerate(fixes, start=1):
        print(f"{i}. {fix}")

    # -----------------------------
    # STEP 5: Approval loop (numbers only)
    # -----------------------------
    while True:
        choice = input("\nEnter fix number (or 'q' to quit): ").strip()

        if choice.lower() == "q":
            print("Exiting without changes.")
            logger.emit("RUN_END", {"reason": "user_quit"})
            break

        if not choice.isdigit():
            print("Please enter a number from the list, or 'q' to quit.")
            continue

        idx = int(choice) - 1
        if idx < 0 or idx >= len(fixes):
            print("Invalid selection.")
            continue

        fix_name = fixes[idx]

        confirm = input(f"\nExecute capability?\n{fix_name}\n[y/N]: ").strip().lower()
        if confirm == "y":
            dry_run = os.environ.get("AI_AGENT_DRY_RUN", "1").strip() not in ("0", "false", "False")
            allow_sudo = os.environ.get("AI_AGENT_ALLOW_SUDO", "0").strip() in ("1", "true", "True")

            mode = "DRY-RUN" if dry_run else "LIVE"
            sudo_str = "ALLOWED" if allow_sudo else "BLOCKED"
            target = os.environ.get("TARGET", "").strip() or "local"
            print(f"\n[agent] mode={mode} target={target} sudo={sudo_str}\n")

            logger.emit("CAPABILITY_START", {"capability_id": fix_name, "dry_run": dry_run, "allow_sudo": allow_sudo})
            try:
                run_fix(fix_name, dry_run=dry_run, allow_sudo=allow_sudo)
                logger.emit("CAPABILITY_END", {"capability_id": fix_name, "status": "ok"})
            except Exception as e:
                logger.emit("ERROR", {"message": str(e), "capability_id": fix_name})
                raise
        else:
            print("Skipped.")
            logger.emit("CAPABILITY_END", {"capability_id": fix_name, "status": "skipped"})

    logger.close()


if __name__ == "__main__":
    main()
