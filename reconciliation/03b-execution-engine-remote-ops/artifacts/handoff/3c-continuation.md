Perfect idea. Here is a clean handoff summary you can paste into the top of the new chat and title it:

## **3c. Execution Engine & Remote Ops – Continuation Context**

### What Is Already Working

**Architecture**
- Deterministic execution pipeline:  
  collect → analyze → approve → plan → execute → audit → hash seal
- Capability registry (JSON + schema) in place (v2 renamed back to canonical).
- Capability resolver + policy gate.
- Argv-only execution (no shell, no TTY).
- Human approval + per-step approval.
- Sudo gating.
- Dry-run vs live mode.
- Remote support framework (SSH, host key pin design present, not fully re-tested yet).

**Audit & Forensics Layer**
- Run directory structure:
  ```
  data/runs/<RUN_ID>/
    metadata.json
    plan.json        (authorized, approval-sealed execution plan)
    approvals.json  (step + capability approvals)
    events.jsonl    (machine audit trail)
    transcript.log  (human-readable audit trail)
    hashes.json     (root hash sealing all artifacts)
  ```
- `RunArtifact` system implemented (schema-validated, hash-sealed).
- Transcript system implemented (now supports `.write()` and structured rendering).
- Execution logger producing structured events.
- Safety layer now supports argv (not string-only).
- Step hashing and approval binding implemented.

**Local LLM Integration**
- llama.cpp server auto-start / auto-stop.
- Context, threads, timeout tuning added.
- Timeout bug fixed in `analyze.py`.
- Analysis step now completes and produces capability suggestions reliably.

### What Broke During Integration (and Why)

Because the project directory was moved off the Steam Deck, the Deck was re-imaged, then the directory moved back:

- The llama.cpp binary likely lost:
  - executable bit, or
  - shared library compatibility, or
  - needs full rebuild.
- This caused:
  - `llama-server exited early`
  - connection refused on port 8080
  - agent correctly failing closed.

This is now a **system rebuild issue**, not an architecture issue.

### Current Blocker

`llama-server` no longer starts reliably after OS reimage.

Root causes likely:
- Missing execute bit on `vendor/llama.cpp/build/bin/llama-server`
- Missing shared libraries
- Binary built for pre-reimage environment
- Prompt cache OOM on Deck (needs `--cache-ram 0`)
- Model path mismatch

### What Needs To Be Done Next (First in New Chat)

1. **Rebuild llama.cpp cleanly on the Deck**
   ```
   cd vendor/llama.cpp
   rm -rf build
   cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
   cmake --build build -j
   ```

2. **Verify server manually**
   ```
   ./vendor/llama.cpp/build/bin/llama-server --version
   ```

3. **Run with safe memory settings**
   ```
   ./vendor/llama.cpp/build/bin/llama-server \
     --host 127.0.0.1 --port 8080 \
     -m ../ai-models/mistral-7b-instruct-v0.2.Q4_K_M.gguf \
     -t 4 -c 1024 --no-webui --cache-ram 0
   ```

4. **Once stable, bake `--cache-ram 0` into agent.py startup.**

5. **Then re-run:**
   ```
   source .venv/bin/activate
   python agent.py
   ```

6. **Validate full run artifact generation:**
   - plan.json
   - approvals.json
   - events.jsonl
   - transcript.log
   - hashes.json

### Architectural State

Execution Engine & Remote Ops is now:

- Deterministic
- Approval-sealed
- Evidence-bound
- Hash-anchored
- Replay-ready
- Remote-capable (transport layer pending re-validation)
- Forensic-grade

The only thing left is **infrastructure stabilization**, not design.

---

When you open the new chat, paste this as the first message and title it:

**“3c. Execution Engine & Remote Ops”**

We will resume at:
> Rebuilding and stabilizing llama.cpp on the re-imaged Steam Deck, then finalizing deterministic replay and remote trust boundary enforcement.