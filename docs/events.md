# Event Contract

## Overview

OFP communicates with the surrounding system entirely through events. Every state transition in the protocol produces at least one event. Implementors handle events to render UI, route execution, and persist OLRs.

This document is the **canonical definition** of all OFP events. No other event types may be invented by implementations. No events defined here may be suppressed or reordered.

---

## Event Taxonomy

Events are grouped into five categories:

| Category | Prefix | Description |
|---|---|---|
| Session | `session_` | Session lifecycle |
| Exploration | `exploration_` | Exploration Mode phases |
| Hypothesis | `hypothesis_` | Hypothesis generation and presentation |
| Confirmation | `confirmation_` | User responses and confidence evaluation |
| Goal | `goal_` | Goal Lock, Preview, and Authorization |

---

## Event Properties (All Events)

Every event carries these base fields:

```
BaseEvent {
  event:       string      // event name (see below)
  session_id:  string      // the session this event belongs to
  timestamp:   datetime    // when the event was emitted
  sequence:    int         // monotonically increasing within the session
}
```

All event-specific payloads extend this base.

---

## Session Events

### `session_started`

Emitted when a new OFP session is initialized.

```
{
  event:       "session_started",
  session_id:  string,
  user_id:     string,
  threshold:   float,      // configured Goal Lock threshold
  timestamp:   datetime,
  sequence:    1
}
```

**Type:** Informational
**Blocking:** No
**Terminal:** No

---

### `session_suspended`

Emitted when the session enters a suspended state due to user inactivity.

```
{
  event:             "session_suspended",
  session_id:        string,
  last_phase:        SessionPhase,
  suspended_at:      datetime,
  timestamp:         datetime,
  sequence:          int
}
```

**Type:** Informational
**Blocking:** No — your system should preserve session state
**Terminal:** No — session may be resumed

---

### `session_resumed`

Emitted when a suspended session is reactivated.

```
{
  event:        "session_resumed",
  session_id:   string,
  resume_phase: SessionPhase,   // phase the session returns to
  timestamp:    datetime,
  sequence:     int
}
```

**Type:** Informational
**Blocking:** No
**Terminal:** No

---

### `session_reset`

Emitted when all resolution mechanisms have been exhausted and the session is reset.

```
{
  event:        "session_reset",
  session_id:   string,
  reset_reason: string,   // human-readable reason
  timestamp:    datetime,
  sequence:     int
}
```

**Type:** Terminal
**Blocking:** No
**Terminal:** Yes — session ends; OLR is emitted immediately after

---

### `session_expired`

Emitted when a suspended session times out beyond the implementor-defined expiry window.

```
{
  event:       "session_expired",
  session_id:  string,
  timestamp:   datetime,
  sequence:    int
}
```

**Type:** Terminal
**Blocking:** No
**Terminal:** Yes — OLR is emitted immediately after

---

## Exploration Events

### `exploration_started`

Emitted when the protocol enters Exploration Mode.

```
{
  event:      "exploration_started",
  session_id: string,
  phase:      "GOAL_ABSTRACTION" | "GOAL_DECOMPOSITION",
  reason:     "initial_input" | "hypothesis_rejected_3x" | "user_unsure" | "preview_rejected",
  timestamp:  datetime,
  sequence:   int
}
```

**Type:** Informational
**Blocking:** No

---

### `exploration_question_ready`

Emitted when Exploration Mode has a binary question to present to the user. Your UI must render `question_text`.

```
{
  event:          "exploration_question_ready",
  session_id:     string,
  question_id:    string,
  question_text:  string,   // render this; user answers this
  phase:          "GOAL_ABSTRACTION" | "GOAL_DECOMPOSITION",
  dimension:      string,   // internal label (e.g. "professional_vs_personal"); do not show to user
  is_minimum_foothold: boolean,
  timestamp:      datetime,
  sequence:       int
}
```

**Type:** Presentation
**Blocking:** Yes — wait for user response before proceeding
**Terminal:** No

---

### `exploration_phase_changed`

