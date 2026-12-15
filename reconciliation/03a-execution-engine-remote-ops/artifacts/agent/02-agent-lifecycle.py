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

from fixes import run_fix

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
        sys.exit(1)

    if not fixes:
        print("\nNo fixes suggested. Exiting.\n")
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

            run_fix(fix_name, dry_run=dry_run, allow_sudo=allow_sudo)
        else:
            print("Skipped.")


if __name__ == "__main__":
    main()