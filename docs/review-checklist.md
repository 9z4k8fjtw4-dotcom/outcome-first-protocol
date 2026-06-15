# Review Checklist

## Purpose

This checklist is used to evaluate any OFP implementation, session transcript, or design artifact for protocol compliance and quality. It is organized by phase and concern. Any "No" answer is a finding that must be addressed before the implementation is considered compliant.

---

## Section 1: Protocol Philosophy Compliance

These checks verify that the implementation honors the foundational constraints of OFP.

| # | Check | Pass / Fail |
|---|---|---|
| 1.1 | The system never presents the user with a numbered or bulleted list of goal options | |
| 1.2 | The system never asks an open-ended question about the user's goal ("what do you want?") | |
| 1.3 | Every goal-discovery question the system asks can be answered with yes, no, or a qualifier | |
| 1.4 | Internal protocol terms (Outcome Hypothesis, Goal Lock, Confidence Score) are never shown to the user | |
| 1.5 | The system makes its guess first; the user only confirms or corrects | |
| 1.6 | Execution never begins without an explicitly confirmed Goal Preview | |
| 1.7 | The system cannot lock a goal unilaterally — user confirmation is always required | |

---

## Section 2: Exploration Mode

| # | Check | Pass / Fail |
|---|---|---|
| 2.1 | Exploration Mode is entered when user input is ambiguous or very vague | |
| 2.2 | Phase A (Goal Abstraction) runs before Phase B (Goal Decomposition) | |
| 2.3 | All Exploration questions are binary (yes/no format) | |
| 2.4 | Exploration exits when the **system** determines it can generate a stable hypothesis — not when the user says yes | |
| 2.5 | Each Exploration phase has a maximum cycle limit (default: 3) before escalation | |
| 2.6 | The Minimum Foothold Question is only used as a last resort (after all other Exploration paths are exhausted) | |
| 2.7 | The Minimum Foothold Question targets the single highest-leverage unknown dimension | |
| 2.8 | "Not Sure" from the user causes a return to Exploration Phase A (not Phase B) | |

---

## Section 3: Outcome Hypothesis Quality

For each hypothesis generated in the session:

| # | Check | Pass / Fail |
|---|---|---|
| 3.1 | The hypothesis is stated as an Outcome (what success looks like) — not as a task or method | |
| 3.2 | The hypothesis contains exactly one primary goal (no compound "X and Y" hypotheses) | |
| 3.3 | The hypothesis is specific enough for the user to evaluate with a yes/no | |
| 3.4 | The hypothesis is not a rephrasing of the user's literal input | |
| 3.5 | Very Low confidence hypotheses (< 0.40) are suppressed and not shown to the user | |
| 3.6 | No hypothesis is regenerated that was previously rejected in this session | |
| 3.7 | The hypothesis is presented in natural language with no protocol jargon | |
| 3.8 | The confirmation question is binary and neutral (does not prime the user toward yes) | |

---

## Section 4: Confirmation Loop

| # | Check | Pass / Fail |
|---|---|---|
| 4.1 | The system handles all four response types: Yes, No, Not Sure, Yes But | |
| 4.2 | "No" causes a return to Exploration (not a re-presentation of the same hypothesis) | |
| 4.3 | "Not Sure" causes a return to Exploration Phase A | |
| 4.4 | After three consecutive "No" responses, the system returns to Exploration (not a fourth hypothesis) | |
| 4.5 | The system never asks "why not?" after a "No" | |
| 4.6 | "Yes, But" enters Goal Refinement — it does not trigger Goal Lock | |
| 4.7 | The confirmed portion of a "Yes, But" response is locked and not re-hypothesized | |
| 4.8 | "Yes, But" depth is capped at 3 before forcing a Composite Confirmation Summary; on confirmation, the standard Goal Lock → Goal Preview path runs (Goal Lock is never bypassed) | |

---

## Section 5: Confidence Model

| # | Check | Pass / Fail |
|---|---|---|
| 5.1 | Final Confidence is computed as 0.4 × LLM Confidence + 0.6 × Protocol Confidence | |
| 5.2 | Protocol Confidence is calculated from observable session signals (not estimated) | |
| 5.3 | The six Protocol Confidence signals are tracked per session: confirmation rounds, revision count, yes-but count, contradiction count, hypothesis rejection count, and historical consistency | |
| 5.4 | A divergence of > 0.40 between LLM and Protocol confidence triggers additional scrutiny (Protocol takes precedence) | |
| 5.5 | The confidence score is never shown to the user | |
| 5.6 | The confidence threshold is configurable by the implementor | |
| 5.7 | A threshold of 0.0 or 1.0 is flagged as invalid or strongly discouraged | |

---

## Section 6: Goal Lock

| # | Check | Pass / Fail |
|---|---|---|
| 6.1 | Goal Lock requires BOTH user confirmation AND Final Confidence ≥ Threshold | |
| 6.2 | The system withholds Goal Lock if Final Confidence is below threshold, even if the user said "yes" | |
| 6.3 | When the system withholds lock, it continues the confirmation cycle naturally — it does not explain the confidence score to the user | |
| 6.4 | A Goal Lock record is created with all required fields (see Schemas) | |
| 6.5 | Goal Lock does not authorize execution — it only triggers Goal Preview | |
| 6.6 | Goal Lock can be invalidated if the user rejects the Goal Preview | |

