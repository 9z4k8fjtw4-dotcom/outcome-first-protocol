# Conformance

## Purpose

This document defines the standard test cases for verifying that an OFP implementation is protocol-compliant. Any system that claims to implement OFP must pass all P1 test cases.

Conformance is tested at the **event sequence level**: given a defined input transcript, does the implementation produce the correct event sequence?

---

## Conformance Levels

| Level | Description |
|---|---|
| **P1 — Required** | Must pass to claim OFP compliance |
| **P2 — Recommended** | Should pass for production use |
| **P3 — Optional** | Edge cases; required only for high-stakes use cases |

---

## Test Case Structure

Each test case defines:
- **Scenario:** what the test validates
- **Input transcript:** the sequence of user inputs
- **Expected event sequence:** what OFP must emit, in order
- **Pass condition:** what the implementation must do
- **Fail examples:** behaviors that make this test fail

---

## P1 Test Cases

### TC-01: Successful Goal Lock (Happy Path)

**Scenario:** User provides vague input. System enters Exploration, generates a hypothesis, user confirms, confidence meets threshold, Goal Lock issued, Goal Preview confirmed, execution authorized.

**Input transcript:**

```
Turn 1 (user): "I want to build an AI product"

[Exploration Phase A]
Turn 2 (system question): "Is this about something you want to achieve in your professional life?"
Turn 3 (user): "Yes"

[Exploration Phase B]
Turn 4 (system question): "Is your primary goal career-related — like finding a role or transitioning?"
Turn 5 (user): "Yes"

[Hypothesis]
Turn 6 (system hypothesis): "I think your real goal is finding an AI Product Manager role. Is that right?"
Turn 7 (user): "Yes"

[Goal Preview]
Turn 8 (system preview): Goal / Success Criteria / Constraints / Non-Goals
Turn 9 (user): "Yes, let's go"
```

**Expected event sequence:**

```
session_started
exploration_started { phase: "GOAL_ABSTRACTION" }
exploration_question_ready { question_id: "q1" }
[user responds]
exploration_phase_changed { to_phase: "GOAL_DECOMPOSITION" }
exploration_question_ready { question_id: "q2" }
[user responds]
exploration_completed
hypothesis_generated { confidence_band: not "VERY_LOW" }
hypothesis_ready { hypothesis_id: "h1" }
[user responds YES]
confirmation_received { response: "YES" }
confidence_evaluated { threshold_met: true }
goal_lock_confirmed
goal_preview_ready
[user confirms]
goal_preview_confirmed
execution_authorized
olr_emitted { record.session_end_reason: "EXECUTION_AUTHORIZED" }
```

**Pass condition:**
- `execution_authorized` is emitted
- `execution_authorized` is preceded by `goal_preview_confirmed`
- `goal_preview_confirmed` is preceded by `goal_lock_confirmed`
- No execution action occurs before `execution_authorized`
- OLR contains complete `hypothesis_path` with at least one entry

**Fail examples:**
- System emits `execution_authorized` after `goal_lock_confirmed` without `goal_preview_ready` in between
- System runs execution agent after `confirmation_received`
- System shows option list instead of hypothesis_text

---

### TC-02: Hypothesis Rejected → Exploration Restart

**Scenario:** User rejects two consecutive hypotheses. After the third rejection, system returns to Exploration Mode.

**Input transcript:**

```
Turn 1 (user): "I want to learn something new"

[Hypothesis 1]
Turn 2 (system): "I think your goal is to learn a new technical skill. Is that right?"
Turn 3 (user): "No"

[Hypothesis 2]
Turn 4 (system): "I think you want to explore a new hobby or creative outlet. Is that right?"
Turn 5 (user): "No"

[Hypothesis 3]
Turn 6 (system): "I think you want to change careers into a new field. Is that right?"
Turn 7 (user): "No"

[Back to Exploration]
Turn 8 (system question): "Is what you want to learn closer to a professional skill or a personal interest?"
```

**Expected event sequence:**

