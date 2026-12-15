Yep — and this is *great news*: your current registry + schema already contains most of the safety intent we wanted (risk tiers, approval classes, remote safety flags, preconditions, expected exit codes, evidence outputs). fileciteturn1file0 fileciteturn1file1

What you **don’t** have yet is the *structural “sealed execution” guarantee* (Step 2): “no shell, argv-only, parameter constraints are machine-enforced, sudo is an object, IO policy is explicit.”

Below is the straight, concrete diff between **what you have** and **what Step 2 needs**, using your actual files.

---

## What you already have that’s solid

### Capability-level governance is strong
Each capability declares:
- `risk_tier`, `approval_class`, `remote_safe`, `destructive`, `reversible`, `legal_to_propose` fileciteturn1file0
- preconditions + verification hooks (even if currently strings) fileciteturn1file0

### Step-level observability is strong
Each step declares:
- timeout, expected exit codes
- artifacts to store
- evidence outputs fileciteturn1file0

### Schema already enforces some important invariants
- Red implies `remote_safe: false` and approval class must be explicit/dual control fileciteturn1file1
- If `needs_sudo: true`, schema requires `cmd` begins with `sudo ` fileciteturn1file1

So the “policy surface” is already there.

---

## What’s missing for Step 2 (and why it matters)

### 1) `cmd` is a free-form string (this is the big one)
Your steps use `"cmd": "..."` as a single string. fileciteturn1file1  
That allows shell constructs to slip in, and it makes hashing/normalization harder.

You currently *do* use shell explicitly in at least two places:

- `sh -lc 'free -h; echo; lscpu'` fileciteturn1file0  
- `sh -lc '! findmnt -rn -S {{blockdev}} ...'` fileciteturn1file0

This violates the “no shell” non-negotiable.

### 2) Parameter handling is implied, not enforced by schema
You use `{{service_name}}`, `{{package_name}}`, `{{blockdev}}` inside strings. fileciteturn1file0  
But the schema has **no `parameters` object**, so the only “constraint” is a human-readable precondition string like:

- `param.service_name matches ...` fileciteturn1file0

That means an attacker (or a bug) could pass `service_name="sshd.service; rm -rf /"` and unless your resolver does hard validation, you’re relying on best effort.

### 3) Sudo is implied by string prefix, not a policy object
Right now:
- capability has `requires_sudo` boolean fileciteturn1file1
- step has `needs_sudo` boolean fileciteturn1file1
- schema requires `cmd` begins with `sudo ` when `needs_sudo=true` fileciteturn1file1

But Step 2 wants a **sudo policy object** (mode, escalation class, constraints). This is required for your future “remote sudo semantics & escalation policy” step.

### 4) No explicit IO / exfiltration policy in the registry
Your registry doesn’t declare “this step may read these paths / may write only to artifact dir / network denied by default”.

That’s fine for v1, but Step 2 explicitly calls for “deny paths, no exfil, no shells” in an enforceable way (not just a global policy file).

---

## Minimal migration plan (upgrade without rewriting your whole system)

This is the “keep everything working, tighten the execution contract” path.

### A) Schema vNext (compatible strategy)
Add new fields but keep old ones temporarily:

**Step:**
- add `argv` (array of strings)
- allow either `cmd` **or** `argv` during migration
- ban `sh -lc` entirely (or require explicit “shell capability” that is disabled)

**Capability:**
- add `parameters` definitions (regex/allowlist/min/max)
- add `sudo_policy` object (even if derived from existing booleans at first)
- add `io_policy` object (even if defaults come from policy_gate initially)

### B) Registry vNext rewrite (mechanical, predictable)
Convert each `cmd` into argv:

Examples from your file:

#### SYSTEM_INFO_COLLECT
- `"uname -a"` → `["uname","-a"]` fileciteturn1file0  
- `"cat /etc/os-release"` → `["cat","/etc/os-release"]` fileciteturn1file0  
- `"lsblk -a -o ..."` → `["lsblk","-a","-o","NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL,SERIAL"]` fileciteturn1file0  
- Replace `"sh -lc 'free -h; echo; lscpu'"` with **two steps**:
  - `["free","-h"]`
  - `["lscpu"]`
  (and keep the same evidence IDs, or split evidence IDs—your call)

#### SERVICE_RESTART_SYSTEMD
- `"sudo systemctl restart {{service_name}}"` → `["systemctl","restart","{{service_name}}"]` + sudo_policy fileciteturn1file0

#### FILESYSTEM_REPAIR_FSCK
- Replace the `sh -lc '! findmnt ...'` check with argv-only checks, e.g.
  - `["findmnt","-rn","-S","{{blockdev}}"]` plus logic “exit code must be nonzero” (you already model expected_exit_codes, so we can encode this) fileciteturn1file0

### C) Resolver changes (small but essential)
- If a step has `argv`, execution uses argv only
- Parameter substitution happens only in argv items
- Parameters validated against schema-defined constraints (not precondition strings)
- Step hash computed from:
  - capability_id, step_id, argv, sudo policy, io policy, timeout, expected exit codes, target binding, policy hash

---

## The immediate next thing we should do (no guessing)

You’ve given me the registry and schema. Next, we need to look at **your actual resolver/executor behavior**, because Step 2 depends on where substitution + validation really happens.

From your tree you have:
- `ai-agent/capabilities/resolver.py`
- `ai-agent/execution/policy_gate.py`
- `ai-agent/execution/approval.py` fileciteturn0file0

Upload **just** these two next (in either order):

1) `ai-agent/capabilities/resolver.py`  
2) `ai-agent/execution/policy_gate.py`

Once I see those, I can tell you precisely:
- whether you already validate `{{param}}` safely
- where to insert argv enforcement
- how to implement the migration without breaking your current CLI / logs

And then I’ll generate **drop-in patched schema + a migrated registry** that matches your existing architecture instead of inventing a new one.