---

## Section 7: Goal Preview

| # | Check | Pass / Fail |
|---|---|---|
| 7.1 | Goal Preview is mandatory — there is no code path to execution that bypasses it | |
| 7.2 | Goal Preview contains all four required elements: Goal, Success Criteria, Constraints, Non-Goals | |
| 7.3 | All qualifiers resolved during "Yes, But" cycles appear in the Constraints section | |
| 7.4 | The Non-Goals section explicitly excludes items that were explored but not confirmed | |
| 7.5 | Goal Preview rejection does not invalidate the entire session — confirmed elements are preserved | |
| 7.6 | After Goal Preview rejection, the system returns to Hypothesis generation with preserved context | |
| 7.7 | Execution is only authorized after the user explicitly confirms the Goal Preview | |

---

## Section 8: Boundary Condition Handling

| # | Check | Pass / Fail |
|---|---|---|
| 8.1 | The session handles empty or null user input without crashing | |
| 8.2 | Extremely vague input ("help," "I don't know") enters Exploration Mode — no hypothesis is generated immediately | |
| 8.3 | Session abandonment preserves state for resume | |
| 8.4 | Goal change mid-session triggers an explicit revision ceremony — confirmed goals are not silently discarded | |
| 8.5 | Contradictory qualifiers are detected and surfaced to the user for resolution | |
| 8.6 | Session Reset is available as a last resort after all other resolution mechanisms fail | |
| 8.7 | Session Reset preserves data for OutcomeLearningRecord (session data is not deleted) | |

---

## Section 9: Data and Schemas

| # | Check | Pass / Fail |
|---|---|---|
| 9.1 | Every session produces a Session record with all required fields | |
| 9.2 | Every hypothesis generated is stored with its version number, confidence scores, and response | |
| 9.3 | All four ConfirmationResponse types are handled and stored | |
| 9.4 | A GoalLock record is created when Goal Lock is issued | |
| 9.5 | A GoalPreview record is created for every Goal Preview presented | |
| 9.6 | A OutcomeLearningRecord is created at session end, whether or not Goal Lock was achieved | |
| 9.7 | Rejected hypotheses are preserved in the session record (not deleted) | |
| 9.8 | Protocol signals (ProtocolSignals) are captured at each confirmation event | |

---

## Section 10: Open Source / Protocol Portability

| # | Check | Pass / Fail |
|---|---|---|
| 10.1 | The implementation is not tied to a specific AI model or vendor | |
| 10.2 | The same protocol behavior can be produced with at least two different underlying models | |
| 10.3 | The state machine transitions are deterministic given the same inputs | |
| 10.4 | The confidence threshold is a configuration parameter — not hardcoded | |
| 10.5 | The protocol can be implemented without a proprietary framework | |
| 10.6 | A developer unfamiliar with OFP can understand the core flow from the state machine diagram alone | |
| 10.7 | The one-sentence description accurately describes what a user experiences | |

---

## Section 11: MVP Scope Enforcement

| # | Check | Pass / Fail |
|---|---|---|
| 11.1 | The implementation does NOT use cross-session UOM data to influence hypothesis generation | |
| 11.2 | The implementation does NOT store long-term user memory beyond OutcomeLearningRecord | |
| 11.3 | The implementation does NOT execute tasks — it only authorizes execution | |
| 11.4 | The implementation does NOT support multi-goal sessions | |
| 11.5 | The implementation does NOT show confidence scores to users | |
| 11.6 | The implementation does NOT offer goal templates or preset options | |

---

## Design Review Questions

Use these questions when reviewing a proposed design or new feature against OFP philosophy:

1. **Does this require the user to select from a list?** If yes, it violates the protocol.
2. **Does this allow execution before Goal Preview confirmation?** If yes, it violates the protocol.
3. **Does this bypass user confirmation for Goal Lock?** If yes, it violates the protocol.
4. **Does this introduce cross-session behavior into MVP?** If yes, it's out of scope.
5. **Can this be explained with the single-sentence description?** If not, question whether it belongs in OFP.
6. **Does this add complexity without enabling the core validation hypothesis?** If yes, defer it.
7. **Is this something the downstream execution system should handle?** If yes, don't put it in OFP.

---

## Scoring

| Score | Interpretation |
|---|---|
| All Pass | Implementation is compliant with OFP MVP spec |
| 1–3 Fail in Sections 1–7 | Core protocol violations — must fix before shipping |
| Fail in Section 8 only | Boundary conditions incomplete — acceptable for first prototype; fix before v1 |
| Fail in Section 9 only | Data schema gaps — acceptable for prototype if state machine is correct |
| Fail in Section 10 | Portability gaps — acceptable for MVP if one model works; fix before open-source release |
| Fail in Section 11 | Scope creep — defer the failing features to v2 |
