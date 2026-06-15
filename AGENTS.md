# AGENTS.md — Instructions for AI-Assisted OFP Integration

This file tells AI coding assistants (Codex, Claude, Cursor, Copilot) how to correctly implement
or integrate the Outcome First Protocol. Read this before reading any other file.

---

## What OFP Is

OFP is a **goal-discovery protocol**. It is a blocking gate that sits between user input and
your execution layer. It emits events. It does not execute anything.

The canonical sources of truth, in order:

1. `spec/events.schema.json` — all valid events and their payloads (JSON Schema)
2. `spec/schemas.json` — all data structures (JSON Schema)
3. `spec/state-machine.json` — all states and transitions
4. `spec/conformance/tc-*.json` — executable conformance fixtures
5. `docs/events.md` — human-readable event reference
6. `docs/state-machine.md` — human-readable state reference
7. `examples/transcripts/` — example event sequences with dialogue

---

## Implementation Order

When implementing OFP from scratch:

1. Implement the event contract (`spec/events.schema.json`)
2. Implement the state machine (`spec/state-machine.json`)
3. Run conformance cases (`spec/conformance/`) — all TC-01 through TC-07 must pass
4. Only then integrate your execution layer

Do NOT skip conformance testing. Do NOT assume your event sequence is correct without running it.

---

## Things You Must Not Do

### 1. Do not let `goal_lock_confirmed` trigger execution

`goal_lock_confirmed` only authorizes the Goal Preview step.
**The only event that authorizes execution is `execution_authorized`.**

```
# WRONG
if event.type == "goal_lock_confirmed":
    run_agent(event.locked_goal)  # NEVER do this

# CORRECT
if event.type == "execution_authorized":
    run_agent(event.locked_goal)
```

### 2. Do not skip Goal Preview

After `goal_lock_confirmed`, OFP must emit `goal_preview_ready`.
The user must confirm the preview before `execution_authorized` is emitted.
There is no shortcut. Skipping Goal Preview is a conformance failure.

```
# WRONG
# Treat goal_lock_confirmed as the final gate

# CORRECT
# Wait for execution_authorized — it only arrives after Goal Preview confirmation
```

### 3. Do not ask "why not?" after a NO response

When the user says NO, pass it to OFP and let OFP return to Exploration.
Your system never generates a follow-up question after NO.

```
# WRONG
if response == "NO":
    ask("Why not? What are you looking for?")

# CORRECT
session.send_confirmation(
    confirmation_target_type="HYPOTHESIS",
    confirmation_target_id=event.hypothesis_id,
    response="NO"
)
# OFP handles the next step — return to Exploration
```

### 4. Do not implement UOM inside OFP Core

The User Outcome Model is an ecosystem adapter, not OFP Core.
OFP Core emits `olr_emitted` at session end. A separate Memory Adapter receives it.
OFP Core does not store, query, or depend on past sessions.

```
# WRONG
class OFPCore:
    def load_user_history(self, user_id):
        # do NOT put this in OFPCore
        ...

# CORRECT
class MyMemoryAdapter:
    def on_olr_emitted(self, record):
        db.insert("olr_records", record)
```

### 5. Do not use `hypothesis_id` when confirming a Composite Summary

When OFP emits `composite_summary_ready`, use `summary_id`, not `hypothesis_id`.

```
# WRONG
if event.type == "composite_summary_ready":
    session.send_confirmation(
        confirmation_target_type="HYPOTHESIS",
        confirmation_target_id=event.hypothesis_id,  # WRONG — no hypothesis_id here
        ...
    )

# CORRECT
if event.type == "composite_summary_ready":
    session.send_confirmation(
        confirmation_target_type="COMPOSITE_SUMMARY",
        confirmation_target_id=event.summary_id,
        ...
    )
```

### 6. Do not show protocol terms to the user

Never show `hypothesis_id`, `confidence`, `protocol_confidence`, `lock_id`, or any
internal OFP field to the user. Show only `hypothesis_text` and `goal_preview` content.

### 7. Do not build OFP as an agent framework

OFP does not call tools, plan tasks, or make decisions about execution.
OFP discovers the goal. Your agent executes it. These are separate systems.

---

## Confirmation API

```python
session.send_confirmation(
    confirmation_target_type: "HYPOTHESIS" | "COMPOSITE_SUMMARY",
    confirmation_target_id:   str,   # hypothesis_id or summary_id from the event
    response:                 "YES" | "NO" | "NOT_SURE" | "YES_BUT",
    qualifier:                str | None  # required if YES_BUT, otherwise None
)
```

---

## The Four User Responses

| User says | Map to | Qualifier needed? |
|---|---|---|
| Yes / correct / right / yeah | `YES` | No |
| No / wrong / not quite | `NO` | No |
| Not sure / maybe / I don't know | `NOT_SURE` | No |
| Yes, but... / correct, but... | `YES_BUT` | Yes — the "but" part |

---

## Execution Gate

Your system must maintain a boolean gate. The gate opens only when `execution_authorized` is received.

```python
execution_gate = False

for event in session.events():
    if event.type == "execution_authorized":
        execution_gate = True
        locked_payload = event

# After loop:
if execution_gate:
    run_your_agent(
        goal=locked_payload.locked_goal,
        success_criteria=locked_payload.success_criteria,
        constraints=locked_payload.constraints,
        non_goals=locked_payload.non_goals
    )
```

---

## Conformance

Run conformance before shipping:

```
# Python reference implementation (see reference/python/):
python -m ofp.conformance run spec/conformance/

# Or validate a recorded event log:
python -m ofp.conformance validate my-session-events.json
```

All 7 TC-01 through TC-07 cases must pass. TC-01, TC-06, and TC-07 are the most
commonly failed.

---

## File Map

| File | Purpose |
|---|---|
| `spec/events.schema.json` | Machine-readable event definitions |
| `spec/schemas.json` | Machine-readable data type definitions |
| `spec/state-machine.json` | Machine-readable state transitions |
| `spec/conformance/tc-*.json` | Executable conformance fixtures |
| `docs/events.md` | Human-readable event reference |
| `docs/state-machine.md` | Human-readable state machine |
| `docs/integration-guide.md` | Full pseudocode and common mistakes |
| `docs/quickstart.md` | Minimal integration in 6 steps |
| `reference/python/` | Reference implementation (Python) |
| `examples/transcripts/` | Example event sequences with dialogue |
| `examples/fixtures/` | Golden input/output pairs for testing |
