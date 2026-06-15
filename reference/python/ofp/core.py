"""
OFP Core — minimal reference state machine.

This is a skeleton implementation. It enforces correct event ordering and state
transitions but delegates hypothesis generation and confidence scoring to
pluggable backends (llm_backend, confidence_backend).

Implement the backend protocols to wire in a real LLM and confidence model:
    class MyLLMBackend:
        def generate_hypothesis(self, session_state: dict) -> dict:
            # Returns: {"hypothesis_text": str, "llm_confidence": float}
            ...

    class MyConfidenceBackend:
        def evaluate(self, session_state: dict) -> dict:
            # Returns: {"llm_confidence": float, "protocol_confidence": float}
            ...
"""

from __future__ import annotations
from datetime import datetime, timezone
from typing import Iterator, Optional, Callable
import uuid

from .events import (
    OFPEvent, SessionStarted, ExplorationStarted, HypothesisGenerated,
    HypothesisReady, ConfirmationReceived, ConfidenceEvaluated,
    GoalRefinementStarted, CompositeSummaryReady, GoalLockConfirmed,
    GoalPreviewReady, GoalPreviewConfirmed, GoalPreviewRejected,
    ExecutionAuthorized, SessionReset, OLREmitted,
)


# ── State constants ────────────────────────────────────────────────────────────

class State:
    IDLE                = "IDLE"
    EXPLORATION_A       = "EXPLORATION_PHASE_A"
    EXPLORATION_B       = "EXPLORATION_PHASE_B"
    HYPOTHESIS_READY    = "HYPOTHESIS_READY"
    AWAITING_CONFIRM    = "AWAITING_CONFIRMATION"
    CONFIDENCE_EVAL     = "CONFIDENCE_EVALUATION"
    GOAL_REFINEMENT     = "GOAL_REFINEMENT"
    COMPOSITE_SUMMARY   = "COMPOSITE_SUMMARY"
    GOAL_LOCKED         = "GOAL_LOCKED"
    GOAL_PREVIEW        = "GOAL_PREVIEW"
    EXECUTE             = "EXECUTE"
    RESET               = "RESET"
    TERMINAL            = "TERMINAL"


# ── Session state ──────────────────────────────────────────────────────────────

class OFPSessionState:
    def __init__(self, session_id: str, user_id: str, threshold: float):
        self.session_id = session_id
        self.user_id = user_id
        self.threshold = threshold
        self.state = State.IDLE
        self.hypothesis_version = 0
        self.current_hypothesis_id: Optional[str] = None
        self.current_hypothesis_text: Optional[str] = None
        self.yes_but_count = 0
        self.rejection_count = 0
        self.confirmed_qualifiers: list[str] = []
        self.locked_goal: Optional[str] = None
        self.lock_id: Optional[str] = None
        self.current_preview_id: Optional[str] = None
        self.current_summary_id: Optional[str] = None
        self.hypothesis_path: list[dict] = []
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.events_emitted: list[dict] = []

    def next_hypothesis_id(self) -> str:
        self.hypothesis_version += 1
        self.current_hypothesis_id = str(uuid.uuid4())
        return self.current_hypothesis_id

    def build_olr(self, end_reason: str) -> dict:
        return {
            "session_id":       self.session_id,
            "user_id":          self.user_id,
            "started_at":       self.started_at,
            "ended_at":         datetime.now(timezone.utc).isoformat(),
            "end_reason":       end_reason,
            "hypothesis_path":  self.hypothesis_path,
            "final_confidence": None,
        }


# ── Pluggable backend protocols ────────────────────────────────────────────────

class DefaultLLMBackend:
    """Stub — replace with a real LLM integration."""
    def generate_hypothesis(self, session_state: OFPSessionState) -> dict:
        raise NotImplementedError(
            "Provide an LLMBackend implementation. "
            "See reference/python/README.md for the interface."
        )


class DefaultConfidenceBackend:
    """Stub — replace with real scoring logic."""
    def evaluate(self, session_state: OFPSessionState) -> dict:
        raise NotImplementedError(
            "Provide a ConfidenceBackend implementation. "
            "See reference/python/README.md for the interface."
        )


# ── OFPSession ─────────────────────────────────────────────────────────────────