Emitted when Exploration Mode transitions from Phase A to Phase B.

```
{
  event:        "exploration_phase_changed",
  session_id:   string,
  from_phase:   "GOAL_ABSTRACTION",
  to_phase:     "GOAL_DECOMPOSITION",
  timestamp:    datetime,
  sequence:     int
}
```

**Type:** Informational
**Blocking:** No

---

### `exploration_completed`

Emitted when Exploration Mode has gathered sufficient signal to generate a stable hypothesis. The protocol immediately proceeds to hypothesis generation — no user action required.

```
{
  event:             "exploration_completed",
  session_id:        string,
  confirmed_elements: [string],   // directions confirmed during exploration
  timestamp:         datetime,
  sequence:          int
}
```

**Type:** Informational
**Blocking:** No
**Terminal:** No — triggers hypothesis generation

---

## Hypothesis Events

### `hypothesis_generated`

Internal event. Emitted when a hypothesis is created. The hypothesis may or may not be presented to the user (suppressed if confidence is Very Low).

```
{
  event:              "hypothesis_generated",
  session_id:         string,
  hypothesis_id:      string,
  version:            int,
  llm_confidence:     float,
  protocol_confidence: float,
  final_confidence:   float,
  confidence_band:    "HIGH" | "MEDIUM" | "LOW" | "VERY_LOW",
  timestamp:          datetime,
  sequence:           int
}
```

**Type:** Internal / Audit
**Blocking:** No
**Visibility:** Available for logging/debugging; must not be shown to user

---

### `hypothesis_suppressed`

Emitted when a hypothesis is generated but not presented because confidence is Very Low (< 0.40). The protocol returns to Exploration automatically.

```
{
  event:            "hypothesis_suppressed",
  session_id:       string,
  hypothesis_id:    string,
  final_confidence: float,
  action:           "returning_to_exploration",
  timestamp:        datetime,
  sequence:         int
}
```

**Type:** Internal / Audit
**Blocking:** No

---

### `hypothesis_ready`

Emitted when a hypothesis is ready to present to the user. Your UI must render `hypothesis_text` as natural language. Do not expose `hypothesis_id`, `confidence_band`, or any protocol terms.

```
{
  event:            "hypothesis_ready",
  session_id:       string,
  hypothesis_id:    string,
  hypothesis_text:  string,         // render this; do not modify
  version:          int,
  confidence_band:  "HIGH" | "MEDIUM" | "LOW",   // internal use only
  timestamp:        datetime,
  sequence:         int
}
```

**Type:** Presentation
**Blocking:** Yes — wait for user confirmation before proceeding
**Terminal:** No

---

## Confirmation Events

### `confirmation_received`

Emitted when a user responds to a hypothesis or a Composite Confirmation Summary.

```
{
  event:                  "confirmation_received",
  session_id:             string,
  confirmation_target_type: "HYPOTHESIS" | "COMPOSITE_SUMMARY",
  confirmation_target_id: string,   // hypothesis_id if HYPOTHESIS; summary_id if COMPOSITE_SUMMARY
  response:               "YES" | "NO" | "NOT_SURE" | "YES_BUT",
  qualifier_text:         string | null,   // content of "but" if YES_BUT
  timestamp:              datetime,
  sequence:               int
}
```

`hypothesis_id` is removed in favor of `confirmation_target_type + confirmation_target_id`. This allows the same confirmation path to handle both hypotheses and Composite Confirmation Summaries without ambiguity.

**Type:** Input
**Blocking:** No — triggers confidence evaluation or state transition

---

### `confidence_evaluated`

Emitted after every YES confirmation. Records the confidence evaluation result and whether Goal Lock was authorized.

```
{
  event:                "confidence_evaluated",
  session_id:           string,
  hypothesis_id:        string,
  llm_confidence:       float,
  protocol_confidence:  float,
  final_confidence:     float,
  threshold:            float,
  threshold_met:      boolean,
  timestamp:            datetime,
  sequence:             int
}
```

