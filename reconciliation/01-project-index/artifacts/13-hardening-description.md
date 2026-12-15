### What’s “hardened” in your codebase (and why it matters)

From what you’ve described (and what shows up in your tree), your security posture isn’t “LLM safety by prompt.” It’s **systems safety by architecture**. The hardening lives in the *interfaces* between components.

#### 1) Separation of authority (the core hardening move)
- **LLM is non-authoritative**: it can *reason* and *propose*, but it cannot act directly.
- **Capability registry is authoritative**: the only executable actions are those you explicitly predefine.
- **Execution engine is non-creative**: it executes a resolved plan deterministically, not “whatever seems right.”
- **Human is the final control point**: nothing runs without approval.

This is the single biggest safety guarantee: **open-ended reasoning, closed-ended actions**.

---

#### 2) Capability allowlisting (closed-world execution)
Instead of letting the model output commands, you force it into a **finite set of capability IDs**.

Hardening properties:
- Unknown capability IDs are rejectable by design.
- Every capability can carry **metadata** (risk, sudo, remote-safe, destructive, etc.).
- Every capability can be mapped to **OS-specific** implementations via the resolver layer.

This prevents command injection and hallucinated actuation. The LLM can’t “invent” new powers.

---

#### 3) Default-safe operational modes
You’ve stated (and your architecture supports):
- Default mode is **DRY-RUN**
- Default decision is **SKIP**
- **Sudo is opt-in** and explicitly gated (`AI_AGENT_ALLOW_SUDO=1`)

Those defaults are a form of hardening because they protect against:
- operator fatigue (“oops I ran it live”)
- accidental privilege escalation
- “first-run surprises” on unknown machines

---

#### 4) Risk-tiered, high-friction approvals (human factors hardening)
Your green/yellow/red approval ritual is security-relevant:

- 🟢 Green: “press enter” (low-friction)
- 🟡 Yellow: “type the number” (forces attention)
- 🔴 Red: type **AUTHORIZE** (linguistic commitment; prevents muscle memory)

That’s **intent confirmation** and **mistake-proofing**. It’s the same class of control used in safety-critical environments.

---

#### 5) Safety filter before execution (policy enforcement point)
Your `execution/safety.py` + capability resolver implies a “policy gate” that can enforce things like:
- disallow dangerous primitives (e.g., disk wipes, recursive deletes) unless explicitly allowed
- block or require additional approval for red-tier actions
- require sudo gating / refuse if sudo not enabled
- remote constraints (remote_safe required, etc.)

This is essentially a **Policy Enforcement Point (PEP)**: the last line that refuses to act.

---

#### 6) Determinism & auditability (forensics-grade hardening)
You’re already producing:
- structured **JSONL event logs**
- human-readable transcripts/logs
- captured decisions: what was proposed, approved, executed, and what happened

This is the difference between “a tool” and “a professionally trustworthy system”:
- you can replay what occurred
- you can attribute actions to approvals
- you can hand logs to a client / colleague and defend the outcome

If you later add hash-chaining or signing, this becomes tamper-evident.

---

#### 7) Local-first reasoning (reduces attack surface)
Running inference locally (llama.cpp + local model) hardens against:
- network dependency failures
- cloud exfiltration risks
- API compromise / policy drift outside your control

Local-first doesn’t solve every security problem, but it’s a meaningful reduction of external trust dependencies.

---

### What architecture is this most similar to?

Your system is basically: **an interpreter + a safety-rated controller + an auditable actuator**. That pattern shows up in a few mature domains:

#### A) Safety-critical control systems (industrial / avionics / medical)
- Separation of “advisory” vs “actuation”
- High-friction confirmations for hazardous operations
- Deterministic execution pathways
- Audit trails and post-mortem support

Your green/yellow/red approvals and “no autonomy without consent” are very much in this family.

#### B) Capability-based security & least-privilege systems
- The model can only “do” what it has explicit capabilities for
- Similar in spirit to:
  - OS permission models (mobile permissions, sandboxed apps)
  - MAC systems (policy gates like SELinux/AppArmor concepts, though your implementation is app-level)

#### C) Modern infrastructure automation tools — *with your extra safety layer*
Closest analogs in practice:
- “Playbook-based” automation (predefined actions) + “check mode” (dry-run)
- but you add:
  - explicit human approvals
  - risk-tier friction
  - strict non-authoritative reasoning layer

So: automation tooling patterns, but hardened for human-in-the-loop safety.

#### D) “Policy-as-code” systems (admission controllers / guards)
You’ve got the same core idea:
- proposals come in (LLM suggestions)
- policy evaluates (capability + safety rules)
- only compliant actions can proceed
- logs are authoritative

That’s exactly how high-trust policy enforcement is done in other ecosystems.

---

### One sentence comparison you can use
What you’re building is closest to **a safety-critical controller**: a system where an intelligent advisory component can propose actions, but only a tightly governed, deterministic, auditable execution layer—under explicit human authority—can perform them.

If you want, I can turn this into a short “security posture” section you can drop into `PROJECT_CHARTER.md`, with headings like **Threat Model**, **Trust Boundaries**, **Guarantees**, and **Non-Goals**.