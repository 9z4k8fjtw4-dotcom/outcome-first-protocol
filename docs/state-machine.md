# State Machine

## Overview

The OFP state machine governs the complete lifecycle of a goal discovery session — from initial user input through Goal Preview confirmation. Every transition is driven by a defined event and may be guarded by a condition.

The machine is deterministic. Given the same state and the same event, the same transition always occurs.

---

## State Diagram (ASCII)

```
                        ┌─────────┐
                        │  IDLE   │
                        └────┬────┘
                             │ input_received
                             ▼
              ┌──────────────────────────────┐
              │         EXPLORATION          │
              │                              │
              │   ┌──────────────────────┐   │
              │   │  GOAL_ABSTRACTION    │◄──┼── hypothesis_rejected (×3)
              │   │  (Phase A)           │   │   not_sure
              │   └──────────┬───────────┘   │   no_after_lock
              │              │ direction_clear│
              │              ▼               │
              │   ┌──────────────────────┐   │
              │   │  GOAL_DECOMPOSITION  │   │
              │   │  (Phase B)           │   │
              │   └──────────┬───────────┘   │
              │              │               │
              └──────────────┼───────────────┘
                             │ stable_hypothesis_generated
                             ▼
                  ┌──────────────────────┐
                  │  HYPOTHESIS_READY    │
                  └──────────┬───────────┘
                             │ hypothesis_presented
                             ▼
                  ┌──────────────────────┐
         ┌────── │ AWAITING_CONFIRMATION │ ◄──────────────────┐
         │       └──────────┬───────────┘                     │
         │                  │                                  │
    ┌────┘      ┌───────────┼────────────┐                    │
    │ no        │ yes       │ not_sure   │ yes_but             │
    │           ▼           ▼            ▼                     │
    │   ┌──────────────┐ ┌───────────┐ ┌─────────────────┐   │
    │   │  CONFIDENCE_ │ │EXPLORATION│ │ GOAL_REFINEMENT  │   │
    │   │  EVALUATION  │ │(Phase A)  │ │                  │   │
    │   └──────┬───────┘ └───────────┘ └────────┬─────────┘   │
    │          │                                 │             │
    │    ┌─────┴─────┐                 qualifier_resolved      │
    │    │           │                           │             │
    │  ≥ threshold  < threshold                  └────────────►│
    │    │           │                     (back to hypothesis) │
    │    ▼           │                                         │
    │ ┌─────────┐    └──────────────────────────────────────►  │
    │ │  GOAL_  │                   (continue confirmation)
    │ │ LOCKED  │
    │ └────┬────┘
    │      │ goal_locked
    │      ▼
    │ ┌─────────────┐
    │ │    GOAL_    │
    │ │   PREVIEW   │
    │ └──────┬──────┘
    │        │
    │   ┌────┴────────┐
    │   │             │
    │ accepted      rejected
    │   │             │
    │   ▼             ▼
    │ ┌──────────┐  ┌─────────────────┐
    │ │ EXECUTE  │  │ HYPOTHESIS_READY │  (with preserved context)
    │ └──────────┘  └─────────────────┘
    │
    └──────────────────────────────► (EXPLORATION if rejected ×3)
```

---

## States

### IDLE
The session has not yet begun, or has been reset.

**Entry:** Session created, or Session Reset triggered.
**Exit:** User provides any input.
**Entry actions:** Initialize session record. Clear all session state.

---

### EXPLORATION
The system is gathering signal to enable hypothesis generation. Exploration contains two sub-states.

**Entry conditions:**
- User input is received from IDLE, OR
- A hypothesis has been rejected three consecutive times, OR
- User responded "not sure" to a hypothesis, OR
- A Goal Preview was rejected and context is insufficient for hypothesis regeneration

**Exit condition:** The system can generate a stable Outcome Hypothesis (consecutive inference passes converge). This is a system-determined condition, not a user action.