**Type:** Internal / Audit
**Blocking:** No — triggers either `goal_lock_confirmed` (if authorized) or continued confirmation cycle

---

### `goal_refinement_started`

Emitted when a YES_BUT response triggers Goal Refinement. The confirmed portion is locked; a new scoped hypothesis will be generated for the qualifier.

```
{
  event:              "goal_refinement_started",
  session_id:         string,
  hypothesis_id:      string,
  confirmed_portion:  string,   // the "yes" part — locked
  qualifier:          string,   // the "but" part — now being refined
  yes_but_count:      int,
  timestamp:          datetime,
  sequence:           int
}
```

**Type:** Informational
**Blocking:** No — triggers new hypothesis generation for the qualifier

---

### `composite_summary_ready`

Emitted when yes-but depth exceeds the configured limit and a Composite Confirmation Summary is presented. This is NOT a Goal Preview. On user confirmation, the standard `confidence_evaluated → goal_lock_confirmed → goal_preview_ready` path runs.

```
{
  event:              "composite_summary_ready",
  session_id:         string,
  summary_id:         string,    // use this as confirmation_target_id
  summary_text:       string,    // natural-language summary to render
  confirmed_elements: [string],
  qualifiers:         [string],
  yes_but_count:      int,
  timestamp:          datetime,
  sequence:           int
}
```

**Type:** Presentation
**Blocking:** Yes — wait for user confirmation
**Terminal:** No — Goal Lock has not yet occurred

---

## Goal Events

### `goal_lock_confirmed`

Emitted when both Goal Lock conditions are met: user confirmed AND final confidence ≥ threshold.

**This event does NOT authorize execution.** It triggers Goal Preview generation.

```
{
  event:         "goal_lock_confirmed",
  session_id:    string,
  lock_id:       string,
  locked_goal:   string,
  confidence:    float,
  threshold:     float,
  timestamp:     datetime,
  sequence:      int
}
```

**Type:** State transition
**Blocking:** No — triggers `goal_preview_ready` immediately
**Terminal:** No
**Execution gate:** Closed — do not act on this event

---

### `goal_preview_ready`

Emitted when Goal Preview has been generated and is ready to present. Your UI must render all four fields.

```
{
  event:             "goal_preview_ready",
  session_id:        string,
  lock_id:           string,
  preview_id:        string,
  goal:              string,
  success_criteria:  string,
  constraints:       [string],
  non_goals:         [string],
  timestamp:         datetime,
  sequence:          int
}
```

**Type:** Presentation
**Blocking:** Yes — wait for user confirmation before any downstream action
**Terminal:** No

---

### `goal_preview_confirmed`

Emitted when the user confirms the Goal Preview. `execution_authorized` follows immediately.

```
{
  event:       "goal_preview_confirmed",
  session_id:  string,
  lock_id:     string,
  preview_id:  string,
  timestamp:   datetime,
  sequence:    int
}
```

**Type:** Input acknowledgement
**Blocking:** No — triggers `execution_authorized` immediately

---

### `goal_preview_rejected`

Emitted when the user rejects the Goal Preview. Goal Lock is invalidated; protocol returns to hypothesis generation with preserved context.

```
{
  event:             "goal_preview_rejected",
  session_id:        string,
  lock_id:           string,
  preview_id:        string,
  rejection_notes:   string | null,
  timestamp:         datetime,
  sequence:          int
}
```

**Type:** Input
**Blocking:** No — triggers return to `HYPOTHESIS_READY` with preserved context
**Execution gate:** Closed

---

### `execution_authorized`

**The only event that permits downstream execution.** Emitted after `goal_preview_confirmed`. Your execution gate must open only on this event.

```
{
  event:             "execution_authorized",
  session_id:        string,
  lock_id:           string,
  locked_goal:       string,
  success_criteria:  string,
  constraints:       [string],
  non_goals:         [string],
  timestamp:         datetime,
  sequence:          int
}
```

**Type:** Authorization
**Blocking:** No
**Terminal:** Yes — OFP session is complete after this event
**Execution gate:** Open — pass this payload to your execution agent

