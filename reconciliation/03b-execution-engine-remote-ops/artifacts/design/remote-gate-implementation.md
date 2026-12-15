Great — moving into **Phase 2** as requested.

# Phase 2: Remote Trust Gate — Concrete Implementation Plan & Patch Outline

This is the engineering translation of Step 1:

> **Close remote identity gap in collector (pin verification before any SSH)**  
> and unify all remote entry through a single, non-bypassable trust gate.

We will do this in three layers:

1. **Architecture insertion point**
2. **New core module: `remote_session.py` (or similar)**
3. **Refactors: collector + executor to use it**
4. **Host key enforcement mechanics**
5. **Audit + artifact binding**
6. **Tests & failure modes**

---

## 1. Architecture Insertion Point

Right now you effectively have:

```
collect_diagnostics.py  ---> subprocess(["ssh", ...])
execution engine        ---> subprocess(["ssh", ...])
```

This violates your own invariants because:

- Trust is enforced in execution but not in collection
- SSH can be invoked outside policy, outside transcript binding
- No single choke point

We introduce:

```
RemoteTrustGate
    ↓
RemoteSession
    ↓
.run_step(step_spec)
```

And **all** remote execution becomes:

```
session = RemoteTrustGate.open(trust_context)
session.run(argv, step_context)
```

No other SSH allowed in the codebase.

---

## 2. New Core Module: `execution/remote_session.py`

### 2.1 RemoteTrustContext

```python
@dataclass(frozen=True)
class RemoteTrustContext:
    target_host: str
    target_port: int
    target_user: str
    target_hostkey_sha256: str
    ssh_flags_profile: str  # "hardened-v1"
    connect_timeout: int
    policy_hash: str
    target_label: str
```

### 2.2 RemoteSession

```python
class RemoteSession:
    def __init__(self, ctx: RemoteTrustContext):
        self.ctx = ctx
        self.session_id = uuid4().hex
        self.verified_hostkey = None

    def open(self):
        self._verify_host_key()
        self._emit_event("session_open")
        return self

    def run(self, argv: list[str], step_context: StepSpec):
        # policy check (already resolved)
        # execute via ssh with forced options
        # capture stdout/stderr
        # return CompletedProcess-like object
```

### 2.3 Host Key Verification (Hard Fail Closed)

Implementation pattern:

```python
def _verify_host_key(self):
    cmd = [
        "ssh",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", f"HostKeyAlgorithms=ssh-ed25519",
        "-o", f"ConnectTimeout={self.ctx.connect_timeout}",
        f"{self.ctx.target_user}@{self.ctx.target_host}",
        "exit"
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    fingerprint = extract_sha256_from_stderr(proc.stderr)

    if fingerprint != self.ctx.target_hostkey_sha256:
        raise RemoteIdentityError(
            expected=self.ctx.target_hostkey_sha256,
            got=fingerprint
        )

    self.verified_hostkey = fingerprint
```

No fingerprint → no session.  
Mismatch → hard abort, no collector, no executor.

---

## 3. Refactor: `collect_diagnostics.py`

### Current Anti-Pattern (what must die)

```python
subprocess.run(["ssh", target, "upower -d"])
```

### New Pattern

```python
from execution.remote_session import RemoteTrustContext, RemoteSession

ctx = RemoteTrustContext(
    target_host=host,
    target_port=22,
    target_user=user,
    target_hostkey_sha256=TARGET_HOSTKEY_SHA256,
    ssh_flags_profile="hardened-v1",
    connect_timeout=10,
    policy_hash=policy.hash,
    target_label=target_label
)

session = RemoteSession(ctx).open()

result = session.run(
    ["upower", "-d"],
    step_context=collector_step_spec
)
```

Collector steps become first-class StepSpecs, even if auto-approved.

This closes the “diagnostics bypass” hole.

---

## 4. Enforcing “No Raw SSH Anywhere”

Add a static guard:

- Centralize SSH execution in `remote_session.py`
- Add a lint / grep rule in CI:
  - No `subprocess.*ssh` allowed outside that file
- Optional runtime guard:
  - Monkeypatch / wrap subprocess for ssh command denial outside session

---

## 5. Transcript & Artifact Binding

When session opens, log:

**transcript.log**

```
[REMOTE_SESSION_OPEN]
target_label: steamdeck
user: deck
host: 192.168.1.42
verified_hostkey_sha256: AAAAB3NzaC1yc2EAAAADAQABAAABAQ...
policy_hash: 9f3a...
session_id: 7c0f...
```

**metadata.json**

```json
{
  "session_id": "7c0f...",
  "target_label": "steamdeck",
  "target_user": "deck",
  "target_host": "192.168.1.42",
  "target_hostkey_sha256": "AAAAB3...",
  "verified_hostkey_sha256": "AAAAB3...",
  "policy_hash": "9f3a...",
  "transport": "ssh",
  "pin_verified": true
}
```

All later steps reference this session_id.

---

## 6. Failure Modes (Must Be Explicit)

| Condition | Behavior |
|------------|---------|
| Host key mismatch | Abort before any command |
| No host key provided | Abort |
| SSH banner changed | Abort |
| MITM | Abort |
| Timeout | Abort, mark run failed |
| Fingerprint parse error | Abort |

No warnings. No prompts. No fallback.

---

## 7. Tests You Should Add

### 7.1 Positive Test

- Known host with correct pin
- Collector runs `uname -a`
- Session opens
- Host key logged
- Step executes

### 7.2 Negative Test (Critical)

- Same host, wrong SHA256 in config
- Expect:
  - Session open fails
  - No command executed
  - Transcript contains `REMOTE_IDENTITY_MISMATCH`
  - Run marked failed
  - No partial artifacts

---

## 8. Why This Matters Architecturally

After this change:

- **Collector == Executor in trust level**
- No remote byte crosses the boundary without:
  - Identity verification
  - Policy binding
  - Transcript binding
  - Replay traceability
- Your system becomes:
  - Forensically defensible
  - MITM-resistant
  - Approval-chain-consistent

This is the moment your project crosses from:

> “AI that can run commands”

into:

> **“Remote deterministic operations system with cryptographic identity binding.”**

---

Next logical continuation after you implement this:

**Step 2: Capability-step allowlist binding (no freeform commands)**  
That will lock argv templates into the registry schema and remove *all* remaining execution degrees of freedom from the LLM.

But first, we get this trust gate in.

When you’re ready, we can:

- Write the exact `remote_session.py` skeleton
- Patch `collect_diagnostics.py` line-by-line
- Add the host-key parse function
- Define the StepSpec for collector capabilities

Just say the word and whether you want:

- **Code-first** (actual Python modules), or  
- **Schema-first** (JSON schema + policy objects + then code).