#### Sub-state: GOAL_ABSTRACTION (Phase A)
The system moves upward in goal abstraction space. Binary questions target the broadest useful distinctions.

Examples of abstraction-level questions:
- Professional outcome vs. personal outcome
- Problem resolution vs. opportunity pursuit
- Short-term vs. long-term objective

**Exit to GOAL_DECOMPOSITION:** The broad direction has been confirmed and the system needs specifics.

#### Sub-state: GOAL_DECOMPOSITION (Phase B)
The system moves downward to resolve specific dimensions within the confirmed direction.

Examples of decomposition-level questions:
- Location dimension
- Timeline dimension
- Quality/constraint dimension
- Stakeholder dimension

**Exit to HYPOTHESIS_READY:** Sufficient dimensions have been resolved for a stable hypothesis.

**Internal time limit:** Each sub-state has a maximum of 3 question cycles before escalating (see Boundary Conditions).

---

### HYPOTHESIS_READY
The system has generated a hypothesis with confidence ≥ 0.40 and is preparing to present it.

**Entry:** Exploration exits with stable hypothesis, OR Goal Refinement produces an updated hypothesis.
**Exit:** Hypothesis is presented to user (immediately).
**Entry actions:**
- Compute Final Confidence score
- Check hypothesis against session rejection history (no duplicates)
- If confidence < 0.40: return to Exploration, do not exit this state
- Log hypothesis to session record with version number

---

### AWAITING_CONFIRMATION
The hypothesis has been presented. The system is waiting for the user's response.

**Entry:** Hypothesis presented.
**Exit:** User responds with yes, no, not_sure, or yes_but.
**Timeout:** If user does not respond, session enters a suspended state (preserved for resume). Not an error state.

---

### CONFIDENCE_EVALUATION
An intermediate state entered when the user says "yes." The system evaluates whether Goal Lock conditions are met.

**Entry:** User responds "yes" to a hypothesis.
**Duration:** Instantaneous (no user-visible state).
**Exit to GOAL_LOCKED:** Final Confidence ≥ Threshold.
**Exit to AWAITING_CONFIRMATION:** Final Confidence < Threshold (with a refined follow-up hypothesis generated).
**Exit actions (if returning to AWAITING_CONFIRMATION):** Generate scoped follow-up hypothesis targeting the lowest-confidence dimension.

---

### GOAL_REFINEMENT
The user has confirmed the hypothesis direction but added a qualifier ("yes, but..."). The system is processing the qualifier and generating an updated hypothesis.

**Entry:** User responds "yes, but..." to a hypothesis.
**Actions:**
- Lock the confirmed portion of the hypothesis
- Extract the qualifier
- Increment yes_but counter in session state
- If yes_but counter > 3: assemble a Composite Confirmation Summary from all confirmed elements and qualifiers; present to user for a single clean confirmation; on confirmation, run CONFIDENCE_EVALUATION → GOAL_LOCKED → GOAL_PREVIEW (the standard lock path is never bypassed)
- Otherwise: generate scoped hypothesis for the qualifier
- Return to HYPOTHESIS_READY

---

### GOAL_LOCKED
All Goal Lock conditions have been met. The goal is formally locked.

**Entry conditions:**
- User has confirmed ("yes" or resolved all "yes, but" qualifiers)
- Final Confidence ≥ configured threshold

**Entry actions:**
- Create Goal Lock record
- Record timestamp, session ID, confidence components, locked goal text
- Move immediately to GOAL_PREVIEW (no user action required)

**Duration:** Instantaneous (passes to GOAL_PREVIEW immediately).

---

### GOAL_PREVIEW
The locked goal is presented to the user as a structured summary before execution is authorized.

**Entry:** GOAL_LOCKED state reached.
**Presented content:**
- Goal (confirmed Outcome in plain language)
- Success criteria
- Confirmed constraints (from all "yes, but" qualifiers)
- Non-goals (what is explicitly out of scope)
- Confirmation prompt