---

### `olr_emitted`

Emitted at the end of every session, regardless of whether Goal Lock was reached. Your Memory Adapter must handle this event. OFP Core does not retain the OLR.

```
{
  event:        "olr_emitted",
  session_id:   string,
  record:       OutcomeLearningRecord,   // full OLR payload
  timestamp:    datetime,
  sequence:     int
}
```

**Type:** Export
**Blocking:** No
**Terminal:** No — may be emitted before or alongside terminal session events
**Storage:** Route to Memory Adapter; OFP does not retry failed writes

---

## Error and Violation Events

### `protocol_violation`

Emitted when the protocol detects that the surrounding system has attempted an action that violates a protocol rule.

```
{
  event:            "protocol_violation",
  session_id:       string,
  violation_type:   ViolationType,
  description:      string,
  attempted_action: string,
  timestamp:        datetime,
  sequence:         int
}
```

**Type:** Error
**Blocking:** No — protocol enters a safe state and waits
**Terminal:** Depends on violation severity (see ViolationType)

```
ViolationType {
  EXECUTION_BEFORE_AUTHORIZATION,  // downstream attempted to execute without execution_authorized
  GOAL_LOCK_BYPASSED,              // goal_preview was skipped
  DUPLICATE_HYPOTHESIS_PRESENTED,  // same hypothesis shown twice
  CONFIRMATION_OUT_OF_ORDER,       // confirmation received for wrong hypothesis version
  THRESHOLD_INVALID                // threshold configured at 0.0 or 1.0
}
```

---

## Event Ordering Rules

The following sequences are **required**. Any implementation that produces a different order is non-compliant.

### Session lifecycle ordering

```
session_started
  → [exploration or hypothesis events]
  → goal_lock_confirmed
  → goal_preview_ready
  → goal_preview_confirmed
  → execution_authorized
  → olr_emitted
```

### Goal Lock sequence (strict)

```
confirmation_received (YES)
  → confidence_evaluated
  → goal_lock_confirmed          // only if threshold_met == true
  → goal_preview_ready           // immediately follows goal_lock_confirmed
  → [user confirms]
  → goal_preview_confirmed
  → execution_authorized         // immediately follows goal_preview_confirmed
  → olr_emitted
```

### What must NEVER happen

| Illegal sequence | Violation |
|---|---|
| `goal_lock_confirmed` → execution | `EXECUTION_BEFORE_AUTHORIZATION` |
| `goal_preview_confirmed` before `goal_lock_confirmed` | `GOAL_LOCK_BYPASSED` |
| `execution_authorized` without preceding `goal_preview_confirmed` | `EXECUTION_BEFORE_AUTHORIZATION` |
| Same `hypothesis_text` presented twice in the same session | `DUPLICATE_HYPOTHESIS_PRESENTED` |
| Any execution action triggered by `hypothesis_ready` | `EXECUTION_BEFORE_AUTHORIZATION` |

---

## Blocking vs. Non-Blocking Summary

| Event | Blocking? | Your system must... |
|---|---|---|
| `exploration_question_ready` | Yes | Render question; wait for user response |
| `hypothesis_ready` | Yes | Render hypothesis; wait for confirmation |
| `composite_summary_ready` | Yes | Render summary; wait for confirmation |
| `goal_preview_ready` | Yes | Render preview; wait for confirmation |
| `execution_authorized` | No | Pass to execution agent |
| `olr_emitted` | No | Route to Memory Adapter |
| All others | No | Log / handle asynchronously |

---

## Terminal Events

A terminal event ends the OFP session. After a terminal event, no further protocol events are emitted for that session.

| Event | Terminal? | Notes |
|---|---|---|
| `execution_authorized` | Yes | Successful completion |
| `session_reset` | Yes | All resolution paths exhausted |
| `session_expired` | Yes | Inactivity timeout |
| `olr_emitted` | No | Accompanies terminal events; not itself terminal |

All terminal events are immediately followed by `olr_emitted`.
