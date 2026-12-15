# execution/schemas.py
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict, conint, constr


# -------------------------
# Enums / literals
# -------------------------

class RunMode(str, Enum):
    DRY_RUN = "DRY_RUN"
    LIVE = "LIVE"


class TargetType(str, Enum):
    LOCAL = "LOCAL"
    SSH = "SSH"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ApprovalState(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    REQUIRED = "REQUIRED"
    GRANTED = "GRANTED"
    DENIED = "DENIED"
    SKIPPED = "SKIPPED"


class EventType(str, Enum):
    RUN_STARTED = "RUN_STARTED"
    RUN_FINISHED = "RUN_FINISHED"

    TARGET_VERIFIED = "TARGET_VERIFIED"
    TARGET_VERIFY_FAILED = "TARGET_VERIFY_FAILED"

    PLAN_VALIDATED = "PLAN_VALIDATED"
    PLAN_REJECTED = "PLAN_REJECTED"

    APPROVAL_REQUESTED = "APPROVAL_REQUESTED"
    APPROVAL_DECIDED = "APPROVAL_DECIDED"

    STEP_PLANNED = "STEP_PLANNED"
    STEP_STARTED = "STEP_STARTED"
    STEP_RESULT = "STEP_RESULT"

    POLICY_DECISION = "POLICY_DECISION"

    FILE_TRANSFER_PLANNED = "FILE_TRANSFER_PLANNED"
    FILE_TRANSFER_RESULT = "FILE_TRANSFER_RESULT"

    ROLLBACK_PLANNED = "ROLLBACK_PLANNED"
    ROLLBACK_RESULT = "ROLLBACK_RESULT"

    ERROR = "ERROR"


# -------------------------
# Common models
# -------------------------

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")  # reject unknown fields


class Target(StrictModel):
    type: TargetType
    # For LOCAL: hostname may be omitted
    hostname: Optional[str] = None
    ip: Optional[str] = None
    ssh_user: Optional[str] = None
    ssh_port: Optional[conint(ge=1, le=65535)] = 22

    # Host identity pinning
    hostkey_sha256: Optional[str] = Field(
        default=None,
        description="Pinned SSH host key fingerprint in SHA256:... format",
    )
    known_hosts_path: Optional[str] = None


class CommandSpec(StrictModel):
    """
    IMPORTANT: command is modeled as argv, not shell text.
    This is a key hardening move: it prevents shell injection by construction.
    """
    argv: List[constr(min_length=1)] = Field(..., description="Exec argv tokens (no shell)")
    cwd: Optional[str] = None
    env_allowlist: List[str] = Field(default_factory=list)

    sudo: bool = False
    timeout_s: conint(ge=1, le=86400) = 300
    allow_tty: bool = False  # default hard no


class StepSpec(StrictModel):
    step_id: constr(min_length=1)
    title: constr(min_length=1)

    capability_id: constr(min_length=1)
    command: CommandSpec

    # Execution constraints
    remote_ok: bool = True
    destructive: bool = False

    # Safety / evidence
    evidence_required: bool = True
    expected_exit_codes: List[int] = Field(default_factory=lambda: [0])

    # Optional rollback (declared up-front)
    rollback: Optional[CommandSpec] = None


class ExecutionPlan(StrictModel):
    """
    This is what the LLM proposes (structured), but it will be validated and
    then gated by policy before anything runs.
    """
    plan_id: constr(min_length=1)
    created_utc: constr(min_length=10)  # keep simple; you can tighten to datetime later
    target: Target
    mode: RunMode

    steps: List[StepSpec]
    notes: Optional[str] = None


# -------------------------
# Capability definitions (human-authored, static)
# -------------------------

class CapabilityDefinition(StrictModel):
    capability_id: constr(min_length=1)
    title: constr(min_length=1)

    risk_level: RiskLevel = RiskLevel.LOW
    requires_sudo: bool = False
    destructive: bool = False
    remote_safe: bool = True
    evidence_required: bool = True

    # Core allowlisting: which binaries are allowed at all for this capability
    allowed_binaries: List[constr(min_length=1)] = Field(
        default_factory=list,
        description="Absolute paths recommended (e.g. /usr/bin/upower).",
    )

    # Optional deny patterns (coarse, additional belt-and-suspenders)
    denied_argv_substrings: List[str] = Field(default_factory=list)

    # Optional: max output size for this capability (bytes)
    stdout_max_bytes: conint(ge=0, le=50_000_000) = 1_000_000


# -------------------------
# Policy decisions (engine-authored)
# -------------------------

class PolicyDecision(StrictModel):
    decision_id: constr(min_length=1)
    created_utc: constr(min_length=10)

    allow: bool
    reason: constr(min_length=1)

    risk_level: RiskLevel
    approval_required: bool = False

    # Exfiltration / remote safety flags
    remote_allowed: bool = True
    file_transfer_allowed: bool = False

    # Traceability
    capability_id: Optional[str] = None
    step_id: Optional[str] = None
    target: Optional[Target] = None


class ApprovalRecord(StrictModel):
    approval_id: constr(min_length=1)
    created_utc: constr(min_length=10)

    state: ApprovalState
    actor: constr(min_length=1) = "human"
    reason: Optional[str] = None

    capability_id: Optional[str] = None
    step_id: Optional[str] = None


# -------------------------
# Events (append-only, source of truth)
# -------------------------

class StepResult(StrictModel):
    exit_code: Optional[int] = None
    duration_ms: Optional[conint(ge=0)] = None
    stdout_path: Optional[str] = None
    stderr_path: Optional[str] = None


class ExecutionEvent(StrictModel):
    ts_utc: constr(min_length=10)
    run_id: constr(min_length=1)
    event_type: EventType

    target: Optional[Target] = None
    capability_id: Optional[str] = None
    step_id: Optional[str] = None

    command: Optional[CommandSpec] = None
    approval: Optional[ApprovalRecord] = None
    policy: Optional[PolicyDecision] = None
    result: Optional[StepResult] = None

    message: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)


# -------------------------
# Run Artifact (high-level metadata)
# -------------------------

class RunMetadata(StrictModel):
    run_id: constr(min_length=1)
    started_utc: constr(min_length=10)
    finished_utc: Optional[str] = None

    mode: RunMode
    target: Target

    agent_version: Optional[str] = None
    git_sha: Optional[str] = None

    host_controller: Optional[str] = None  # where the agent is running
    notes: Optional[str] = None