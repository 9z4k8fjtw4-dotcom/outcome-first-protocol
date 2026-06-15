# OFP Python Reference Implementation

Minimal Python implementation of the Outcome First Protocol.

## Install

From the `reference/python/` directory:

```bash
pip install -e ".[dev]"
```

Requires Python 3.10+ and pip 21.3+. If you get a "editable mode requires setuptools" error, upgrade pip first:

```bash
pip install --upgrade pip
pip install -e ".[dev]"
```

## Run conformance tests

```bash
# From the repo root:
python -m ofp.conformance run spec/conformance/

# Or using the CLI (after install):
ofp conformance run spec/conformance/
```

## Run the demo

```bash
python -m ofp.demo
# or: ofp demo
# or: ofp demo --input "I want to build a product"
```

## Validate a session event log

```bash
python -m ofp.conformance validate my-session-events.json
```

## Integrate

```python
from ofp import OFPSession

class MyLLMBackend:
    def generate_hypothesis(self, session_state) -> dict:
        # Call your LLM here
        return {
            "hypothesis_text": "I think your real goal is X. Is that right?",
            "llm_confidence": 0.72,
        }

class MyConfidenceBackend:
    def evaluate(self, session_state) -> dict:
        return {
            "llm_confidence": 0.72,
            "protocol_confidence": 0.80,  # computed from session signals
        }

session = OFPSession(
    user_id="u1",
    threshold=0.75,
    llm_backend=MyLLMBackend(),
    confidence_backend=MyConfidenceBackend(),
)

for event in session.process("I want to start a brand"):
    if event["type"] == "hypothesis_ready":
        # Show event["hypothesis_text"] to the user
        response, qualifier = get_user_response()
        for e in session.send_confirmation(
            confirmation_target_type="HYPOTHESIS",
            confirmation_target_id=event["hypothesis_id"],
            response=response,
            qualifier=qualifier,
        ):
            handle(e)

    elif event["type"] == "composite_summary_ready":
        # Show event["summary_text"] to the user
        response, qualifier = get_user_response()
        for e in session.send_confirmation(
            confirmation_target_type="COMPOSITE_SUMMARY",
            confirmation_target_id=event["summary_id"],
            response=response,
            qualifier=qualifier,
        ):
            handle(e)

    elif event["type"] == "goal_preview_ready":
        if user_confirms_preview(event):
            for e in session.confirm_goal_preview(event["preview_id"]):
                handle(e)
        else:
            for e in session.reject_goal_preview(event["preview_id"]):
                handle(e)

    elif event["type"] == "execution_authorized":
        run_your_agent(
            goal=event["locked_goal"],
            success_criteria=event["success_criteria"],
            constraints=event["constraints"],
            non_goals=event["non_goals"],
        )
```

## Backend protocol

### LLMBackend

```python
class LLMBackend:
    def generate_hypothesis(self, session_state: OFPSessionState) -> dict:
        """
        Returns:
            hypothesis_text: str   — natural language proposition
            llm_confidence:  float — 0.0 to 1.0
        """
```

### ConfidenceBackend

```python
class ConfidenceBackend:
    def evaluate(self, session_state: OFPSessionState) -> dict:
        """
        Returns:
            llm_confidence:      float  — raw model confidence
            protocol_confidence: float  — computed from session signals

        Protocol confidence signals:
            - confirmation_rounds (positive)
            - revision_count (positive up to a point)
            - yes_but_count (negative)
            - contradiction_count (negative)
            - directional_consistency (positive)

        Final confidence = 0.4 * llm_confidence + 0.6 * protocol_confidence
        """
```

## What this implementation does NOT do

- Does not call any LLM (wire in your own via LLMBackend)
- Does not store anything (wire in a Memory Adapter via `memory_adapter=`)
- Does not implement UOM (ecosystem adapter, not OFP Core)
- Does not execute anything (OFP ends at `execution_authorized`)