**Exit to EXECUTE:** User confirms Goal Preview.
**Exit to HYPOTHESIS_READY:** User rejects Goal Preview (preserved confirmed elements serve as context for regeneration).

---

### EXECUTE
The goal has been confirmed through Goal Preview. Execution is authorized. OFP's role ends here.

**Entry:** User confirms Goal Preview.
**Actions:**
- Finalize session record (mark execution_authorized: true)
- Emit execution_authorized event with locked goal payload for downstream execution system
- OFP session is complete

**OFP does not participate in execution.** The locked goal is handed off to whatever system or agent handles task execution. OFP's state machine terminates at EXECUTE.

---

### SUSPENDED
The user has not responded for a protocol-defined timeout period (implementation-defined, typically 5-30 minutes depending on context).

**Entry:** Timeout while in AWAITING_CONFIRMATION or GOAL_PREVIEW.
**Exit:** User resumes session. System presents session context summary.
**Session state:** Fully preserved.

---

### RESET
The session is being reset after all resolution mechanisms have failed (see Boundary Conditions).

**Entry:** Session Reset triggered.
**Actions:** Preserve session data for minimal UOM seeding. Clear active session state.
**Exit:** Immediately transition to IDLE.

---

## Events

| Event | Source | Description |
|---|---|---|
| `input_received` | User | Any user input received in IDLE state |
| `direction_clear` | System | Phase A has produced a confirmed broad direction |
| `stable_hypothesis_generated` | System | Exploration produced a convergent hypothesis |
| `hypothesis_presented` | System | Hypothesis surfaced to user |
| `user_confirmed` | User | User responded "yes" |
| `user_rejected` | User | User responded "no" |
| `user_unsure` | User | User responded "not sure" |
| `user_qualified` | User | User responded "yes, but..." |
| `confidence_sufficient` | System | Final Confidence ≥ Threshold |
| `confidence_insufficient` | System | Final Confidence < Threshold after user_confirmed |
| `goal_locked` | System | Both Goal Lock conditions met |
| `preview_accepted` | User | User confirmed Goal Preview |
| `preview_rejected` | User | User rejected Goal Preview |
| `session_timeout` | System | No user response within timeout window |
| `session_resumed` | User | User returns to a SUSPENDED session |
| `session_reset` | System | All resolution paths exhausted |

---

## Guards

Guards are conditions evaluated on transitions. A transition does not fire if its guard evaluates false.

| Guard | Condition |
|---|---|
| `confidence_above_threshold` | `final_confidence >= configured_threshold` |
| `not_duplicate_hypothesis` | Hypothesis text not in session rejection history |
| `yes_but_depth_within_limit` | `yes_but_count <= 3` |
| `hypothesis_cycle_within_limit` | `rejection_count < 3` |
| `exploration_cycle_within_limit` | `exploration_cycles < 3` per sub-state |
| `has_preserved_context` | At least one confirmed element exists in session |

---

## Session State Variables

These variables are tracked throughout the session and influence transitions:

```
session_state {
  phase: IDLE | EXPLORATION | HYPOTHESIS_READY | AWAITING_CONFIRMATION |
         CONFIDENCE_EVALUATION | GOAL_REFINEMENT | GOAL_LOCKED |
         GOAL_PREVIEW | EXECUTE | SUSPENDED | RESET

  exploration_sub_phase: GOAL_ABSTRACTION | GOAL_DECOMPOSITION | null

  hypothesis_version: int (0 = none generated)
  rejection_count: int
  yes_but_count: int
  contradiction_count: int
  exploration_cycles_a: int
  exploration_cycles_b: int

  rejected_hypotheses: [string]
  confirmed_elements: [string]
  qualifiers: [string]

  llm_confidence_last: float
  protocol_confidence_last: float
  final_confidence_last: float
  configured_threshold: float

  goal_locked: boolean
  locked_goal_text: string | null
  lock_timestamp: datetime | null
}
```
