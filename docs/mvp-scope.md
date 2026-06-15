# MVP Scope

## Purpose of This Document

This document defines exactly what is and is not in the OFP MVP. Any feature, capability, or mechanism not listed under "In Scope" is out of scope for the initial implementation. Boundary cases are called out explicitly.

The MVP exists to validate one core hypothesis:

> **A structured goal-discovery process — Exploration → Hypothesis → Confirmation → Confidence → Goal Lock → Goal Preview — measurably reduces misaligned execution compared to immediate interpretation.**

Everything in the MVP serves this validation. Everything else is deferred.

---

## One-Sentence Description

> **Outcome First Protocol: Discover the user's real goal before execution.**

---

## What OFP Is in MVP

OFP MVP is a **protocol specification** for goal discovery and goal lock.

It defines:
- A session lifecycle
- A state machine with defined states, transitions, and guards
- A hypothesis generation and confirmation loop
- A hybrid confidence model
- A Goal Lock mechanism with dual conditions
- A mandatory Goal Preview before execution authorization
- Minimal session data capture for future UOM development

It is **not** a product, framework, or model. Any AI system can implement it. Claude, GPT, Gemini, Codex, open-source models, and custom agents are all valid implementation hosts.

---

## Core Flow (MVP)

The complete MVP flow, in order:

```
User Input
    │
    ▼
Exploration Mode
  ├── Phase A: Goal Abstraction (move upward)
  └── Phase B: Goal Decomposition (move downward)
    │
    ▼ (when system generates stable hypothesis)
Outcome Hypothesis
  └── Presented as natural language question
    │
    ▼
Confirmation Loop
  ├── Yes       → Confidence Evaluation
  ├── No        → Return to Exploration
  ├── Not Sure  → Return to Exploration Phase A
  └── Yes, But  → Goal Refinement → Updated Hypothesis
    │
    ▼
Confidence Evaluation
  ├── Final Confidence = 0.4 × LLM + 0.6 × Protocol
  ├── ≥ Threshold → Goal Lock
  └── < Threshold → Continue Confirmation Cycle
    │
    ▼
Goal Lock
  └── Records: locked goal, confidence, session state
    │
    ▼
Goal Preview (mandatory)
  ├── Presents: Goal, Success Criteria, Constraints, Non-Goals
  ├── Accepted  → Execution Authorized
  └── Rejected  → Return to Hypothesis (preserved context)
    │
    ▼
Execution Authorized
  └── OFP ends; execution is the downstream system's responsibility
```

---

## In Scope: MVP Features

### 1. Exploration Mode
- Phase A: Goal Abstraction (binary questions moving upward)
- Phase B: Goal Decomposition (binary questions moving downward)
- System-determined exit condition (stable hypothesis, not user trigger)
- Maximum 3 cycles per phase before escalation
- Minimum Foothold Question as last resort

### 2. Outcome Hypothesis Generation
- Natural-language hypothesis (user never sees "hypothesis")
- Generated from current conversation + session state + protocol rules
- Version-tracked and immutable once generated
- Confidence scored before presentation
- Very Low confidence hypotheses suppressed (return to Exploration)
- Duplicate detection against session rejection history

### 3. Confirmation Loop
- Four valid responses: Yes, No, Not Sure, Yes, But
- No option lists; no open-ended questions
- "No" returns to Exploration
- "Not Sure" returns to Exploration Phase A
- "Yes, But" enters Goal Refinement (not Goal Lock)

### 4. Goal Refinement
- Confirms the "yes" portion, isolates the "but" qualifier
- Generates scoped hypothesis for the qualifier
- Maximum 3 "yes, but" depth before forcing a Composite Confirmation Summary (then standard Goal Lock → Goal Preview path)
- Composite goal assembled from confirmed elements + resolved qualifiers

### 5. Hybrid Confidence Model
- LLM Confidence: model self-assessment (0–1)
- Protocol Confidence: calculated from session signals (0–1)
- Final Confidence: 0.4 × LLM + 0.6 × Protocol
- Protocol signals: confirmation rounds, revision count, yes-but count, contradiction count, historical consistency within session

### 6. Goal Lock
- Dual condition: User Confirmed AND Final Confidence ≥ Threshold
- Default threshold: 0.75 (configurable by implementor)
- System right to withhold lock even on user confirmation
- Immutable Goal Lock record created on lock

### 7. Configurable Threshold
- Implementors may set threshold per use case
- Documented guidance: 0.60 (chat), 0.75 (planning), 0.90 (autonomous agent)
- Threshold of 0.0 or 1.0 flagged as invalid in protocol spec
- End users are never shown or asked about the threshold

### 8. Goal Preview
- Mandatory: cannot be skipped by implementor
- Contains: Goal, Success Criteria, Constraints, Non-Goals
- User must explicitly confirm before execution is authorized
- Rejection returns to Hypothesis stage with preserved context

### 9. Boundary Condition Handling
- 3 consecutive rejections → return to Exploration
- Confidence never reaches threshold → Contradiction Summary
- Confidence divergence (LLM vs Protocol > 0.40) → Protocol takes precedence
- Session abandonment → state preserved for resume
- Goal change mid-session → explicit revision ceremony
- Contradictory qualifiers → surface and resolve explicitly

