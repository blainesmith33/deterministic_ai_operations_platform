# Project: AI Computer Diagnostician (Local-First)

## Goal
Build a repeatable, automated, **trustworthy** AI-driven diagnostic + repair agent that:
- Collects deep system diagnostics (local or over SSH)
- Uses a **local LLM** (llama.cpp + Mistral 7B) to analyze issues
- Produces **capability IDs** (not raw shell commands)
- Requires explicit **human approval** before any execution
- Executes deterministically (dry-run default; sudo policy gate)
- Produces auditable logs/transcripts suitable for professional use
- Is extensible later with RAG + LoRA

## Key Principles (Non-Negotiable)
- **No arbitrary command execution from LLM output**
- LLM suggests **capabilities**, not shell
- Commands are predefined, OS-resolved, and safety-checked
- Default is **SKIP** and **DRY-RUN**
- **Sudo is blocked unless explicitly allowed**
- LLM runs **only when invoked**; no always-on daemon

## Current Working Architecture (as of 2026-01-18)
### Orchestrator
- `ai-agent/agent.py`
  - Runs diagnostics collection
  - Starts `llama-server` on-demand
  - Runs analysis
  - Presents numbered capability list
  - Requires user confirmation + per-capability approval
  - Supports mode via env:
    - `AI_AGENT_DRY_RUN=0` => live execution
    - `AI_AGENT_ALLOW_SUDO=1` => allow sudo options

### Diagnostics Collection
- `ai-agent/collect_diagnostics.py`
  - Supports remote target via: `TARGET=user@host`
  - Writes diagnostics to `xps_diagnostics.txt` (currently)

### Analysis (Local LLM)
- `ai-agent/analyze.py`
  - Uses local llama.cpp server (OpenAI-compatible endpoint)
  - Outputs `suggested_fixes.txt` as a list of capability IDs

### Capability System
- `ai-agent/capabilities/*`
  - Registry of allowed capabilities
  - OS-specific command mapping + resolver

### Execution Engine
- `ai-agent/fixes.py`
  - Executes capabilities after approval
  - Safety check before execution
  - Supports remote execution when `TARGET` is set (SSH)
  - Logs via `execution/logger.py` and `execution/transcript.py`

### llama.cpp Runtime
- Vendored at: `ai-agent/vendor/llama.cpp`
- Built binaries at: `ai-agent/vendor/llama.cpp/build/bin`
- Shared libs require `LD_LIBRARY_PATH` pointing to that bin dir
- Mistral model stored at:
  - `/home/deck/ai-computer-diagnostician/ai-models/mistral-7b-instruct-v0.2.Q4_K_M.gguf`

## Operational Usage
### Local run (Steam Deck)
```bash
cd ai-agent
python3 agent.py