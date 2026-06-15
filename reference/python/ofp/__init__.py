"""
OFP Reference Implementation — Python

This is the canonical minimal implementation of the Outcome First Protocol.
It is intentionally minimal: correct event ordering, state machine fidelity,
and conformance test support. Production implementations may extend it.

Usage:
    from ofp import OFPSession

    session = OFPSession(user_id="u1", threshold=0.75)
    for event in session.process("I want to start a brand"):
        if event["type"] == "hypothesis_ready":
            session.send_confirmation(
                confirmation_target_type="HYPOTHESIS",
                confirmation_target_id=event["hypothesis_id"],
                response="YES"
            )
        elif event["type"] == "goal_preview_ready":
            session.confirm_goal_preview(event["preview_id"])
        elif event["type"] == "execution_authorized":
            run_your_agent(event["locked_goal"])
"""

from .core import OFPSession
from .events import OFPEvent

__all__ = ["OFPSession", "OFPEvent"]
__version__ = "0.1.0"
