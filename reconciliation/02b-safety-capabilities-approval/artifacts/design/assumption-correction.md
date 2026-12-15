Nothing “mystical” happened here. What you’re feeling is the cost of an implicit assumption I made earlier that turned out not to match the **code you actually have on disk**.

### What was wrong
I previously treated your “KNOWN STRICT FAILURE (INTENTIONAL): jsonschema strict rejects argv containing sudo” as **already enforced in the current repo**, and I wrote the first materializer accordingly (hard-failing on `sudo` in argv).

But the `capabilities/registry.py` you pasted **does not currently enforce that**—neither in stdlib validation nor in strict validation. It validates structure, tiers, remote safety constraints, etc., but **it does not scan argv tokens for `sudo`**.

So the “wrong technology” wasn’t your repo; it was **my assumption about current enforcement state**.

### What *wasn’t* false
Everything below is still correct and consistent with your repo:

- JSON-driven registry is authoritative (your code does that)
- Dual validation exists: stdlib + jsonschema strict (your code does that)
- argv-only execution model (your validator forbids `cmd`)
- Risk tier + approval class invariants (enforced in built-in validator)
- Plan materialization as a pure transform (what we’re implementing now)

### What *was* inconsistent
Only this: **“sudo forbidden in argv”** is **not currently implemented** in the validator you showed. Your sample registry includes `sudo` in argv, which is consistent with current validator behavior.

So: the fix we made (allowing `sudo` in argv in the materializer) is the right alignment **to the actual codebase you pasted**.

---

## What else might be “built on falsely”?
Based on what we did in this 2b thread, there are only a few areas where hidden assumptions could bite you. Here’s the audit checklist:

### 1) “sudo forbidden in argv” policy
- **Current reality:** not enforced by `registry.py`.
- **If you want it enforced:** you need to add it either:
  - to `capability_registry.schema.json` (jsonschema), and/or
  - to `validate_registry_data()` (stdlib) so it’s enforced even on Steam Deck.

If you *don’t* add it, then any downstream component that assumes “sudo never appears in argv” will be wrong.

### 2) Hashing algorithm availability
- We assumed `blake3` would exist in the planner environment.
- It didn’t—so we installed it. That’s fine, but it means:
  - planner currently depends on a pip-installed wheel
  - your stdlib-only path remains unaffected

If you want the planner to be runnable without pip, we should add an explicit sha256 fallback (with prefix) and then decide whether that’s acceptable under your determinism envelope.

### 3) Where “registry_hash” comes from
Right now we hash **raw file bytes** of `capability_registry.json`. That’s stable and simple, but note:
- any formatting-only change (whitespace) will change the hash
- that may be exactly what you want (it truly binds to bytes), but if you intended “semantic registry hash”, we’d hash canonical JSON instead.

### 4) Parameter typing & normalization
Current CLI parsing is “light typing” and the materializer does minimal normalization (string substitution).
If you later start validating parameter schemas, the plan_id must be derived from **normalized** params, not whatever the CLI happened to parse that day.

---

## The concrete way to regain confidence
We can eliminate “belief-based” alignment by making the code prove it.

### Step A — add one command that prints the current policy regime
Add to `capabilities/registry.py`:

- whether it enforces `sudo` ban in argv
- whether strict schema also enforces it

Then the materializer can *read* a constant from `capabilities.registry` (or your schema) and behave accordingly.

### Step B — add 2 unit tests (fast, decisive)
1) A registry entry containing `["sudo", "echo", "hi"]`:
   - should fail strict validation if and only if you intend that policy
2) Same entry should (or should not) materialize depending on policy flag

No ambiguity, no memory, no vibe.

---

## Bottom line
You’re not crazy: the mismatch came from **a policy statement (“sudo forbidden in argv”) that exists in your design narrative but is not yet enforced in the code you showed**.

If you want, paste your current `capability_registry.schema.json` (the jsonschema file). In one pass, I’ll:
- tell you whether it currently bans `sudo` in argv (it probably doesn’t)
- give you the exact schema diff to enforce it
- and give you the matching stdlib invariant so Steam Deck validation also enforces it

No more relying on “what we think it does.”