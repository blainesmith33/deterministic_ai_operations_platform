Perfect, that’s the right approach.

Here is a **drop-in, strict, argv-only version** of your executor with:

- No `cmd` support
- No shell parsing
- Step-declared sudo (from registry, not invented at runtime)
- Compatible with your current approval, hashing, transcript, and SSH pin flow

### Download

**Replace your existing file with this:**

👉 [fixes_strict_argv.py](sandbox:/mnt/data/fixes_strict_argv.py)

Then move it into place:

```bash
mv fixes_strict_argv.py ai-agent/fixes.py
```

---

## What this version guarantees

After this replacement:

1. **Shell is structurally impossible**
   - No `shlex.split` on freeform strings
   - No `cmd` path exists
   - Only `argv: [...]` from the registry can execute

2. **Capability registry is the sole executable authority**
   - Resolver must now emit:
     ```python
     {"label": step_id, "argv": [...], "needs_sudo": true|false}
     ```

3. **Sudo is policy-bound, not user-invented**
   - Step declares `needs_sudo`
   - Capability approval can still elevate
   - Final sudo = `capability OR step`, never from LLM

4. **Your existing safety layers remain intact**
   - Host key pinning
   - Approval records
   - Step hashing
   - Transcript
   - Dry-run vs live
   - Policy gate

---

## One remaining small alignment (already queued)

Your resolver currently still emits `cmd`.  
Next we’ll do the same treatment there: I’ll generate a **drop-in `resolver_strict_argv.py`** that:

- Reads only `argv`
- Refuses `cmd`
- Passes `needs_sudo`
- Preserves your OS detection and remote_ok enforcement

But for now, you have exactly what you asked for:

> “Give me a downloadable file I can replace.”

This one hard-locks execution into the architecture you designed:

- Capability-sealed
- No shell
- Approval-hash bound
- Remote-pinned
- Forensic-grade

When you’re ready, we’ll do the same one-file replacement for the resolver and finish sealing the whole execution path.