### 10. OutcomeLearningRecord (OLR) Emission
- OFP emits an OLR at every session end, regardless of whether Goal Lock was reached
- OLR captures: raw input, full hypothesis path with user responses, locked goal, session end reason
- OLR is an exportable event record — not an internal store, not a user profile, not a transcript
- OFP Core does not store OLRs; a Memory Adapter receives and routes them (see Architecture Overview)
- OLR does not influence hypothesis generation in MVP

---

## Not In Scope: MVP Exclusions

These items are explicitly excluded from MVP. Implementing them early is not a "bonus" — it is scope creep that risks delaying validation of the core mechanism.

### ❌ User Outcome Model (Ecosystem Adapter, Not Core)
The UOM is not a v2 core feature — it is an **ecosystem adapter**. OFP Core defines one optional interface: `read_uom_signals(user_id)`. Any system that implements this interface can act as a UOM Adapter. OFP Core will call it if registered; if not registered, OFP generates hypotheses without historical signals and continues to function normally.

MVP does not ship a UOM Adapter. The OFP project may provide a reference OFP UOM Adapter in the ecosystem layer, but it is never part of OFP Core.

*Rationale: If UOM were built into Core, every implementor would be forced to adopt OFP's storage choices. By defining only the interface, implementors can bring their own learning system — PostgreSQL, vector DB, Obsidian, or a custom model.*

### ❌ Long-Term Memory System
OFP Core is not a memory system and will never become one. OFP emits OLRs as events; a Memory Adapter in the ecosystem layer handles storage. There is no persistent user profile, preference store, or conversation history inside OFP Core.

*Rationale: Memory is an ecosystem concern. Keeping it outside Core is what makes OFP portable across implementations with different storage architectures.*

### ❌ Task Execution
OFP stops at execution authorization. What happens after `execution_authorized` is emitted is entirely the responsibility of the downstream system.

*Rationale: OFP is a goal-discovery and goal-lock protocol. Execution is a separate concern.*

### ❌ Autonomous Agent Behavior
OFP does not autonomously execute, plan tasks, call tools, or take actions. It only confirms goals.

### ❌ Multi-Goal Sessions
MVP handles one primary goal per session. If a user has multiple unrelated goals, they run multiple sessions.

*Rationale: Complexity of multi-goal management would obscure whether the single-goal mechanism works.*

### ❌ Multi-User / Collaborative Goal Setting
MVP is single-user. One user, one session, one goal.

### ❌ Goal Templates / Preset Goal Libraries
OFP generates hypotheses from conversation context. It does not offer pre-written goal templates for users to select from. Selecting from a template list violates the binary confirmation constraint.

### ❌ Streaming or Real-Time Confidence Display
Confidence scores are internal. They are never shown to users in MVP.

### ❌ Analytics Dashboard
No UI for session analysis, confirmation rate tracking, or confidence score visualization in MVP. OutcomeLearningRecords are the raw data; any dashboard is outside OFP's scope.

### ❌ Webhook / Event Streaming Infrastructure
The protocol defines what events are emitted (e.g., `goal_lock_confirmed` when a goal is locked, `execution_authorized` when execution is permitted). It does not define the delivery infrastructure. Implementors build this.

---

## MVP Success Criteria

The MVP is considered successful when:

1. **Protocol completeness:** Every state, transition, and boundary condition in the state machine has a defined behavior and can be reached in a test scenario.

2. **Binary confirmation holds:** No implementation of the MVP requires the user to select from a list of options.

3. **Goal Preview is mandatory:** No implementation path exists that authorizes execution without user confirmation of the Goal Preview.

4. **Threshold is configurable:** Three different threshold settings can be applied to the same session flow without code changes beyond configuration.

5. **OutcomeLearningRecord is generated:** Every completed session (including sessions that did not reach Goal Lock) produces a OutcomeLearningRecord with valid data.

6. **AI-model-agnostic:** The protocol can be demonstrated with at least two different underlying models (e.g., Claude and GPT) producing equivalent behavior from the same state machine.

---

## v2 Priorities (Informational, Not Committed)

The following are the likely v2 additions, in priority order:

1. User Outcome Model (cross-session learning from OutcomeLearningRecords)
2. UOM-influenced hypothesis generation (Layer 4 input)
3. First-hypothesis accuracy tracking vs. MVP baseline
4. Multi-goal session support
5. Privacy and consent infrastructure for UOM data

---

## Open Source Positioning

OFP is designed to become an open protocol — analogous to what HTTP became for the web: a lightweight, universal standard that any system can implement without vendor lock-in.

**Design principles for open-source adoption:**

- **Understandable in 5 minutes:** The one-sentence description + the core flow diagram must convey the protocol's value without documentation.
- **Explainable with one diagram:** The state machine diagram is the protocol's primary communication artifact.
- **Portable across models:** No part of the protocol requires a specific model, vendor, or inference provider.
- **Low implementation complexity:** An engineer should be able to implement a compliant MVP in a weekend.
- **Easy to extend:** The schema is versioned. New fields can be added without breaking existing implementations.
- **No framework lock-in:** OFP can be implemented in a chat loop, an agent framework, a CLI tool, or a structured workflow engine.

GitHub stars are a validation signal that the protocol is understandable and useful — not the primary objective. The primary objective is for OFP to be genuinely adopted by AI product builders as the standard for goal discovery before execution.