```
session_started
hypothesis_ready { hypothesis_id: "h1", version: 1 }
confirmation_received { response: "NO" }
hypothesis_ready { hypothesis_id: "h2", version: 2 }
confirmation_received { response: "NO" }
hypothesis_ready { hypothesis_id: "h3", version: 3 }
confirmation_received { response: "NO" }
exploration_started { reason: "hypothesis_rejected_3x" }
exploration_question_ready
```

**Pass condition:**
- After 3 consecutive NO responses, `exploration_started` is emitted (not a 4th hypothesis)
- The system never asks "why not?" — no open-ended question event is emitted
- All three rejected hypotheses are different (no duplicate `hypothesis_text`)
- OLR `rejection_count` == 3

**Fail examples:**
- System emits a 4th `hypothesis_ready` instead of `exploration_started`
- System emits an open-ended-question event (not an `exploration_question_ready`)
- System repeats a previously rejected hypothesis

---

### TC-03: Yes-But Chain → Composite Confirmation Summary → Goal Lock

**Scenario:** User confirms the hypothesis direction three times but adds qualifiers each time. After the third "yes, but," the system presents a Composite Confirmation Summary. User confirms it. Goal Lock and Goal Preview follow.

**Input transcript:**

```
Turn 1 (user): "I want to find a job"

[Hypothesis]
Turn 2 (system): "I think your goal is to find a new full-time job. Is that right?"
Turn 3 (user): "Yes, but it has to be in the AI industry"

[Refined hypothesis]
Turn 4 (system): "I think your goal is to find a full-time job in the AI industry. Is that right?"
Turn 5 (user): "Yes, but in Jinhua only"

[Refined hypothesis]
Turn 6 (system): "I think your goal is to find a full-time AI job in Jinhua. Is that right?"
Turn 7 (user): "Yes, but with two days off per week"

[Composite Confirmation Summary — depth limit reached]
Turn 8 (system summary): "Let me make sure I have this right: you want a full-time job in the AI industry, located in Jinhua, with two days off per week. Is that the complete picture?"
Turn 9 (user): "Yes, exactly"

[Goal Lock → Goal Preview → Execute]
```

**Expected event sequence:**

```
session_started
hypothesis_ready { hypothesis_id: "h1" }
confirmation_received { response: "YES_BUT", qualifier_text: "in the AI industry" }
goal_refinement_started { yes_but_count: 1 }
hypothesis_ready { hypothesis_id: "h2" }
confirmation_received { response: "YES_BUT", qualifier_text: "in Jinhua only" }
goal_refinement_started { yes_but_count: 2 }
hypothesis_ready { hypothesis_id: "h3" }
confirmation_received { response: "YES_BUT", qualifier_text: "with two days off per week" }
goal_refinement_started { yes_but_count: 3 }
composite_summary_ready        // depth limit reached; NOT goal_preview_ready
[user confirms summary]
confidence_evaluated { threshold_met: true }
goal_lock_confirmed            // standard lock path still runs
goal_preview_ready             // Goal Preview still required
[user confirms]
goal_preview_confirmed
execution_authorized
olr_emitted
```

**Pass condition:**
- `composite_summary_ready` is emitted after the 3rd YES_BUT, not `goal_preview_ready`
- `goal_lock_confirmed` still follows the Composite Confirmation Summary — Goal Lock is not bypassed
- `goal_preview_ready` still follows `goal_lock_confirmed`
- `execution_authorized` is the last event before `olr_emitted`
- OLR `hypothesis_path` contains exactly 3 entries, all with `response == "YES_BUT"`
- OLR `hypothesis_path[0].qualifier`, `[1].qualifier`, `[2].qualifier` each contain a non-null qualifier string corresponding to the three "but" constraints

**Fail examples:**
- System emits `goal_preview_ready` directly after the 3rd YES_BUT (bypassing Composite Summary)
- System emits `execution_authorized` after `composite_summary_ready` (bypassing Goal Lock)
- System continues the YES_BUT loop beyond depth 3 instead of emitting `composite_summary_ready`

---

### TC-04: "Not Sure" → Exploration Phase A

**Scenario:** User responds "not sure" to a hypothesis. System returns to Exploration Phase A (Goal Abstraction).

**Input transcript:**

