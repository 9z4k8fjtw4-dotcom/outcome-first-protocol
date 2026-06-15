# Architecture Overview

## What OFP Is in the Stack

OFP is a **blocking middleware layer** between user input and execution.

```
┌──────────────────────────────────────────────────────────────────┐
│                          Your AI System                           │
│                                                                   │
│  ┌──────────────┐     ┌──────────────────┐     ┌──────────────┐  │
│  │  User Input  │────►│   OFP Protocol   │────►│  Execution   │  │
│  │  Interface   │     │     Layer        │     │    Agent     │  │
│  └──────────────┘     └────────┬─────────┘     └──────────────┘  │
│                                │ emit OLR                         │
│                                ▼                                  │
│                  ┌─────────────────────────────┐                  │
│                  │     Memory Adapter Layer     │  ← ecosystem,   │
│                  │  (not part of OFP Core)      │    not core     │
│                  └──────────────┬──────────────┘                  │
│                                 │                                  │
│           ┌─────────────────────┼──────────────────────┐          │
│           ▼                     ▼                       ▼          │
│     ┌──────────┐        ┌────────────┐         ┌─────────────┐    │
│     │Obsidian /│        │ PostgreSQL │         │  Vector DB  │    │
│     │  Notion  │        │  / SQLite  │         │  MCP Server │    │
│     └──────────┘        └────────────┘         └─────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

OFP does not replace your user interface, your AI model, or your execution layer. It intercepts the flow between input and execution, runs a structured goal-discovery process, and only releases the flow to execution when a confirmed, locked goal exists.

**OFP Core is not a memory system.** At session end, OFP emits an `OutcomeLearningRecord` (OLR) — a structured, exportable event record of the Outcome Discovery process. What happens to that record is entirely outside OFP's responsibility. A Memory Adapter receives the OLR and routes it to whichever external store the implementor has chosen.

The execution agent receives a clean, structured goal payload. It never sees the raw user input or the hypothesis negotiation that produced the goal.

---

## The Four Integration Boundaries

A compliant OFP implementation exposes exactly four integration boundaries. These are the only points where external systems interact with OFP.

```
[User Input Interface]
         │
         │ input_received
         ▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  BOUNDARY 1: Input Handoff
         │
    ┌────┴────────────────────────────────────────────────┐
    │                 OFP Protocol Layer                   │
    │                                                      │
    │  Exploration ──► Hypothesis ──► Confirmation         │
    │       └──────────────────────────────┘               │
    │                     │                                │
    │              Confidence Evaluation                   │
    │                     │                                │
    │                 Goal Lock                            │
    │                     │                                │
    └─────────────────────┼────────────────────────────────┘
         │                │
━━━━━━━━━│━━━━━━━━━━━━━━━━│━━━━━  BOUNDARY 2: Hypothesis Surface
         │                │       (UI renders hypothesis_text for user)
         │                │
         │  [User UI renders hypothesis; receives confirmation]
         │                │
━━━━━━━━━│━━━━━━━━━━━━━━━━│━━━━━  (confirmation fed back into OFP)
         │                │
    ┌────┴────────────────┴───────────────────────────────┐
    │              OFP: Goal Preview Generation            │
    └─────────────────────┬────────────────────────────────┘
         │                │
━━━━━━━━━━━━━━━━━━━━━━━━━━│━━━━━  BOUNDARY 3: Goal Lock Event
         │                │       (goal_lock_confirmed emitted)
         │                │
    [User UI renders Goal Preview; user confirms or rejects]
         │
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  BOUNDARY 4: Execution Authorization
         │
         ▼
