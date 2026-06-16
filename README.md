# Outcome First Protocol (OFP)

**An open protocol that confirms the user's real goal before your AI agent acts.**

---

## Why OFP Exists

The problem is not that AI agents execute poorly.  
The problem is that they execute the **wrong goal** — confidently.

**Without OFP**

```
User:  I want to build an AI product.
AI:    Here is your 6-month product roadmap. Sprint 1 starts Monday.
User:  Wait — I meant I wanted to find a job at an AI company.
```

**With OFP**

```
User:  I want to build an AI product.
OFP:   I think your real goal is finding a role at an AI company.
       Is that right?
User:  Yes, but it needs to be in product management.
OFP:   Got it — PM role at an AI company.  [Goal Locked]
AI:    Now working toward that outcome.
```

OFP sits between user input and agent execution.  
Nothing reaches your agent until the goal is confirmed.

---

## Works With

OFP is model-agnostic and framework-agnostic.

| Runtime | |
|---|---|
| Claude (Anthropic) | ✓ |
| GPT-4o / Codex (OpenAI) | ✓ |
| Gemini (Google) | ✓ |
| Cursor | ✓ |
| Windsurf | ✓ |
| OpenAI Agents SDK | ✓ |
| LangGraph | ✓ |
| Any LLM with a text interface | ✓ |

OFP defines the goal-discovery layer. Your model, agent, and execution system are unchanged.

---

## Quick Install

Requires Python 3.10+.

```bash
git clone https://github.com/your-org/outcome-first-protocol
cd outcome-first-protocol
pip install -e ".[dev]"
```

**See OFP in action:**

```bash
ofp demo
```

```
OFP Demo Session — "I want to start a brand"

  hypothesis_ready    → "I think your real goal is to build a brand identity
                          from scratch. Is that right?"
                        [user: yes]
  goal_lock_confirmed
  goal_preview_ready  → Goal / Success Criteria / Constraints / Non-Goals
                        [user confirms]
  execution_authorized   ← your agent runs here, and only here
  olr_emitted
```

**Verify your implementation:**

```bash
ofp conformance run spec/conformance/
```

```
  PASS  TC-01  Happy path: YES → Goal Lock → execution_authorized
  PASS  TC-02  NO restarts Exploration without asking "why"
  PASS  TC-03  YES_BUT chain → Composite Summary → Goal Lock
  PASS  TC-04  Low confidence does not trigger Goal Lock
  PASS  TC-05  Goal Preview rejection restarts Exploration
  PASS  TC-06  Execution gate: only execution_authorized permits execution
  PASS  TC-07  OLR emitted at every session end

  7 fixtures  |  71 checks passed  |  0 violations
```

