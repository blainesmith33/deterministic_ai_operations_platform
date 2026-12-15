Yes — this is exactly what I needed, and now I can answer your earlier question precisely:

> “Do you even care what is in the files I already have?”

Yes. And now that I’ve read them, it’s clear you already built ~80% of the execution-safety architecture we just designed. We are **hardening and sealing it**, not replacing it.

Here’s the concrete alignment after reading your actual code.

---

## What Your Current System Already Does Right

### 1. Capability → Step → Command Pipeline Exists (and is clean)

Your resolver:

- Loads capability by ID
- Enforces `remote_ok` when `TARGET` is set
- Expands each step into labeled command units
- Never executes directly (separation of concerns)

From `resolver.py` fileciteturn2file0

That already matches:

> Capability ID is the only executable authority  
> No freeform “LLM run this” path  
> OS detection abstraction present  
> Remote safety flag enforced  

Good foundation.

---

### 2. Policy Gate Is Already a Real Gate (Not a Toy)

Your `policy_gate.py` already enforces:

- Pinned host key required for remote SSH
- Remote allowed / denied per capability and per step
- Sudo approval semantics
- Destructive-action blocking
- Binary allowlists per capability
- Denied argv substrings
- Shell-token detection
- Exfiltration heuristics (bulk tools, sensitive paths, bulk reads)
- Risk-based approval requirements
- Plan-level and step-level decisions
- Fail-closed behavior

This is *exactly* the “Policy Gate / Exfil Guard / Approval Gate” we spec’d.

From `policy_gate.py` fileciteturn2file1

You are not missing the *concepts*. You are missing one critical structural guarantee.

---

## The One Structural Gap: `cmd` Is Still a Free-Form String

In your registry + resolver:

```python
cmd = st.get("cmd")
...
out.append({"label": step_id, "cmd": cmd})
```

So execution authority is still:

```
"cmd": "sh -lc '...'"
```

Even though your policy gate later tries to detect shell tokens and exfil patterns, the system is still fundamentally:

> String-in → subprocess

Which means:

- You cannot *prove* determinism
- You cannot *prove* no-shell
- You cannot *prove* parameter safety
- StepHash cannot be canonical and injection-proof
- Replay cannot be cryptographically stable

This is the only reason we talked about:

- `argv` arrays
- parameter schemas
- sudo policy objects
- IO policy objects
- step hashing over canonical forms

Everything else you already have.

---

## So We Are Not “Creating New Stuff”

We are doing a **sealed-upgrade** of what you already built:

### Upgrade Path (No Rewrite)

1. **Registry Schema v2 (Backward-Compatible)**
   - Add `argv` (array) alongside existing `cmd` (string)
   - Add `parameters` object with regex / allowlist
   - Add `sudo_policy` object (derived from your existing flags)
   - Add `io_policy` object (derived from your existing exfil gate defaults)

2. **Resolver Hardening**
   - Prefer `argv` if present
   - Forbid `cmd` once migration is complete
   - Perform parameter substitution only into argv slots
   - Produce immutable `StepSpec` objects (you already have this type in `schemas.py`)

3. **Approval Hash Upgrade**
   - Hash canonical StepSpec instead of raw command strings
   - Bind to:
     - argv
     - sudo policy
     - IO policy
     - target hostkey
     - capability version
     - resolver version

4. **Execution Lock**
   - Executor accepts only StepSpec
   - Policy gate already works on StepSpec (`step.command.argv` exists now)
   - This closes the LLM → shell injection class completely

---

## Why This Is the Correct Sequence

You asked earlier:

> are you waiting for me for something specific?

The correct flow is:

1. You showed architecture (done)
2. You showed registry + schema (done)
3. You showed resolver (done) fileciteturn2file0
4. You showed policy gate (done) fileciteturn2file1
5. Now we:
   - Migrate registry to argv + parameter constraints
   - Upgrade resolver to sealed expansion
   - Bind approval hash to canonical steps
   - Enforce no-shell at the structural level (not heuristic)

---

## Next Concrete Action (No More Guessing)

To proceed cleanly, the next thing I will do is:

### Produce:

**A patched v2 of:**
- `capability_registry.schema.json`
- A migrated version of your existing `capability_registry.json`

Where:

- Every `cmd` becomes `argv`
- Every `{{param}}` gets a real schema definition
- Every sudo step gets a sudo_policy object
- Every step gets an io_policy object (even if default-deny)
- All existing capability IDs and step IDs are preserved
- Your existing approval, transcript, and policy logic continue to work

No new capabilities.  
No renaming.  
No conceptual drift.  
Just sealing the execution contract.

Before I generate that, one last alignment check:

Do you want the migration to be:

A) **Strict immediately** (ban all `cmd`, require argv everywhere, break on shell)  
B) **Transitional** (support both `cmd` and `argv` for one phase, log warnings)

Given how serious your safety model is, I recommend **A**, but it’s your call.

Reply with just:

`A` or `B`