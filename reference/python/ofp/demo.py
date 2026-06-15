"""
OFP demo with fake backends — runs a complete happy-path session.

Usage:
    python -m ofp.demo
    ofp demo
    ofp demo --input "I want to build a product"
"""

from __future__ import annotations
from ofp.core import OFPSession, OFPSessionState


class FakeLLMBackend:
    """Deterministic fake backend for demos and conformance tests."""

    HYPOTHESES = [
        "I think your real goal is to build a brand identity from scratch. Is that right?",
        "I think your real goal is to establish a brand presence in a specific market. Is that right?",
        "I think your real goal is to launch a brand in the clothing industry. Is that right?",
    ]

    def __init__(self):
        self._call_count = 0

    def generate_hypothesis(self, session_state: OFPSessionState) -> dict:
        text = self.HYPOTHESES[min(self._call_count, len(self.HYPOTHESES) - 1)]
        self._call_count += 1
        return {"hypothesis_text": text, "llm_confidence": 0.72}


class FakeConfidenceBackend:
    """Always returns confidence above threshold for demo purposes."""

    def evaluate(self, session_state: OFPSessionState) -> dict:
        return {
            "llm_confidence": 0.72,
            "protocol_confidence": 0.82,
        }


def run_demo(user_message: str = "I want to start a brand"):
    print("=" * 60)
    print("OFP Demo Session")
    print(f'User: "{user_message}"')
    print("=" * 60)

    session = OFPSession(
        user_id="demo-user",
        threshold=0.75,
        llm_backend=FakeLLMBackend(),
        confidence_backend=FakeConfidenceBackend(),
    )

    pending_hypothesis = None
    pending_preview = None

    def handle_events(event_iter):
        nonlocal pending_hypothesis, pending_preview
        for event in event_iter:
            etype = event["type"]
            print(f"\n  EVENT: {etype}")

            if etype == "hypothesis_ready":
                pending_hypothesis = event
                print(f'  → OFP asks: "{event["hypothesis_text"]}"')

            elif etype == "confidence_evaluated":
                conf = event["final_confidence"]
                met = event["threshold_met"]
                print(f"  → confidence={conf:.2f}  threshold_met={met}")

            elif etype == "goal_lock_confirmed":
                print(f'  → Goal locked: "{event["locked_goal"]}"')

            elif etype == "goal_preview_ready":
                pending_preview = event
                print(f'  → Goal Preview:')
                print(f'      Goal:     {event["goal"]}')
                print(f'      Criteria: {event["success_criteria"] or "(implementation-defined)"}')
                print(f'      Bounds:   {event["constraints"]}')

            elif etype == "execution_authorized":
                print(f'  → EXECUTION AUTHORIZED')
                print(f'      Goal: {event["locked_goal"]}')

            elif etype == "olr_emitted":
                record = event["record"]
                print(f'  → OLR emitted  end_reason={record["end_reason"]}')
                print(f'      hypothesis_path entries: {len(record["hypothesis_path"])}')

    # Step 1: Submit user message
    handle_events(session.process(user_message))

    # Step 2: Confirm hypothesis (simulating user saying YES)
    if pending_hypothesis:
        print('\n[Demo: user says "yes"]')
        gen = session.send_confirmation(
            confirmation_target_type="HYPOTHESIS",
            confirmation_target_id=pending_hypothesis["hypothesis_id"],
            response="YES",
        )
        handle_events(gen)

    # Step 3: Confirm goal preview
    if pending_preview:
        print('\n[Demo: user confirms Goal Preview]')
        gen = session.confirm_goal_preview(pending_preview["preview_id"])
        handle_events(gen)

    print("\n" + "=" * 60)
    print("Demo complete. All events above represent a compliant OFP session.")
    print('Run "ofp conformance run spec/conformance/" to validate your implementation.')


if __name__ == "__main__":
    run_demo()
