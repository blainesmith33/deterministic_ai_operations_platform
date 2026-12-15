Excellent. This is a critical layer, and it absolutely belongs in **AI Diagnostician – Execution Engine & Remote Ops**.

Here is a clean, paste-ready spec section you can drop in:

---

## Remote Trust Model + Data Exfiltration Guardrails

**Purpose:**  
Define and enforce hard safety boundaries for any remote execution so the system is:

- *Remote-first* (designed to operate safely on other machines)
- *Not remote-controlled* (cannot be turned into a data siphon or lateral movement tool)
- Auditable, deterministic, and forensically defensible

This layer answers:  
> “What is a *safe* remote action, and how is that safety enforced technically, not just by policy?”

---

### 1. Remote Command Safety Classification

Every remote command must be classified before execution:

**Command Types**
- `READ_SYSTEM_STATE` (allowed, default)
  - e.g., `upower -d`, `smartctl`, `lsblk`, `journalctl -b`
- `READ_USER_DATA` (restricted)
  - e.g., `cat /home/*`, `tar`, `rsync`, `scp`, `find ~`
- `WRITE_SYSTEM` (high risk)
  - e.g., `apt install`, `fwupdmgr`, `fsck --repair`
- `PRIV_ESC` (critical)
  - any `sudo`, `su`, setcap, kernel module load
- `NETWORK_EGRESS` (forbidden by default)
  - curl, wget, nc, ssh from target, cloud CLIs

**Rules**
- Only whitelisted binaries may run remotely.
- Arguments are pattern-validated (no globs, no wildcards, no home expansion).
- Output size caps enforced.
- No shell expansion unless explicitly allowed (prefer execve-style invocation).

---

### 2. Data Exfiltration Guardrails

**Default posture: DENY any bulk data movement.**

#### Prohibited by design
- Reading private key material: `~/.ssh/*`, `/etc/ssh/*_key`
- Recursive user directory reads: `/home`, `/root`, `/var/lib`
- Archive creation: `tar`, `zip`, `dd`, `rsync`
- Base64 or compression pipelines
- Network send from target (no curl/wget/nc/scp out)

#### Allowed (strict, bounded)
- Structured diagnostic outputs only:
  - SMART JSON
  - upower text
  - dmidecode
  - kernel logs (filtered)
- Size-limited stdout capture (e.g., 1–5MB hard cap)
- No raw file pulls unless:
  - Path allow-listed
  - Explicit human approval
  - Hash + size recorded in run artifact

**Optional future mode:**
- `REMOTE_FORENSICS_READONLY` profile
  - Mount read-only snapshots
  - Still no bulk export without dual approval

---

### 3. File Transfer Policy

**Default: NO FILE TRANSFER**

If enabled (explicit config flag):

- Direction: remote → controller only
- Path allow-list:
  - `/var/log`
  - `/sys`
  - `/proc`
  - tool-generated temp dirs only
- No globbing
- Max file size
- Mandatory hashing (SHA256) before and after transfer
- Transfer events logged in `events.jsonl`

Never allow:
- `/home`
- `/root`
- `~/.ssh`
- `/etc/shadow`
- browser profiles
- cloud credentials

---

### 4. Interactive Command Prohibition

**No interactive shells. No TTY. No PTY.**

- All commands are:
  - Non-interactive
  - Non-prompting
  - Deterministic
- Any command requesting stdin or TTY fails closed.
- `ssh -T` enforced.
- No `bash -i`, no `ssh user@host` session handoff.

---

### 5. Remote Host Identity Verification

**Trust must be cryptographic, not nominal.**

Required:
- SSH host key pinning
- known_hosts verification in strict mode
- Optional TOFU only with human confirmation

Recorded in run artifact:
- Hostname
- IP
- SSH fingerprint (SHA256)
- Key type
- First-seen vs known-trusted status

Mismatch behavior:
- Hard fail
- Require explicit override approval
- Event logged: `REMOTE_IDENTITY_MISMATCH`

---

### 6. Remote sudo & Privilege Separation

**Remote sudo is allowed only if:**

- Capability metadata: `requires_sudo=true`
- Policy allows remote escalation
- Human approval granted
- Command allow-listed
- No shell, no piping, no redirection
- `sudo -n` (no password prompts)

Each escalation records:
- Original user
- Target user (root)
- Exact binary path
- Justification (capability → step mapping)
- Post-verification step

Rollback plan must exist for every remote sudo action.

---

### 7. “Remote-First, Not Remote-Controlled” Enforcement

The system must never become:

- A generic remote shell
- A file browser
- A data extractor
- A lateral movement tool
- A botnet controller

Enforced by:

- Capability-bound execution only
- No arbitrary command entry
- No free-form shell
- No network pivoting
- No credential harvesting
- No user home visibility

---

### 8. Audit & Artifact Integration

All of the above is captured in the Run Artifact:

- `metadata.json`
  - remote host identity
- `capabilities.json`
  - remote_safe, requires_sudo, exfil_risk flags
- `events.jsonl`
  - identity verification
  - policy decisions
  - blocked attempts
  - approval records
- `transcript.log`
  - human-readable explanation of trust decisions

---

This layer makes your system **defensible in court, safe in enterprise, and impossible to quietly turn into a remote exploit framework**.

Next logical layer after this (later, when you’re ready):
**Remote Containment & Sandboxing Model**  
(network namespaces, seccomp, read-only mounts, command jails)