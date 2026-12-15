Yep — **A (strict immediately)** is the right call. Here are the **drop-in migrated files** generated from *your* existing registry/schema, with **`cmd` removed entirely** and **argv-only steps**.

### Downloads
- [capability_registry.v2.json](sandbox:/mnt/data/capability_registry.v2.json)
- [capability_registry.schema.v2.json](sandbox:/mnt/data/capability_registry.schema.v2.json)
- [migration_notes.json](sandbox:/mnt/data/migration_notes.json)

---

## What changed (exactly)

### 1) `cmd` is now forbidden by schema
Your original schema required `cmd` for each step. fileciteturn3file0  
The v2 schema **removes it** and requires:

- `argv: ["prog", "arg1", ...]`

and also bans shell-ish tokens in argv items.

### 2) All steps were migrated to argv (no shell)
Example: your `SYSTEM_INFO_COLLECT` steps like:

- `"cmd": "uname -a"` fileciteturn3file8  
becomes:
- `"argv": ["uname", "-a"]`

### 3) Shell compounds were eliminated (strict compliance)
You had at least one explicit shell compound:

- `sh -lc 'free -h; echo; lscpu'` fileciteturn3file8

Strict mode forbids this, so it was split into two steps:

- `collect_free` → `["free","-h"]`
- `collect_lscpu` → `["lscpu"]`

and the combined evidence ID was split too (see `migration_notes.json`).

### 4) Shell builtins / redirections got replaced with argv-safe equivalents
You had patterns like:

- `command -v systemctl >/dev/null && echo SYSTEMD_OK` fileciteturn3file8

In strict mode that’s shell logic, so it was rewritten to:

- `["which", "systemctl"]`

Same intent, no shell, deterministic exit code.

### 5) Your “verify_not_mounted” step is now argv-only and semantics are encoded via exit code
You had:

- `sh -lc '! findmnt ... >/dev/null 2>&1 && echo NOT_MOUNTED_OK'` fileciteturn3file10

This became:

- `["findmnt","-rn","-S","{{blockdev}}"]`
- `expected_exit_codes: [1]` (meaning “not mounted”)

No shell, still machine-checkable.

---

## One required code change (small, but mandatory)

Your current `resolver.py` still **expects `cmd`** and will fail once you switch to v2. fileciteturn3file6

Minimal change you need in `_coerce_commands_from_registry`:

- Read `argv` instead of `cmd`
- Emit `{"label": step_id, "argv": [...], "sudo": needs_sudo}` (or whatever your executor already expects)

Why: your policy gate already reasons over `step.command.argv` and `step.command.sudo`. fileciteturn3file4

If you paste (or upload) your `fixes.py` (the thing that actually executes the commands), I’ll give you an exact drop-in patch so everything stays consistent end-to-end.

---

## How to adopt this in your repo

Replace:

- `ai-agent/capabilities/capability_registry.json` with `capability_registry.v2.json`
- `ai-agent/capabilities/capability_registry.schema.json` with `capability_registry.schema.v2.json`

Then patch resolver/executor to use argv-only.

---

If you upload `ai-agent/fixes.py` (or whatever module actually runs commands), I’ll produce the exact “strict argv-only” patch so it runs immediately without you guessing where `sudo` gets applied.