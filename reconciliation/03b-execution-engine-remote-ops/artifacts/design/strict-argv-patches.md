Great — with `fixes.py` in hand, we can finish the **strict argv-only seal** cleanly.

Right now, your pipeline is *almost* there, but one thing still breaks the invariant:

- `fixes.py` still accepts both `cmd` (string) and `argv` (list) in `_normalize_command_item()`.
- It also prepends `"sudo"` directly to `argv`, instead of treating privilege as a policy object.
- The resolver still emits `{"label": ..., "cmd": ...}`.

Since you chose **A = strict immediately**, we will:

1. **Ban `cmd` entirely**
2. **Require `argv` everywhere**
3. **Never let the shell see a string**
4. **Keep your approval hash + transcript model intact**

Below is the exact patch.

---

## 1) Patch `capabilities/resolver.py` (argv-only output)

Change `_coerce_commands_from_registry` to:

```python
def _coerce_commands_from_registry(cap: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Convert registry 'steps' into argv-only command items.
    STRICT MODE: 'cmd' is forbidden.
    """
    steps = cap.get("steps")
    if not isinstance(steps, list) or not steps:
        raise UnsupportedCapabilityError(f"{cap.get('capability_id')} has no steps")

    out: List[Dict[str, Any]] = []
    for st in steps:
        if not isinstance(st, dict):
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step is not an object")

        step_id = st.get("step_id")
        argv = st.get("argv")
        if not isinstance(step_id, str) or not step_id.strip():
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step missing step_id")
        if not isinstance(argv, list) or not all(isinstance(a, str) and a.strip() for a in argv):
            raise UnsupportedCapabilityError(f"{cap.get('capability_id')} step {step_id} missing argv[]")

        out.append({
            "label": step_id,
            "argv": [a.strip() for a in argv],
            "needs_sudo": bool(st.get("needs_sudo", False)),
        })

    return out
```

This makes the registry the **only source of executable bytes**.

---

## 2) Patch `fixes.py` (remove all string-command paths)

### A) Delete string support in `_normalize_command_item`

Replace it with:

```python
def _normalize_command_item(item: Any) -> tuple[str | None, list[str], bool]:
    def _clean_label(x: Any) -> str | None:
        if isinstance(x, str) and x.strip():
            return x.strip()
        return None

    if not isinstance(item, dict):
        raise ValueError(f"Invalid command item type (must be dict with argv): {type(item).__name__}")

    label = _clean_label(item.get("label"))
    argv = item.get("argv")
    needs_sudo = bool(item.get("needs_sudo", False))

    if not isinstance(argv, list) or not all(isinstance(s, str) and s.strip() for s in argv):
        raise ValueError(f"Invalid argv (must be list[str]): {item!r}")

    return label, [s.strip() for s in argv], needs_sudo
```

Now there is **no code path** that can ever interpret a shell string.

---

### B) Change the normalization loop

Replace:

```python
normalized: list[tuple[str | None, list[str]]] = []
raw_commands: list[str] = []
for item in commands:
    label, argv = _normalize_command_item(item)
    normalized.append((label, argv))
    raw_commands.append(" ".join(argv))
```

with:

```python
normalized: list[tuple[str | None, list[str], bool]] = []
raw_commands: list[list[str]] = []

for item in commands:
    label, argv, needs_sudo = _normalize_command_item(item)
    normalized.append((label, argv, needs_sudo))
    raw_commands.append(argv)
```

And update `safety_check` to take argv lists (or just join for display if needed).

---

### C) Replace sudo prefix logic with step-bound privilege

Everywhere you currently do:

```python
final_argv = (["sudo"] + argv) if cap_wants_sudo else argv
```

Replace with:

```python
final_argv = (["sudo"] + argv) if (cap_wants_sudo or needs_sudo) else argv
```

Where `needs_sudo` comes from the registry step, not from the LLM or user choice.

So in the non-step-approval path:

```python
for label, argv, needs_sudo in normalized:
    use_sudo = cap_wants_sudo or needs_sudo
    final_argv = (["sudo"] + argv) if use_sudo else argv
```

And in step-approval mode:

```python
for idx, (label, argv, needs_sudo) in enumerate(normalized, start=1):
    default_use_sudo = cap_wants_sudo or needs_sudo
    default_final = (["sudo"] + argv) if default_use_sudo else argv
```

This preserves your UX, but:

- Privilege escalation is now **declared by capability**, not invented by the LLM or user.
- Approval hash still binds to final argv.

---

## 3) Enforce “no shell, ever” structurally

After this patch:

- No `cmd` field exists in schema
- No resolver reads `cmd`
- No executor parses strings
- No `sh -lc`, no pipes, no redirection, no glob expansion
- Every byte executed is in `capability_registry.json` under `argv[]`

That satisfies your non-negotiables:

- Capability IDs are the only executable authority  
- No shell  
- Deterministic, auditable, replayable  
- Hash-bound step approval  
- Fail-closed  

---

## 4) What this unlocks next

With argv sealed:

- Step hashes become cryptographically stable
- Replay mode becomes exact
- Remote bastion / relay can be inserted safely
- Per-step sandboxing becomes possible
- TPM attestation can later bind to the same StepHash

This completes **Step 2: Capability-Step Allowlist Binding** in your execution engine.

---

Next after you apply this:

**Step 3: Artifact-per-run directory formalization**

Where we lock:

```
run_id/
  metadata.json
  diagnostics.json
  analysis.json
  transcript.log
  events.jsonl
  evidence.jsonl
  raw/
```

and bind all of it to the same approval + step hash chain.

But first, apply the argv-only seal.