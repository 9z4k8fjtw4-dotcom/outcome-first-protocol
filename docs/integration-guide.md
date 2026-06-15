# Integration Guide

## Who This Is For

This guide is for developers building systems that implement OFP — not end users of those systems. You are integrating OFP as a goal-discovery layer into an agent, assistant, workflow engine, or chat interface.

After reading this guide, you should be able to:
- Run the OFP session loop in your system
- Know exactly what your UI layer must do
- Know exactly what must block execution
- Handle the Memory Adapter optionally
- Avoid the most common integration mistakes

---

## The Six Things Your System Must Do

```
1. Receive user input
        │
        ▼
2. Start an OFP session (with your threshold)
        │
        ▼
3. Render OFP output to the user
   (exploration questions, hypotheses, goal preview)
        │
        ▼
4. Pass user responses back to OFP
        │
        ▼
5. Wait for execution_authorized before running your agent
        │
        ▼
6. Route olr_emitted to your Memory Adapter (if registered)
```

That's the complete integration surface. Steps 3–4 loop until step 5 is reached.

---

## Minimum Viable Integration

The smallest compliant integration requires six components:

```
Component 1: Session Starter
  input:  user_id, raw_message, threshold
  output: session_id, first OFP event

Component 2: Event Router
  routes OFP events to the appropriate handler
  must be the ONLY place that decides what happens next

Component 3: Presentation Handler
  renders hypothesis_text, question_text, goal_preview
  collects user response
  passes response back to OFP

Component 4: Execution Gate
  a boolean flag, default false
  set to true ONLY on execution_authorized
  your execution agent checks this before running

Component 5: OLR Handler
  receives olr_emitted
  routes to Memory Adapter (or discards if none registered)

Component 6: Session State Store
  persists session state for resume on timeout/disconnect
  minimum: session_id → { phase, sequence, confirmed_elements }
```

---

## The Main Loop (Pseudocode)

```
function run_ofp_session(user_id, raw_message, threshold):

  session = ofp.start_session(
    user_id=user_id,
    message=raw_message,
    threshold=threshold
  )

  execution_gate = false

  while not session.terminal:

    event = session.next_event()

    match event.type:

      // EXPLORATION
      case "exploration_question_ready":
        display(event.question_text)
        user_response = await get_user_input()
        session.send_exploration_response(event.question_id, user_response)

      // HYPOTHESIS
      case "hypothesis_ready":
        display(event.hypothesis_text)
        response = await get_confirmation()  // yes / no / not_sure / yes_but
        qualifier = get_qualifier_if_yes_but(response)
        session.send_confirmation(
          confirmation_target_type="HYPOTHESIS",
          confirmation_target_id=event.hypothesis_id,
          response=response,
          qualifier=qualifier
        )

      // COMPOSITE SUMMARY (yes-but overflow)
      case "composite_summary_ready":
        display(event.summary_text)
        response = await get_confirmation()
        qualifier = get_qualifier_if_yes_but(response)
        session.send_confirmation(
          confirmation_target_type="COMPOSITE_SUMMARY",
          confirmation_target_id=event.summary_id,   // note: summary_id, not hypothesis_id
          response=response,
          qualifier=qualifier
        )

      // GOAL PREVIEW
      case "goal_preview_ready":
        display_goal_preview(
          goal=event.goal,
          success_criteria=event.success_criteria,
          constraints=event.constraints,
          non_goals=event.non_goals
        )
        confirmed = await get_preview_confirmation()
        if confirmed:
          session.confirm_goal_preview(event.preview_id)
        else:
          notes = await get_rejection_notes()
          session.reject_goal_preview(event.preview_id, notes)

      // EXECUTION AUTHORIZATION
      case "execution_authorized":
        execution_gate = true
        locked_goal_payload = {
          goal:             event.locked_goal,
          success_criteria: event.success_criteria,
          constraints:      event.constraints,
          non_goals:        event.non_goals
        }

      // OLR (always handle, even if no Memory Adapter)
      case "olr_emitted":
        if memory_adapter.registered():
          memory_adapter.on_olr_emitted(event.record)
        // if no adapter: discard silently; this is permitted

      // INFORMATIONAL (log, do not act)
      case "session_started" | "exploration_started" | "exploration_completed"
         | "hypothesis_generated" | "hypothesis_suppressed"
         | "confidence_evaluated" | "goal_refinement_started"
         | "goal_lock_confirmed" | "goal_preview_confirmed"
         | "exploration_phase_changed":
        log(event)

      // TERMINAL STATES
      case "session_reset" | "session_expired":
        log(event)
        // OLR will follow; session.terminal becomes true after olr_emitted

      // VIOLATIONS
      case "protocol_violation":
        log_error(event)
        notify_monitoring(event)

  // Session ended
  if execution_gate:
    run_execution_agent(locked_goal_payload)
  else:
    // Session ended without authorization (reset, expired, abandoned)
    // Do not execute
    inform_user_session_ended_without_completion()
```

---

## UI Layer Responsibilities

Your UI layer has three responsibilities and nothing more.

### Render OFP output as natural language

OFP provides text strings. Your UI renders them. Do not add framing like:

- "OFP has generated the following hypothesis:" — wrong
- "Protocol status: AWAITING_CONFIRMATION" — wrong
- "Outcome Hypothesis #3:" — wrong

Correct:
- Render `hypothesis_text` directly as a message in the conversation
- Render `question_text` directly as a question
- Render the Goal Preview fields as a structured but natural summary

### Collect user response and map to the canonical four types

For hypotheses and the Composite Confirmation Summary:

```
User says "yes" / "correct" / "exactly" / "that's right"  → response: "YES"
User says "no" / "not quite" / "wrong" / "nope"           → response: "NO"
User says "not sure" / "I don't know" / "maybe"           → response: "NOT_SURE"
User says "yes, but..." / "correct, except..." / "right, and also..."  → response: "YES_BUT"
```

The mapping from natural language to the canonical four types is your responsibility. OFP does not parse free-form responses.

### Do not expose protocol internals

Never show the user:
- Confidence scores or bands
- Hypothesis version numbers
- Session phase names
- Event names
- Any OFP-internal identifier

---

## The Execution Gate

The execution gate is the single most important integration constraint.

**Implementation:**

```
execution_gate = false   // initialized when session starts

on event "execution_authorized":
  execution_gate = true

on trigger "run_agent":
  if not execution_gate:
    raise ProtocolViolationError("execution_authorized not received")
  run_agent(locked_goal_payload)
```

**What the execution gate protects against:**

| Without execution gate | With execution gate |
|---|---|
| Agent runs on first user message | Agent waits for full protocol completion |
| Agent runs after `goal_lock_confirmed` | Agent waits for `execution_authorized` |
| Agent runs after any user "yes" | Agent waits for Goal Preview confirmation |

The gate must be per-session. If you run multiple concurrent sessions, each has its own gate.

---

## Session Persistence

Minimum requirements for session state persistence:

```
Persist at every state transition:
  session_id
  phase (current)
  hypothesis_version (current)
  confirmed_elements []
  qualifiers []
  rejected_hypothesis_ids []
  yes_but_count
  rejection_count
  execution_gate_value
```

On resume after disconnect:
1. Load the persisted state.
2. Call `session.resume(session_id)`.
3. OFP emits `session_resumed` and re-emits the last blocking event.
4. Your UI re-renders the last blocking presentation (hypothesis, question, or goal preview).

You do not need to re-collect user responses already recorded in the session — OFP tracks these internally.

---

## Memory Adapter: Optional Integration

The Memory Adapter is optional. OFP does not fail if no adapter is registered.

```
// Without Memory Adapter (valid)
case "olr_emitted":
  // discard — permitted

// With Memory Adapter (recommended)
case "olr_emitted":
  try:
    memory_adapter.on_olr_emitted(event.record)
  except StorageError as e:
    log_error(e)
    // OFP does not retry; your adapter must handle retries
```

**If you want UOM capability (v2):**

Register a UOM Adapter that implements:

```
read_uom_signals(user_id: string) -> UOMSignals | null
```

OFP Core calls this at hypothesis generation time. If it returns null (adapter not registered or no data for this user), OFP generates hypotheses from session context only. The protocol continues to function — first-hypothesis accuracy is lower.

---

## Common Integration Mistakes

### Mistake 1: Acting on `goal_lock_confirmed`

```
// WRONG
case "goal_lock_confirmed":
  run_execution_agent(event.locked_goal)   // protocol violation

// CORRECT
case "execution_authorized":
  execution_gate = true
  run_execution_agent(locked_goal_payload)
```

### Mistake 2: Skipping Goal Preview

```
// WRONG
case "goal_lock_confirmed":
  // skip to execution

// CORRECT
// goal_lock_confirmed → goal_preview_ready → user confirms → execution_authorized
// The protocol handles this sequence; your system only needs to render and confirm
```

### Mistake 3: Showing option lists instead of rendering hypothesis_text

```
// WRONG
display("Which of these do you mean?")
display("1. Find a job")
display("2. Build a product")
display("3. Learn a skill")

// CORRECT
display(event.hypothesis_text)
// e.g. "I think your real goal is finding an AI product role. Is that right?"
```

### Mistake 4: Asking open-ended questions on "no"

```
// WRONG
case "confirmation_received" where response == "NO":
  display("Why not? What are you actually looking for?")

// CORRECT
// Pass "NO" to OFP. OFP handles what happens next (return to Exploration).
// Your system never asks "why not?" — ever.
session.send_confirmation(
  confirmation_target_type="HYPOTHESIS",
  confirmation_target_id=event.hypothesis_id,
  response="NO"
)
```

### Mistake 5: Not mapping "yes, but" correctly

```
// WRONG
// Treating "yes, but I need it in Jinhua" as a "YES"
session.send_confirmation(
  confirmation_target_type="HYPOTHESIS",
  confirmation_target_id=event.hypothesis_id,
  response="YES"
)

// CORRECT
session.send_confirmation(
  confirmation_target_type="HYPOTHESIS",
  confirmation_target_id=event.hypothesis_id,
  response="YES_BUT",
  qualifier="I need it in Jinhua"
)
```

### Mistake 6: Ignoring `hypothesis_suppressed`

```
// WRONG
// Assume every hypothesis_generated is followed by hypothesis_ready

// CORRECT
// hypothesis_suppressed means the protocol returned to Exploration.
// Your system will receive exploration_started next.
// Do not display anything on hypothesis_suppressed.
```

### Mistake 7: Running one global execution gate across sessions

```
// WRONG
global_execution_gate = false

// CORRECT
session_execution_gates = {}
session_execution_gates[session_id] = false

case "execution_authorized":
  session_execution_gates[event.session_id] = true
```

---

## What OFP Does Not Provide

Your system is responsible for building these — OFP does not include them:

| Your responsibility | Notes |
|---|---|
| User authentication | OFP receives an opaque `user_id` |
| Natural language → canonical response mapping | Map "yeah" → YES, "nope" → NO, etc. |
| Session state storage | OFP defines the state; you persist it |
| UI rendering | OFP emits strings; you display them |
| Memory Adapter storage backend | OFP emits OLR; you route it |
| Execution agent | OFP ends at `execution_authorized` |
| Retry logic on `olr_emitted` storage failure | OFP does not retry |
| Rate limiting or abuse protection | Outside OFP scope |
