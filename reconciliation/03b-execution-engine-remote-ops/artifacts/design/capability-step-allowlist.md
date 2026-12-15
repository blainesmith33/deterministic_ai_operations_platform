Good. Then we proceed to **Step 2** exactly as scoped:

> **Capability-Step Allowlist Binding (No Freeform Commands)**  
> “Capability IDs are the only executable authority.”

This is where the system becomes *provably non-promptable* into running anything outside its declared capabilities.

---

## Step 2 — Capability-Step Allowlist Binding  
### Goal

Eliminate *all* remaining degrees of freedom between:

LLM output → command execution

So that:

- The LLM can never invent a command
- The LLM can never modify argv
- The LLM can never sneak flags
- The LLM can never chain steps
- The LLM can never escape capability boundaries

Only this is allowed:

```
LLM: propose capability_id + parameters
Resolver: expand to pre-registered StepSpecs
Executor: run exactly those StepSpecs
```

No string commands anywhere in the LLM → executor path.

---

## 1. Capability Schema Upgrade (Authoritative Contract)

Each capability step must declare an **exact command template** with **parameter slots** and **allowlists**.

Example (conceptual):

```json
{
  "capability_id": "BATTERY_STATUS",
  "risk": "green",
  "steps": [
    {
      "step_id": "upower_dump",
      "argv_template": ["upower", "-d"],
      "parameters": {},
      "sudo_policy": "none",
      "io_policy": "read_only",
      "timeout_sec": 15
    },
    {
      "step_id": "acpi_verbose",
      "argv_template": ["acpi", "-V"],
      "parameters": {},
      "sudo_policy": "none",
      "io_policy": "read_only",
      "timeout_sec": 10
    }
  ]
}
```

A more complex one with parameters:

```json
{
  "capability_id": "SYSTEMD_RESTART_SERVICE",
  "risk": "red",
  "steps": [
    {
      "step_id": "restart_service",
      "argv_template": ["systemctl", "restart", "{service_name}"],
      "parameters": {
        "service_name": {
          "type": "string",
          "regex": "^[a-zA-Z0-9_.@-]+$",
          "allowlist": ["NetworkManager", "docker", "sshd"]
        }
      },
      "sudo_policy": "sudo-with-approval",
      "io_policy": "no-exfil",
      "timeout_sec": 30
    }
  ]
}
```

---

## 2. Resolver Hard Rule

The resolver must:

1. Load capability by ID
2. Validate requested parameters against:
   - type
   - regex
   - allowlist
3. Perform **pure substitution**
4. Produce **final argv**
5. Compute **StepHash**
6. Emit **StepSpec**

The LLM never sees or constructs argv.

---

## 3. StepSpec Becomes Immutable Authority

After resolution, a StepSpec is frozen:

```python
StepSpec(
  capability_id="SYSTEMD_RESTART_SERVICE",
  step_id="restart_service",
  argv=["systemctl", "restart", "NetworkManager"],
  sudo_policy=...,
  io_policy=...,
  timeout_sec=30,
  risk="red",
  target_binding=...,
  policy_hash=...
)
```

Only this object may cross into execution.

No strings. No shell. No dynamic composition.

---

## 4. Approval Binding

Approval is bound to:

```
hash(
  capability_id,
  step_id,
  argv,
  sudo_policy,
  io_policy,
  target_hostkey,
  policy_hash,
  resolver_version
)
```

So if **any** of the following change, approval becomes invalid:

- Command
- Flag
- Parameter
- Target
- Privilege
- Policy
- Capability definition
- Resolver logic

This prevents:

- Time-of-check / time-of-use drift
- Schema downgrade attacks
- Silent capability mutation

---

## 5. Execution Gate

Executor enforces:

```
if step.hash not in approval_store:
    deny("Unapproved step")

if step.argv not exactly match approved hash:
    deny("Hash mismatch")

if step.capability_id not in registry:
    deny("Unknown capability")

if step not in capability.steps:
    deny("Step not part of capability")

run(step.argv)  # via RemoteSession or LocalSession
```

There is no code path where raw argv can be injected.

---

## 6. LLM Contract Change

The LLM output schema becomes:

```json
{
  "proposed_actions": [
    {
      "capability_id": "SYSTEMD_RESTART_SERVICE",
      "parameters": {
        "service_name": "NetworkManager"
      },
      "justification_evidence_ids": ["EVID-0042", "EVID-0091"]
    }
  ]
}
```

Not:

```
run "systemctl restart NetworkManager"
```

Never again.

---

## 7. Why This Is the Critical Lock

After Step 2 is complete:

- Prompt injection cannot create new commands
- Hallucinated flags cannot be executed
- Even a malicious LLM cannot escape the registry
- Every executable byte is pre-declared, pre-audited, pre-approved
- Capability review becomes a *code review problem*, not an AI problem

This is the point where your system becomes:

> A **formally constrained execution engine**  
> with an LLM as a planner, not an actor.

---

## 8. Exact Engineering Tasks for Step 2

In order:

1. Extend `capability_registry.schema.json` to support:
   - argv_template
   - parameter specs
   - sudo_policy object
   - io_policy object
2. Update resolver to:
   - expand templates
   - validate parameters
   - compute StepHash
3. Remove any remaining path where:
   - LLM outputs commands
   - Freeform argv is accepted
4. Bind approval to StepHash only
5. Update executor to only accept StepSpec, never raw argv
6. Add test:
   - LLM proposes invalid flag → resolver rejects
   - LLM proposes unknown parameter → reject
   - LLM proposes unknown capability → reject
   - LLM proposes valid capability → approved → runs

---

This step is what turns your architecture from:

> “AI with guardrails”

into:

> **“Capability-sealed deterministic execution fabric.”**

When you’re ready, the next move can be either:

- **Schema-first**: I write the exact `capability_registry.schema.json` v2 with step allowlists and parameter constraints, or  
- **Code-first**: I write the resolver logic that expands and hashes StepSpecs from that schema.

Say which you want, and we proceed.