class OFPSession:
    """
    Minimal OFP session controller.

    Wire up backends before calling process():
        session = OFPSession(
            user_id="u1",
            threshold=0.75,
            llm_backend=MyLLMBackend(),
            confidence_backend=MyConfidenceBackend(),
        )
    """

    def __init__(
        self,
        user_id: str,
        threshold: float = 0.75,
        session_id: Optional[str] = None,
        llm_backend=None,
        confidence_backend=None,
        memory_adapter=None,
    ):
        self._sid = session_id or str(uuid.uuid4())
        self._state = OFPSessionState(self._sid, user_id, threshold)
        self._llm = llm_backend or DefaultLLMBackend()
        self._confidence = confidence_backend or DefaultConfidenceBackend()
        self._memory_adapter = memory_adapter
        self._pending_events: list[OFPEvent] = []

    # ── Public API ─────────────────────────────────────────────────────────────

    def process(self, user_message: str) -> Iterator[dict]:
        """
        Submit a user message. Returns an iterator of OFP events.
        The caller must respond to hypothesis_ready and composite_summary_ready
        events by calling send_confirmation(), and to goal_preview_ready by
        calling confirm_goal_preview() or reject_goal_preview().
        """
        if self._state.state == State.IDLE:
            yield from self._start_session(user_message)
        elif self._state.state in (State.EXPLORATION_A, State.EXPLORATION_B):
            yield from self._continue_exploration(user_message)
        else:
            raise OFPProtocolError(
                f"process() called in invalid state: {self._state.state}. "
                "Use send_confirmation() to respond to hypotheses."
            )

    def send_confirmation(
        self,
        confirmation_target_type: str,
        confirmation_target_id: str,
        response: str,
        qualifier: Optional[str] = None,
    ) -> Iterator[dict]:
        """
        Submit a user confirmation response.

        confirmation_target_type: "HYPOTHESIS" | "COMPOSITE_SUMMARY"
        confirmation_target_id:   hypothesis_id or summary_id from the triggering event
        response:                 "YES" | "NO" | "NOT_SURE" | "YES_BUT"
        qualifier:                required if response == "YES_BUT"
        """
        if response == "YES_BUT" and not qualifier:
            raise OFPProtocolError("qualifier is required for YES_BUT responses")

        if self._state.state != State.HYPOTHESIS_READY:
            raise OFPProtocolError(
                f"send_confirmation() called in invalid state: {self._state.state}"
            )

        self._state.state = State.AWAITING_CONFIRM

        ev = ConfirmationReceived(
            session_id=self._sid,
            confirmation_target_type=confirmation_target_type,
            confirmation_target_id=confirmation_target_id,
            response=response,
            qualifier_text=qualifier,
        )
        yield self._emit(ev)
        yield from self._handle_confirmation(response, qualifier)

    def confirm_goal_preview(self, preview_id: str) -> Iterator[dict]:
        if self._state.state != State.GOAL_PREVIEW:
            raise OFPProtocolError(f"Not in GOAL_PREVIEW state: {self._state.state}")

        yield self._emit(GoalPreviewConfirmed(
            session_id=self._sid,
            preview_id=preview_id,
            lock_id=self._state.lock_id,
        ))
        yield from self._authorize_execution()

    def reject_goal_preview(self, preview_id: str, reason: str = "WRONG_GOAL") -> Iterator[dict]:
        if self._state.state != State.GOAL_PREVIEW:
            raise OFPProtocolError(f"Not in GOAL_PREVIEW state: {self._state.state}")

        self._state.locked_goal = None
        self._state.lock_id = None

        yield self._emit(GoalPreviewRejected(
            session_id=self._sid,
            preview_id=preview_id,
            lock_id=self._state.lock_id,
            reason=reason,
        ))
        yield from self._restart_exploration("user_reset")

    def reset(self, reason: str = "explicit_reset") -> Iterator[dict]:
        yield self._emit(SessionReset(session_id=self._sid, reason=reason))
        yield from self._emit_olr("RESET")
        self._state.state = State.RESET

    # ── Internal state machine ─────────────────────────────────────────────────

    def _start_session(self, user_message: str) -> Iterator[dict]:
        yield self._emit(SessionStarted(
            session_id=self._sid,
            user_id=self._state.user_id,
            threshold=self._state.threshold,
        ))
        yield from self._restart_exploration("initial_input")
        yield from self._continue_exploration(user_message)

    def _continue_exploration(self, user_message: str) -> Iterator[dict]:
        # Delegate to LLM backend to generate a hypothesis
        result = self._llm.generate_hypothesis(self._state)
        hypothesis_id = self._state.next_hypothesis_id()
        hypothesis_text = result["hypothesis_text"]
        llm_confidence = result.get("llm_confidence", 0.0)

        self._state.current_hypothesis_text = hypothesis_text

        yield self._emit(HypothesisGenerated(
            session_id=self._sid,
            hypothesis_id=hypothesis_id,
            hypothesis_text=hypothesis_text,
            hypothesis_version=self._state.hypothesis_version,
            llm_confidence=llm_confidence,
        ))
        yield self._emit(HypothesisReady(
            session_id=self._sid,
            hypothesis_id=hypothesis_id,
            hypothesis_text=hypothesis_text,
            confidence_band=self._band(llm_confidence),
        ))
        self._state.state = State.HYPOTHESIS_READY

    def _handle_confirmation(self, response: str, qualifier: Optional[str]) -> Iterator[dict]:
        # Record every confirmation in the hypothesis_path for the OLR
        self._state.hypothesis_path.append({
            "version": self._state.hypothesis_version,
            "hypothesis_text": self._state.current_hypothesis_text or "",
            "response": response,
            "qualifier": qualifier,
        })

        if response == "YES":
            yield from self._evaluate_confidence()
        elif response in ("NO", "NOT_SURE"):
            yield from self._restart_exploration(
                "hypothesis_rejected_3x" if self._state.rejection_count >= 2
                else "hypothesis_rejected"
            )
        elif response == "YES_BUT":
            self._state.yes_but_count += 1
            self._state.confirmed_qualifiers.append(qualifier)
            yield from self._handle_yes_but(qualifier)

    def _evaluate_confidence(self) -> Iterator[dict]:
        self._state.state = State.CONFIDENCE_EVAL
        scores = self._confidence.evaluate(self._state)
        llm_conf = scores.get("llm_confidence", 0.0)
        proto_conf = scores.get("protocol_confidence", 0.0)
        final = 0.4 * llm_conf + 0.6 * proto_conf
        met = final >= self._state.threshold

        ev = ConfidenceEvaluated(
            session_id=self._sid,
            hypothesis_id=self._state.current_hypothesis_id,
            llm_confidence=llm_conf,
            protocol_confidence=proto_conf,
            final_confidence=final,
            threshold=self._state.threshold,
            threshold_met=met,
        )
        yield self._emit(ev)

        if met:
            yield from self._lock_goal(final)
        else:
            yield from self._restart_exploration("low_confidence")

    def _handle_yes_but(self, qualifier: str) -> Iterator[dict]:
        yield self._emit(GoalRefinementStarted(
            session_id=self._sid,
            hypothesis_id=self._state.current_hypothesis_id,
            qualifier=qualifier,
            yes_but_count=self._state.yes_but_count,
        ))
        self._state.state = State.GOAL_REFINEMENT

        if self._state.yes_but_count >= 3:
            summary_id = str(uuid.uuid4())
            self._state.current_summary_id = summary_id
            # Build a convergence summary from all qualifiers
            summary_text = self._build_composite_summary()
            ev = CompositeSummaryReady(
                session_id=self._sid,
                summary_id=summary_id,
                summary_text=summary_text,
                qualifiers=list(self._state.confirmed_qualifiers),
            )
            yield self._emit(ev)
            self._state.state = State.HYPOTHESIS_READY
        else:
            # Generate a new scoped hypothesis from the qualifier
            self._state.state = State.EXPLORATION_A

    def _build_composite_summary(self) -> str:
        qualifiers_text = "; ".join(self._state.confirmed_qualifiers)
        base = self._state.current_hypothesis_text or "your goal"
        return f"You confirmed the overall direction of '{base}', with these requirements: {qualifiers_text}. Is this the complete picture?"

    def _lock_goal(self, final_confidence: float) -> Iterator[dict]:
        self._state.state = State.GOAL_LOCKED
        lock_id = str(uuid.uuid4())
        self._state.lock_id = lock_id
        self._state.locked_goal = self._state.current_hypothesis_text

        yield self._emit(GoalLockConfirmed(
            session_id=self._sid,
            lock_id=lock_id,
            hypothesis_id=self._state.current_hypothesis_id,
            locked_goal=self._state.locked_goal,
            final_confidence=final_confidence,
        ))
        yield from self._emit_goal_preview()

    def _emit_goal_preview(self) -> Iterator[dict]:
        self._state.state = State.GOAL_PREVIEW
        preview_id = str(uuid.uuid4())
        self._state.current_preview_id = preview_id

        yield self._emit(GoalPreviewReady(
            session_id=self._sid,
            preview_id=preview_id,
            lock_id=self._state.lock_id,
            goal=self._state.locked_goal,
            success_criteria="",   # set by implementation
            constraints=list(self._state.confirmed_qualifiers),
            non_goals=[],
        ))

    def _authorize_execution(self) -> Iterator[dict]:
        self._state.state = State.EXECUTE

        yield self._emit(ExecutionAuthorized(
            session_id=self._sid,
            lock_id=self._state.lock_id,
            locked_goal=self._state.locked_goal,
            success_criteria="",
            constraints=list(self._state.confirmed_qualifiers),
            non_goals=[],
        ))
        yield from self._emit_olr("EXECUTION_AUTHORIZED")

    def _restart_exploration(self, reason: str) -> Iterator[dict]:
        self._state.state = State.EXPLORATION_A
        yield self._emit(ExplorationStarted(
            session_id=self._sid,
            phase="A",
            reason=reason,
        ))

    def _emit_olr(self, end_reason: str) -> Iterator[dict]:
        self._state.state = State.TERMINAL
        record = self._state.build_olr(end_reason)
        ev = OLREmitted(session_id=self._sid, record=record)
        yield self._emit(ev)
        if self._memory_adapter and hasattr(self._memory_adapter, "on_olr_emitted"):
            self._memory_adapter.on_olr_emitted(record)

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _emit(self, event: OFPEvent) -> dict:
        d = event.to_dict()
        self._state.events_emitted.append(d)
        return d

    @staticmethod
    def _band(confidence: float) -> str:
        if confidence >= 0.8:
            return "HIGH"
        elif confidence >= 0.5:
            return "MEDIUM"
        return "LOW"


class OFPProtocolError(Exception):
    """Raised when an action violates the OFP state machine."""
