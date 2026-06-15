"""OFP event type definitions. See spec/events.schema.json for the canonical schema."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Literal
import uuid


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _id() -> str:
    return str(uuid.uuid4())


@dataclass
class OFPEvent:
    type: str
    event_id: str = field(default_factory=_id)
    session_id: str = ""
    timestamp: str = field(default_factory=_now)

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


# ── Core flow events ──────────────────────────────────────────────────────────

@dataclass
class SessionStarted(OFPEvent):
    type: str = "session_started"
    user_id: str = ""
    threshold: float = 0.75


@dataclass
class ExplorationStarted(OFPEvent):
    type: str = "exploration_started"
    phase: Literal["A", "B"] = "A"
    reason: str = "initial_input"


@dataclass
class HypothesisGenerated(OFPEvent):
    type: str = "hypothesis_generated"
    hypothesis_id: str = field(default_factory=_id)
    hypothesis_text: str = ""
    hypothesis_version: int = 1
    llm_confidence: float = 0.0


@dataclass
class HypothesisReady(OFPEvent):
    type: str = "hypothesis_ready"
    hypothesis_id: str = ""
    hypothesis_text: str = ""
    confidence_band: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"


@dataclass
class HypothesisSuppressed(OFPEvent):
    type: str = "hypothesis_suppressed"
    reason: str = "unstable_signal"


@dataclass
class ConfirmationReceived(OFPEvent):
    type: str = "confirmation_received"
    confirmation_target_type: Literal["HYPOTHESIS", "COMPOSITE_SUMMARY"] = "HYPOTHESIS"
    confirmation_target_id: str = ""
    response: Literal["YES", "NO", "NOT_SURE", "YES_BUT"] = "YES"
    qualifier_text: Optional[str] = None


@dataclass
class ConfidenceEvaluated(OFPEvent):
    type: str = "confidence_evaluated"
    hypothesis_id: str = ""
    llm_confidence: float = 0.0
    protocol_confidence: float = 0.0
    final_confidence: float = 0.0
    threshold: float = 0.75
    threshold_met: bool = False


@dataclass
class GoalRefinementStarted(OFPEvent):
    type: str = "goal_refinement_started"
    hypothesis_id: str = ""
    qualifier: str = ""
    yes_but_count: int = 1


@dataclass
class CompositeSummaryReady(OFPEvent):
    type: str = "composite_summary_ready"
    summary_id: str = field(default_factory=_id)
    summary_text: str = ""
    qualifiers: list = field(default_factory=list)


@dataclass
class GoalLockConfirmed(OFPEvent):
    type: str = "goal_lock_confirmed"
    lock_id: str = field(default_factory=_id)
    hypothesis_id: str = ""
    locked_goal: str = ""
    final_confidence: float = 0.0


@dataclass
class GoalPreviewReady(OFPEvent):
    type: str = "goal_preview_ready"
    preview_id: str = field(default_factory=_id)
    lock_id: str = ""
    goal: str = ""
    success_criteria: str = ""
    constraints: list = field(default_factory=list)
    non_goals: list = field(default_factory=list)


@dataclass
class GoalPreviewConfirmed(OFPEvent):
    type: str = "goal_preview_confirmed"
    preview_id: str = ""
    lock_id: str = ""


@dataclass
class GoalPreviewRejected(OFPEvent):
    type: str = "goal_preview_rejected"
    preview_id: str = ""
    lock_id: str = ""
    reason: Literal["SCOPE_TOO_NARROW", "SCOPE_TOO_BROAD", "WRONG_GOAL", "QUALIFIED"] = "WRONG_GOAL"


@dataclass
class ExecutionAuthorized(OFPEvent):
    type: str = "execution_authorized"
    lock_id: str = ""
    locked_goal: str = ""
    success_criteria: str = ""
    constraints: list = field(default_factory=list)
    non_goals: list = field(default_factory=list)


@dataclass
class SessionReset(OFPEvent):
    type: str = "session_reset"
    reason: str = ""


@dataclass
class OLREmitted(OFPEvent):
    type: str = "olr_emitted"
    record: dict = field(default_factory=dict)