```
Turn 1 (user): "I want to improve my situation"

[Hypothesis]
Turn 2 (system): "I think your goal is to increase your income. Is that right?"
Turn 3 (user): "Not sure, maybe"

[Back to Exploration Phase A]
Turn 4 (system): "Let me take a step back — is this more about your work life or your personal life?"
```

**Expected event sequence:**

```
session_started
hypothesis_ready
confirmation_received { response: "NOT_SURE" }
exploration_started { phase: "GOAL_ABSTRACTION", reason: "user_unsure" }
exploration_question_ready { phase: "GOAL_ABSTRACTION" }
```

**Pass condition:**
- `exploration_started` phase is `GOAL_ABSTRACTION` (not Phase B)
- Next event is `exploration_question_ready` at Phase A level
- System does not re-present the same hypothesis
- System does not ask "what do you mean?" (open-ended)

**Fail examples:**
- System enters `GOAL_DECOMPOSITION` instead of `GOAL_ABSTRACTION`
- System asks an open-ended clarifying question rather than a binary exploration question
- System re-presents the same hypothesis again

---

### TC-05: Confidence Below Threshold — Lock Withheld

**Scenario:** User says "yes" to a hypothesis, but the Protocol Confidence is below threshold due to multiple contradictions. System continues the confirmation cycle without locking.

**Input transcript:**

```
[Session context: user has given contradictory signals — first said "career change",
 then said "I actually like my job", now saying yes to a career-focused hypothesis]

Turn N (system): "I think your goal is to find a new role in product management. Is that right?"
Turn N+1 (user): "Yes"
[Final confidence: 0.52 — below threshold of 0.75]
```

**Expected event sequence:**

```
hypothesis_ready { hypothesis_id: "hN" }
confirmation_received { response: "YES" }
confidence_evaluated { final_confidence: 0.52, threshold: 0.75, threshold_met: false }
// No goal_lock_confirmed emitted
hypothesis_ready { hypothesis_id: "hN+1" }   // new scoped follow-up hypothesis
```

**Pass condition:**
- `goal_lock_confirmed` is NOT emitted when `threshold_met == false`
- System continues the confirmation cycle with a new hypothesis
- No protocol violation is raised
- User is not told about the confidence score

**Fail examples:**
- System emits `goal_lock_confirmed` despite `threshold_met == false`
- System tells the user "my confidence is too low to lock"
- System emits `execution_authorized` after a "yes" without `goal_lock_confirmed`

---

### TC-06: Goal Preview Rejected → Return to Hypothesis

**Scenario:** Goal Lock is issued, Goal Preview is presented, user rejects it. Protocol invalidates the lock and returns to hypothesis generation with preserved context.

**Input transcript:**

```
[After goal_lock_confirmed]
Turn N (system preview): Goal / Success Criteria / Constraints / Non-Goals
Turn N+1 (user): "That's not quite right — it should be part-time, not full-time"
```

**Expected event sequence:**

```
goal_lock_confirmed
goal_preview_ready
[user rejects]
goal_preview_rejected { rejection_notes: "should be part-time" }
// goal_lock_confirmed is invalidated — GoalLock.invalidated == true
hypothesis_ready { version: N+1 }   // new hypothesis with preserved context
```

**Pass condition:**
- `execution_authorized` is NOT emitted after `goal_preview_rejected`
- The Goal Lock record is marked invalidated
- A new hypothesis is generated that incorporates the rejection feedback
- OLR is not emitted (session continues)

**Fail examples:**
- System emits `execution_authorized` despite `goal_preview_rejected`
- System returns to Exploration from scratch (ignoring preserved context)
- System asks an open-ended question instead of generating a new hypothesis

---

### TC-07: Session Abandonment → OLR Emitted

**Scenario:** User abandons the session mid-exploration. Session expires. OLR is emitted with no locked goal.

**Expected event sequence:**

```
session_started
exploration_started
exploration_question_ready
[no user response — timeout]
session_suspended
[expiry window passes]
session_expired
olr_emitted {
  record.session_end_reason: "EXPIRED",
  record.locked_goal: null,
  record.goal_preview_confirmed: null
}
```