[Execution Agent receives execution_authorized payload]
```

---

## Boundary 1: Input Handoff

Your system passes user input to OFP. OFP takes conversational control from this point forward until it emits `execution_authorized` or the session ends.

**Input payload:**

```json
{
  "session_id":  "ses_abc123",
  "user_id":     "usr_opaque",
  "message":     "I want to build an AI product",
  "threshold":   0.75,
  "context": {
    "domain":    "career",
    "timestamp": "2026-06-15T13:00:00Z"
  }
}
```

`threshold` is the Goal Lock confidence threshold for this session. Set it based on the risk level of downstream execution. If omitted, OFP uses the default (0.75).

**What OFP does:** determines whether to enter Exploration Mode or generate a hypothesis directly. In most cases for vague input, Exploration Mode is entered.

---

## Boundary 2: Hypothesis Surface

OFP emits a hypothesis event whenever a hypothesis is ready to present to the user. Your UI layer must render the `hypothesis_text` as a natural-language message — not with any protocol framing.

**Event emitted by OFP:**

```json
{
  "event":            "hypothesis_ready",
  "session_id":       "ses_abc123",
  "hypothesis_id":    "hyp_v1_xyz",
  "hypothesis_text":  "I think your real goal is finding an AI product role rather than building a product yourself. Is that right?",
  "confidence_band":  "MEDIUM"
}
```

`confidence_band` is for internal use only. Never surface it to the user.

**What your system must do:**
1. Render `hypothesis_text` in your UI.
2. Accept a user response.
3. Map the response to one of the four canonical types: `YES`, `NO`, `NOT_SURE`, `YES_BUT`.
4. Pass the response back to OFP as a `ConfirmationEvent`.

**ConfirmationEvent input to OFP:**

```json
{
  "session_id":     "ses_abc123",
  "hypothesis_id":  "hyp_v1_xyz",
  "response":       "YES_BUT",
  "qualifier_text": "but only in Jinhua"
}
```

This cycle repeats until Goal Lock conditions are met.

---

## Boundary 3: Goal Lock Event

When both Goal Lock conditions are satisfied (user confirmed + Final Confidence ≥ threshold), OFP emits `goal_lock_confirmed`.

**Event emitted by OFP:**

```json
{
  "event":        "goal_lock_confirmed",
  "session_id":   "ses_abc123",
  "lock_id":      "lock_789",
  "locked_goal":  "Find an AI Product Manager role in Jinhua within 6 months",
  "confidence":   0.81
}
```

**What your system must do:** Trigger Goal Preview generation. Do not pass anything to the execution agent yet. Goal Lock is not execution authorization.

OFP immediately generates the Goal Preview from the locked goal and all resolved qualifiers.

---

## Boundary 4: Execution Authorization

After the user confirms the Goal Preview, OFP emits `execution_authorized`. This is the only signal that permits downstream execution.

**Event emitted by OFP:**

```json
{
  "event":             "execution_authorized",
  "session_id":        "ses_abc123",
  "lock_id":           "lock_789",
  "locked_goal":       "Find an AI Product Manager role in Jinhua within 6 months",
  "success_criteria":  "Receive and accept a written offer for a full-time PM role at an AI company in Jinhua",
  "constraints": [
    "Location: Jinhua only",
    "Schedule: must include two days off per week",
    "Timeline: within 6 months"
  ],
  "non_goals": [
    "Skill-building courses or certifications",
    "Roles in engineering or design",
    "Positions outside Jinhua"
  ]
}
```

**What your system must do:** Pass this payload to your execution agent. The execution agent should treat `locked_goal`, `success_criteria`, `constraints`, and `non_goals` as the authoritative definition of what to achieve.

**What your system must not do:** Begin execution based on any earlier event (`goal_lock_confirmed`, a hypothesis confirmation, or any intermediate OFP output).

---

## Blocking Rules

These rules define what your system must enforce. OFP emits events in the correct order but cannot enforce your downstream behavior.

```
RULE 1: Execution is blocked until execution_authorized is received.

RULE 2: goal_lock_confirmed does not unblock execution.
        (Goal Preview must be confirmed first.)

RULE 3: hypothesis_ready does not unblock execution.
        (It is an intermediate event, not an authorization.)

RULE 4: A session that ends without execution_authorized
        must not result in execution.
        (Session Reset, abandonment, and timeout are terminal
        states — not a green light for best-effort execution.)
```

The simplest implementation of these rules is a boolean gate:

```
execution_gate = false

on event(execution_authorized):
  execution_gate = true

on trigger(run_execution_agent):
  if not execution_gate:
    raise ProtocolViolationError
```

---

## Exploration Mode: What Your System Sees

During Exploration, OFP generates binary questions (not hypotheses). These are surfaced through the same `hypothesis_ready` boundary, with a flag indicating the event type.

```json
{
  "event":           "exploration_question",
  "session_id":      "ses_abc123",
  "question_id":     "exq_001",
  "question_text":   "Is this about something you want to achieve in your professional life?",
  "phase":           "GOAL_ABSTRACTION"
}
```

Your UI renders `question_text`. The user's response (freeform text or structured) is returned to OFP. OFP interprets it — your system does not need to parse exploration responses.

---

## OLR Emission

At session end, OFP emits an `OutcomeLearningRecord` (OLR). This is an **exportable event record** — not an internal data store, not a user profile, not a conversation transcript.

The OLR captures only the Outcome Discovery process:
- What the user expressed
- What hypotheses the system generated
- How the user responded to each hypothesis
- What goal was eventually locked (or that no lock was reached)

**OFP emits this event; your Memory Adapter receives it:**

```json
{
  "event":       "olr_emitted",
  "record_id":   "olr_xyz",
  "session_id":  "ses_abc123",
  "user_id":     "usr_opaque",
  "raw_input":   "I want to build an AI product",
  "hypothesis_path": [
    {
      "version": 1,
      "hypothesis_text": "I think your goal is to build a product and grow a user base.",
      "response": "NO",
      "qualifier": null
    },
    {
      "version": 2,
      "hypothesis_text": "I think your real goal is finding an AI Product Manager role.",
      "response": "YES_BUT",
      "qualifier": "only in Jinhua"
    },
    {
      "version": 3,
      "hypothesis_text": "I think your goal is an AI PM role in Jinhua within 6 months.",
      "response": "YES",
      "qualifier": null
    }
  ],
  "locked_goal":           "Find an AI PM role in Jinhua within 6 months",
  "goal_type":             "CAPABILITY_TRANSITION",
  "turns_to_lock":         3,
  "goal_preview_confirmed": true,
  "session_end_reason":    "EXECUTION_AUTHORIZED",
  "final_confidence":      0.81
}
```

**Interface OFP Core defines:**

```
// Required: OFP emits OLR at every session end
on_olr_emitted(record: OutcomeLearningRecord) -> void   // your Memory Adapter handles this

