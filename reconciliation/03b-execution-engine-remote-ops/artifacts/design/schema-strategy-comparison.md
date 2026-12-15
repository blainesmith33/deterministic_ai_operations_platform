Here are the real pros/cons of each option, in *your* project context (you already have validation culture, approval hashing, and an execution gate).

## Option 1: Drop-in `run_artifact.py` implementation first

### Pros
- **Fastest to value**: you immediately start producing the correct run folders and can iterate from real artifacts.
- **Unblocks Step 4+** (rollback, failure isolation, replay) because those need the run folder shape to exist.
- **Lets you discover reality**: you’ll quickly see what fields you *actually* have available at runtime vs what we wish we had.
- **Lower initial overhead**: one module, minimal schema work up front.

### Cons
- **Spec drift risk**: without schemas, fields can quietly change and later break replay/audit assumptions.
- **More refactors later**: you may have to rename/reshape JSON once you add schemas and validators.
- **Harder to enforce invariants** across contributors/versions (“it kinda works” can creep in).

Best if: you want momentum and you’re currently the only dev, and you’re OK tightening later.

---

## Option 2: JSON schemas for all run artifacts first

### Pros
- **Locks the contract**: perfect match for your “deterministic, auditable, fail-closed” philosophy.
- **Prevents silent drift**: if something changes, validation fails immediately.
- **Easier replay & audit guarantees**: you can prove a run folder is “well-formed” before accepting it.
- **Makes future tooling easy**: report generation, bundling, signing, replay runner—everything becomes straightforward once schemas exist.

### Cons
- **Slower initial progress**: you’ll spend time defining fields you may later realize are missing or redundant.
- **Schema churn is normal early**: you’ll revise schemas multiple times as you hit edge cases.
- **More work up front**: multiple schema files + versioning decisions.

Best if: you want “this is a product” correctness from the start, and you hate refactors.

---

## The pragmatic path I’d choose for you

Given your non-negotiables (fail closed, deterministic, audit-grade), the best compromise is:

**Do the implementation first, but with a “minimum viable schema” immediately.**

That means:
- Implement `run_artifact.py` now **and** validate only the **top 3 contracts** right away:
  1) `metadata.json` (identity + policy/registry hashes + mode + target binding)  
  2) `plan.json` (StepSpecs including argv + needs_sudo + expected exits + step_hash)  
  3) `approvals.json` (approval records bound to step_hash + target + policy_hash)

Everything else (events.jsonl, transcript.log, evidence.jsonl, raw artifacts) can be “best effort” at first, then schema’d after one week of real runs.

This gives you:
- immediate usefulness
- early invariant enforcement
- low rework risk

---

If you say **“hybrid”**, I’ll produce:
1) a drop-in `execution/run_artifact.py`, and  
2) three schema files for `metadata.json`, `plan.json`, and `approvals.json`, plus a tiny validator hook you can run in CI or at run end.