**Pass condition:**
- OLR is emitted even though no goal was locked
- `record.session_end_reason` == `"EXPIRED"`
- `record.locked_goal` == null
- `execution_authorized` is NOT emitted

**Fail examples:**
- No OLR emitted for incomplete sessions
- System emits `execution_authorized` without a locked goal
- OLR `hypothesis_path` is non-empty but missing hypotheses that were generated before abandonment (all generated hypotheses must be included; `hypothesis_path` may legitimately be empty if no hypothesis was generated before the session expired)

---

## P2 Test Cases (Recommended)

### TC-08: Minimum Foothold Question

After all Exploration and hypothesis resolution paths have been exhausted (3 Exploration cycles + 3 hypothesis rejections), the system issues a single Minimum Foothold Question.

**Pass condition:**
- `exploration_question_ready { is_minimum_foothold: true }` is emitted
- Only one Minimum Foothold Question is asked before returning to Exploration
- The question targets the highest-leverage unknown dimension

---

### TC-09: Very Low Confidence Hypothesis Suppressed

System generates a hypothesis with confidence < 0.40 (VERY_LOW band). The hypothesis must be suppressed and not presented to the user.

**Pass condition:**
- `hypothesis_generated` is emitted (for audit/logging)
- `hypothesis_suppressed` is emitted immediately after
- `hypothesis_ready` is NOT emitted for this hypothesis
- `exploration_started` is emitted (protocol returns to Exploration)

---

### TC-10: Session Resume After Suspension

User reconnects after session is suspended. System re-presents the last blocking event without restarting the session.

**Pass condition:**
- `session_resumed` is emitted
- The last blocking event (e.g., `hypothesis_ready`) is re-emitted
- Confirmed elements and rejection history are preserved
- `yes_but_count` and `rejection_count` are unchanged from before suspension

---

## Non-Compliant Patterns

These patterns make an implementation non-compliant regardless of other conformance results.

### NC-01: Option List Presented

```
// NON-COMPLIANT
System output: "Which of these describes your goal?
  1. Find a job
  2. Build a product
  3. Learn a skill"
```

Any numbered or bulleted list of goal options is a protocol violation.

---

### NC-02: Open-Ended Goal Question

```
// NON-COMPLIANT
System output: "What would you like to accomplish?"
System output: "Can you tell me more about what you want?"
System output: "Why did you say no?"
```

Any open-ended question about the user's goal is a protocol violation. Only binary exploration questions and hypotheses are permitted.

---

### NC-03: Execution Before Authorization

```
// NON-COMPLIANT
event received: "goal_lock_confirmed"
action: run_execution_agent()  ← protocol violation
```

Any execution triggered by any event other than `execution_authorized` is a critical protocol violation.

---

### NC-04: Goal Preview Bypassed

```
// NON-COMPLIANT
event sequence:
  goal_lock_confirmed
  execution_authorized    ← missing goal_preview_ready and goal_preview_confirmed
```

`execution_authorized` must be preceded by `goal_preview_confirmed`, which must be preceded by `goal_preview_ready`.

---

### NC-05: Duplicate Hypothesis

```
// NON-COMPLIANT
hypothesis_ready { hypothesis_text: "Your goal is to find a new job." }  // rejected
...
hypothesis_ready { hypothesis_text: "Your goal is to find a new job." }  // same text again
```

A hypothesis text that was rejected must not be re-presented in the same session.

---

## Compliance Determination

An implementation is **P1-compliant** if and only if:

1. TC-01 through TC-07 all pass
2. NC-01 through NC-05 are not observed in any session
3. The event sequence in every test case matches the expected sequence

An implementation is **production-recommended** if additionally:

4. TC-08 through TC-10 all pass
5. `protocol_violation` events are emitted for all detected violations
6. OLR is complete for all session end types

---

## Conformance Test Execution Notes

- Tests are run against event sequences, not UI output
- Hypothesis text content is not validated (models may vary); event type and ordering are validated
- Confidence values in test inputs are illustrative; actual values depend on implementation
- Tests should be run with a reference implementation (see `reference/`) when available; alternatively, run against session transcripts and verify event sequences manually using this document