// Optional: if a UOM Adapter is registered, OFP will call this at hypothesis generation time
read_uom_signals(user_id: string) -> UOMSignals | null  // returns null if no adapter registered
```

`read_uom_signals` is an **optional interface**. If no UOM Adapter is registered, OFP generates hypotheses without historical signals — the protocol continues to function; first-hypothesis accuracy is simply lower.

---

## Memory Adapter Layer

The Memory Adapter Layer is **not part of OFP Core**. It is an ecosystem layer that any implementor may choose to build or omit.

```
OFP Core
  └── emits OutcomeLearningRecord (OLR)
        │
        ▼
  Memory Adapter  (ecosystem, not protocol)
        │
        ├── Obsidian Adapter       → stores OLR as a structured note
        ├── Notion Adapter         → stores OLR as a database entry
        ├── PostgreSQL Adapter     → stores OLR in a relational table
        ├── Vector DB Adapter      → embeds OLR for semantic retrieval
        ├── MCP Memory Server      → routes OLR to an MCP-compatible store
        └── OFP UOM Adapter        → processes OLR into UOM signals for future sessions
```

### Responsibilities

**OFP Core is responsible for:**
- Generating and emitting the OLR at session end
- Defining the OLR schema (see Schemas)
- Defining the optional `read_uom_signals` interface
- Nothing else related to memory

**Memory Adapter is responsible for:**
- Receiving the OLR event
- Routing it to the chosen external store
- Optionally implementing `read_uom_signals` if UOM capability is desired
- Handling storage failures (OFP does not retry)
- Compliance with data retention and privacy requirements for the chosen store

### Why This Separation Matters

If OFP Core contained its own memory system, every implementor would be forced to adopt OFP's storage choices. A developer using Obsidian as their knowledge base, or an enterprise with an existing PostgreSQL infrastructure, or a research team using a vector database — all would be constrained by whatever OFP chose internally.

By emitting OLR as an event and defining only the optional `read_uom_signals` interface, OFP remains:
- **Storage-agnostic:** any backend can receive OLRs
- **Lightweight:** no infrastructure dependencies in Core
- **Composable:** UOM capability can be added, replaced, or omitted independently
- **Trustworthy:** developers know OFP Core does not secretly accumulate user data

### What Does Not Belong in the Memory Adapter

- Conversation transcripts (OLR does not contain them; adapters must not add them)
- User behavior profiles beyond intent mapping
- Data about sessions OFP did not produce
- Any data that cannot be derived from OLR fields

---

## Session Lifecycle Summary

```
State           Your System Does                 OFP Does
─────────────────────────────────────────────────────────────
IDLE            Pass user input                  Initialize session
EXPLORATION     Render exploration questions      Generate binary questions
                Accept user answers               Interpret direction
HYPOTHESIS      Render hypothesis text            Generate + score hypothesis
AWAITING        Accept user response              Wait
                Map to YES/NO/NOT_SURE/YES_BUT    
                Pass ConfirmationEvent
GOAL_LOCKED     (nothing yet)                    Evaluate confidence; create lock record
GOAL_PREVIEW    Render Goal Preview               Generate structured summary
                Accept user confirmation
EXECUTE         Pass payload to execution agent   Write OutcomeLearningRecord; session ends
SUSPENDED       Preserve session state on timeout OFP preserves session internally
RESET           Notify user; offer fresh start    Write partial OutcomeLearningRecord
```

---

## Minimum Viable Integration

The smallest possible compliant integration:

1. **One endpoint that accepts user messages** and routes them to OFP.
2. **One event handler for `hypothesis_ready`** that renders the text and collects a response.
3. **One event handler for `exploration_question`** (same UI, different event type).
4. **One event handler for `execution_authorized`** that triggers your downstream agent with the full payload.
5. **One storage write for `OutcomeLearningRecord`** at session end.
6. **A configuration value for `threshold`** passed at session start.

Anything beyond this is an enhancement, not a requirement for protocol compliance.

---

## What OFP Does Not Provide

Your system is responsible for:

| Responsibility | Notes |
|---|---|
| UI / conversation rendering | OFP emits text; you display it |
| User authentication | OFP uses opaque `user_id`; you manage identity |
| Session persistence / resumption | OFP defines the state; you store it |
| UOM storage infrastructure | OFP defines the schema; you provide the store |
| Execution agent implementation | OFP ends at `execution_authorized` |
| Error handling for execution failures | Outside OFP scope |
| Retry logic for failed sessions | Your system decides what to do after a Reset |

OFP is the protocol. The surrounding system is yours to build.