Platform-specific install steps (macOS / Linux / Windows) are in the [Status](#status) section below.

---

## Goal Lock Studio

Goal Lock Studio is OFP's Reference Product: a local product example that shows
the complete OFP flow from User Input → Goal Hypothesis → Goal Lock → Goal
Preview → Execution Authorized.

It is not a production SaaS and does not connect to a real LLM. It currently uses
a deterministic demo backend. The real implementation is the OFP state machine,
execution gate, and event flow. The demo parts are goal hypothesis generation,
confidence scoring, and the execution brief.

Run it locally:

```bash
cd examples/goal-lock-studio
python3 app.py
```

---

## 30-Second Version

OFP is a protocol for preventing AI systems from executing the wrong goal.

Before execution, OFP requires the AI to:

1. Run **Exploration** to surface the user's real Outcome
2. Form an **Outcome Hypothesis** and ask for binary confirmation
3. **Lock the confirmed goal** when confidence meets threshold
4. Present a **Goal Preview** for final user sign-off
5. Only then authorize **Execution**
6. Emit an **OutcomeLearningRecord** — routed to a Memory Adapter if one is wired in

Use OFP when your agent, assistant, workflow, or automation can take meaningful actions — and you need goal clarity before execution begins.

---

## The Integration Model

```
User Input
    │
    ▼
[OFP Layer]
    │
    ├── Exploration          binary questions to surface the real Outcome
    ├── Outcome Hypothesis   one natural-language proposition + yes/no confirm
    ├── Goal Lock            dual-condition gate: user yes + confidence ≥ threshold
    └── Goal Preview         structured summary; user must confirm before passing through
    │
    ▼
Execution System             receives a locked, confirmed goal — OFP does not execute
    │
    ▼
OLR emitted                  OutcomeLearningRecord written to Memory Adapter
```

OFP sits between user input and your execution layer. It is a **blocking gate**: nothing passes to execution without a confirmed Goal Lock and an accepted Goal Preview.

---

## How to Integrate OFP

OFP defines four **integration boundaries** — points where your system hands off to or receives from the protocol.

### Boundary 1: Input Handoff
Your system passes user input to OFP. OFP takes control of the conversation until Goal Lock is achieved.

```
Input: {
  session_id: string,
  user_id:    string,
  message:    string,
  threshold:  float      // your configured Goal Lock threshold
}
```

### Boundary 2: Hypothesis Surface
OFP emits a hypothesis for your UI layer to render as a natural-language question.

```
Output: {
  session_id:        string,
  hypothesis_text:   string,   // "I think your real goal is X. Is that right?"
  hypothesis_id:     string,
  confidence_band:   "HIGH" | "MEDIUM" | "LOW"  // never show to user
}
```

Your UI renders `hypothesis_text`. The user's response (yes / no / not sure / yes, but...) is passed back to OFP as a `ConfirmationEvent`.

### Boundary 3: Goal Lock Event
When both conditions are met (user confirmed + confidence ≥ threshold), OFP emits a `goal_lock_confirmed` event. Your system must not act on this yet — Goal Preview must follow.

```
Output: {
  session_id:   string,
  lock_id:      string,
  locked_goal:  string,
  confidence:   float
}
```

### Boundary 4: Execution Authorization
After the user confirms the Goal Preview, OFP emits `execution_authorized`. This is the only signal that permits your execution system to act.

```
Output: {
  session_id:        string,
  lock_id:           string,
  locked_goal:       string,
  success_criteria:  string,
  constraints:       [string],
  non_goals:         [string]
}
```

Your execution agent receives this payload. OFP's role ends here.

---

## What Blocks Execution

These conditions must hold. If any are false, execution must not proceed.

| Condition | Enforced By |
|---|---|
| `goal_locked == true` | OFP |
| `final_confidence >= threshold` | OFP |
| `goal_preview_confirmed == true` | OFP |
| Downstream system received `execution_authorized` event | Your system |

OFP does not assume your execution system enforces these. The protocol emits the correct events in the correct order — your system must respect them.

---

## Confirmation Loop

The user may respond to any hypothesis with:

| Response | OFP Action |
|---|---|
| **Yes** | Evaluate confidence; lock if threshold met |
| **No** | Return to Exploration; never ask "why not" |
| **Not sure** | Return to Exploration Phase A (Goal Abstraction) |
| **Yes, but...** | Lock the confirmed part; refine the qualifier |

No option lists. No open-ended questions. One hypothesis at a time.

---

## Confidence Model

```
Final Confidence = 0.4 × LLM Confidence + 0.6 × Protocol Confidence
```

Protocol Confidence is computed from observable session signals:
confirmation rounds, revision count, yes-but depth, contradiction count, directional consistency.

Protocol signals are weighted higher because they are deterministic and auditable — a developer can inspect exactly which signals drove the score.

**Default threshold: 0.75.** Configurable per use case:

| Use Case | Recommended Threshold |
|---|---|
| Conversational assistant | 0.60 |
| Planning / advisory | 0.75 |
| Autonomous agent | 0.90 |

---

## Minimal Integration Checklist

Before calling your system OFP-compliant, verify:

- [ ] No execution path exists that bypasses Goal Lock
- [ ] No execution path exists that bypasses Goal Preview confirmation
- [ ] Hypothesis is rendered as natural language — no protocol terms shown to user
- [ ] All four confirmation responses are handled (yes / no / not sure / yes, but)
- [ ] Goal Lock threshold is a configuration parameter, not hardcoded
- [ ] A `OutcomeLearningRecord` is written at session end, whether or not Goal Lock was reached
- [ ] The system can switch underlying models without changing protocol behavior

Full 66-point compliance checklist: [Review Checklist](docs/review-checklist.md)

---

## Who Should Not Use OFP

OFP adds a confirmation step before execution. This is worth it when executing the wrong goal is costly. It is unnecessary when:

- **The goal is already explicit.** "Set a 5-minute timer" needs no goal discovery.
- **The interaction is low-stakes and conversational.** Casual Q&A with no irreversible action doesn't need Goal Lock.
- **There is no execution layer.** OFP is for systems that *act*. Pure question-answering doesn't need it.
- **Latency matters more than alignment.** Real-time applications where a confirmation cycle is too slow.

OFP is for systems where your agent takes meaningful, potentially irreversible actions — and where the cost of acting on the wrong goal is higher than the cost of one binary confirmation.

---

## What OFP Is Not

| Not | Reason |
|---|---|
| A memory system | OFP emits OLR events; storage is a Memory Adapter's responsibility |
| An agent framework | OFP does not call tools, plan tasks, or execute anything |
| A task executor | OFP ends at `execution_authorized` |
| Model-specific | Any LLM can implement OFP |
| A user-facing product | OFP is a protocol; the product is what you build on top of it |

---

## MVP Scope

**In:**
Exploration → Hypothesis → Confirmation → Confidence → Goal Lock → Goal Preview → Execution Authorization

**Out (v2):**
- User Outcome Model (cross-session learning)
- Long-term memory
- Multi-goal sessions
- Task execution

---

## Vision

> OFP should become for AI agents what HTTP became for the web:
> a lightweight, universal protocol that standardizes goal discovery before execution.

The question AI systems need to answer before acting is not *"can I do this?"* It is *"is this the right thing to do?"* OFP makes that question answerable, auditable, and consistent across any model or system.

---

## Documentation

**Start here:**

| Document | What it answers |
|---|---|
| [AGENTS.md](AGENTS.md) | AI-assisted integration — what to do and what to never do |
| [Quickstart](docs/quickstart.md) | Integrate OFP in 15 minutes |
| [Integration Guide](docs/integration-guide.md) | Full pseudocode, execution gate, common mistakes |
| [Events](docs/events.md) | Complete event contract — all types, payloads, ordering |
| [Conformance](docs/conformance.md) | Test cases to verify your implementation is compliant |

**Protocol specification:**

| Document | What it answers |
|---|---|
| [Architecture Overview](docs/architecture-overview.md) | Stack position, integration boundaries, Memory Adapter Layer |
| [State Machine](docs/state-machine.md) | Every state, transition, guard, and session variable |
| [Schemas](docs/schemas.md) | All data structures for a compliant implementation |
| [Outcome Hypothesis](docs/outcome-hypothesis.md) | How hypotheses are generated, scored, and confirmed |
| [Goal Lock](docs/goal-lock.md) | Dual conditions, confidence formula, post-lock flow |
| [Boundary Conditions](docs/boundary-conditions.md) | Edge cases and defined system responses |
| [Adapters](docs/adapters.md) | Memory Adapter and UOM Adapter specification |

**Machine-readable spec:**

| File | What it is |
|---|---|
| [spec/events.schema.json](spec/events.schema.json) | JSON Schema for all 19 event types |
| [spec/schemas.json](spec/schemas.json) | JSON Schema for all data structures |
| [spec/state-machine.json](spec/state-machine.json) | State machine definition |
| [spec/conformance/](spec/conformance/) | Executable conformance fixtures (TC-01 through TC-07) |

**Background:**

| Document | What it answers |
|---|---|
| [MVP Scope](docs/mvp-scope.md) | Explicit in/out of scope with success criteria |
| [User Outcome Model](docs/user-outcome-model.md) | UOM as ecosystem adapter; OLR seed data design |
| [Philosophy](docs/philosophy.md) | Core beliefs and design principles |
| [Problem Statement](docs/problem-statement.md) | The three-level goal-alignment problem |
| [Review Checklist](docs/review-checklist.md) | 66-point compliance checklist |

**Examples:**

| File | What it shows |
|---|---|
| [Transcript 01](examples/transcripts/01-successful-goal-lock.md) | Happy path: vague input → Goal Lock → execution_authorized |
| [Transcript 02](examples/transcripts/02-repeated-rejection-to-exploration.md) | Three rejections → Exploration restart → recovery |
| [Transcript 03](examples/transcripts/03-yes-but-composite-confirmation.md) | Yes-but chain → Composite Confirmation Summary → Goal Lock |

---

## Status

Protocol specification complete. Python reference implementation available in `reference/python/`.

**Platform-specific install:**

### macOS

macOS system Python may be older than 3.10. Install a current Python first if needed:

```bash
brew install python@3.12
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
ofp demo
ofp conformance run spec/conformance/
```

### Linux

```bash
python3 --version   # must be 3.10+
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
ofp demo
ofp conformance run spec/conformance/
```

### Windows PowerShell

```powershell
py -3 --version     # must be 3.10+
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
ofp demo
ofp conformance run spec/conformance/
```

OFP is a protocol specification with a minimal Python reference implementation.  
To integrate into your stack: read `AGENTS.md` and `spec/` — or hand them to an AI assistant (Codex, Claude, Cursor) and ask it to implement OFP for your system.

Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
