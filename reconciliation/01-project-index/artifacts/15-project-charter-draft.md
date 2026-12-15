Based on everything you’ve defined across this and prior threads, here is the consolidated **Project Charter** for your AI Computer Diagnostician, written in formal, lockable form.

---

# AI Computer Diagnostician — Project Charter

## 1. Mission

To build a **local-first, safety-bounded, professionally trustworthy AI diagnostic and repair system** that can analyze real computer systems, propose evidence-backed remediation actions, and execute only what a human explicitly authorizes — with full auditability.

This system exists to function as an **AI systems engineer in a box**, not a chatbot.

---

## 2. Core Objective

Create a deterministic, capability-bounded diagnostic platform that:

- Collects deep hardware and OS diagnostics (local and remote via secure channels)
- Uses a local LLM for structured reasoning
- Produces concrete, verifiable action proposals
- Executes only pre-audited capabilities
- Requires explicit human approval for every action
- Generates forensic-grade transcripts

---

## 3. Non-Negotiable Principles

### 3.1 Separation of Roles

- **LLM = Reasoning only**
- **Capability system = Authority**
- **Human = Final consent**
- **Execution engine = Deterministic actuation**

The LLM has zero direct execution power.

---

### 3.2 Safety by Architecture (Not Prompt)

- The LLM never emits shell commands.
- It selects from predefined capability IDs.
- All commands are:
  - Predefined
  - OS-resolved
  - Safety-checked
- Unknown capabilities are rejected.
- Default state is:
  - DRY-RUN
  - SKIP
  - NO SUDO

---

### 3.3 Explicit Human Authorization

Every capability requires approval.

Risk tiers:

- 🟢 Green — Informational / reversible
- 🟡 Yellow — State-changing / moderate risk
- 🔴 Red — Potentially destructive / irreversible

Approval friction scales with risk:

- Green: press Enter
- Yellow: type capability number
- Red: type `"AUTHORIZE"`

Future red-tier operations may require multi-approver enforcement.

---

### 3.4 Deterministic Execution

- Execution engine is non-creative.
- Only predefined command plans may execute.
- Dry-run behavior must be truthful.
- Privileged actions require explicit enablement.
- All outcomes are logged.

---

### 3.5 Auditability

Every run must produce:

- Timestamped transcript
- Evidence snapshot
- LLM reasoning output
- Capability proposals
- Approval decisions
- Commands executed (or simulated)
- Outcomes and errors

Logs must be suitable for:

- Professional repair documentation
- Warranty/RMA cases
- Post-mortem analysis
- Liability defense

---

### 3.6 Local-First Intelligence

- LLM inference runs locally.
- No cloud dependency for reasoning.
- System must operate offline.
- Remote systems are treated as patients, not puppets.

---

## 4. Target Scope

### Platforms
- All Linux
- SteamOS
- Windows
- Future: mobile platforms

### Modes
- Local diagnostics
- Secure remote diagnostics via SSH
- Future: hosted subscription service

---

## 5. Security Model

- Capability allowlisting (closed-world execution)
- Policy enforcement layer before actuation
- Risk-tiered human approval
- Default dry-run
- Sudo opt-in only
- No arbitrary command execution from LLM output
- Remote operations constrained by explicit trust model

---

## 6. System Boundaries (What This Is NOT)

- Not a general chatbot
- Not an autonomous repair bot
- Not an unsupervised sysadmin
- Not a cloud-dependent SaaS AI
- Not a black box

---

## 7. Long-Term Vision

Evolve into a professional-grade diagnostic platform capable of:

- Hardware failure classification
- Filesystem corruption analysis
- Thermal and power pathology diagnosis
- Software supply chain risk detection
- Retrieval-augmented reasoning over vendor manuals
- LoRA-specialized hardware forensics models
- Secure subscription-based remote diagnostics

All while preserving:

- Human authority
- Deterministic execution
- Architectural safety
- Legal defensibility

---

## 8. One-Sentence Definition

The AI Computer Diagnostician is a safety-bounded, local-first AI systems engineer that can observe, reason, recommend, and execute — but never without explicit human authority and full accountability.

---

If you'd like, I can now:

- Convert this into a hardened `PROJECT_CHARTER.md` ready for your repo,  
- Or refine it into a shorter investor-facing version,  
- Or produce a technical-spec version written like a safety-critical systems document.