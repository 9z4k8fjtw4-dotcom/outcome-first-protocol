# Outcome Hypothesis

## Definition

An Outcome Hypothesis is the system's current best explanation of what the user truly wants to achieve.

It is not the goal. It is a candidate interpretation of the goal.

It is offered to the user as a natural-language proposition. The user confirms, rejects, or refines it. The system learns from the response and either advances toward Goal Lock or generates a better hypothesis.

> Internal term: Outcome Hypothesis
> What the user sees: a plain question in natural language

Example:
> *"I think your real goal is finding an AI product role rather than learning another tool. Is that correct?"*

---

## Hypothesis vs. Task Interpretation

The hypothesis reasons about Outcome — not about the literal task expressed.

| User Input | Task Interpretation (wrong) | Outcome Hypothesis (right) |
|---|---|---|
| "Help me build an AI product" | Start designing the product | Find a way to achieve a career, financial, or creative goal — building a product may or may not be the right path |
| "I want to learn Python" | Create a Python curriculum | Gain a skill that enables a transition, automation, side income, or product — Python is the proposed means, not the end |
| "Clean up this code" | Format and lint the file | Produce code that can be reviewed, deployed, or handed off — cleanup is a method, not an outcome |
| "Write an email to the team" | Draft an email | Communicate a decision or change clearly enough that the team can act — email is the channel, not the goal |

The hypothesis targets the layer above the task. It asks: *what would make this person satisfied with the final result?*

---

## When Hypotheses Are Generated

Hypotheses are generated at two points in the protocol:

1. **After Exploration Mode exits** — when the system has gathered enough signal to form a stable candidate interpretation of the user's Outcome.
2. **After Goal Refinement** — when a "yes, but..." response requires the hypothesis to be updated with new constraints.

Hypotheses are NOT generated from raw user input alone. The system must first pass through Exploration if the input is ambiguous. A hypothesis generated from insufficient signal has low confidence and will likely be rejected, wasting cycles.

---

## Inputs to Hypothesis Generation

Hypothesis generation draws from three layers:

### Layer 1 — Current Conversation
- The user's latest input (literal content)
- What the user has confirmed or rejected in this session
- Constraints or qualifiers the user has expressed (via "yes, but...")
- Any explicit goal signals ("I need this by Friday," "it has to work in Jinhua")

### Layer 2 — Session State
- Which phase the system is currently in (Exploration, Refinement)
- Prior hypotheses generated in this session and their outcomes
- Which directions have been confirmed or rejected
- Contradiction signals detected in the session

### Layer 3 — Protocol Rules
- Which hypothesis structures are valid at this confidence level
- Whether the current signal is sufficient to generate a hypothesis (or whether Exploration should continue)
- Which template form fits the inferred goal type (see Templates section below)

*Note: User Outcome Model (UOM) is a Layer 4 input, available in v2 only. MVP operates without cross-session learning.*

---

## Generation Mechanism

Hypotheses are generated through a joint process:

**LLM** — interprets the accumulated conversation context and generates a natural-language candidate Outcome statement. Produces:
- A draft hypothesis in natural language
- An LLM Confidence score (0–1) based on perceived ambiguity and interpretive clarity

**Protocol Layer** — evaluates whether the hypothesis meets structural requirements and calculates Protocol Confidence based on session signals. Determines:
- Whether the hypothesis is ready to present (confidence sufficient) or whether Exploration should continue
- Whether this hypothesis would be a duplicate of a previously rejected one

The final hypothesis is the LLM's natural-language output, filtered and scored by the Protocol layer.

---

## Hypothesis Quality Criteria

A well-formed hypothesis must satisfy all five criteria:

### 1. Outcome Focus
The hypothesis describes the desired end state, not the method or task.

Bad: *"You want to write a Python script."*
Good: *"You want to automate your data export process so you can reclaim several hours per week."*

### 2. Specificity
The hypothesis must be concrete enough for the user to evaluate. Vague hypotheses cannot be confirmed or denied.

Bad: *"You want to do better at work."*
Good: *"You want to move into a product leadership role within the next 12 months."*

### 3. Single Intent
Each hypothesis contains exactly one primary Outcome. Compound hypotheses are not permitted.

Bad: *"You want to find a job and also build a side project."*
Good: *"You want to find an AI product role."* (side project addressed in a subsequent cycle if needed)

### 4. Evaluability
The user must be able to answer yes, no, or yes-but. If the hypothesis is ambiguous, it is malformed.

### 5. Appropriate Scope
The hypothesis sits at the level of resolution where a "yes" enables productive execution. Not so abstract that it reveals nothing; not so narrow that it presupposes the solution.

---

## Hypothesis Confidence

Every hypothesis carries a confidence score computed before it is presented.

**Final Confidence = 0.4 × LLM Confidence + 0.6 × Protocol Confidence**

| Confidence Band | Label | Behavior |
|---|---|---|
| 0.85 – 1.0 | High | Present confidently; accept Goal Lock on "yes" if confirmed |
| 0.65 – 0.84 | Medium | Present normally; probe "yes, but" carefully |
| 0.40 – 0.64 | Low | Present with softer framing; a "yes" triggers additional confirmation before lock |
| 0.00 – 0.39 | Very Low | Do not present a hypothesis; re-enter Exploration Mode |

Hypotheses with Very Low confidence are never surfaced to the user. The system returns to Exploration rather than presenting a weak hypothesis and risking an uninformed confirmation.

---

## Handling Confirmations

### "Yes"
The hypothesis is confirmed. Proceed to Goal Lock evaluation (confidence must also meet threshold — see Goal Lock doc).

### "No"
The hypothesis is rejected. The system:
1. Records this hypothesis as rejected (it will not be regenerated in this session)
2. Uses the rejection as a narrowing signal
3. If fewer than three hypotheses have been rejected: generate a refined hypothesis from a different angle
4. If three consecutive hypotheses have been rejected: return to Exploration Mode

The system does NOT ask "why not?" It generates the next hypothesis from the available signals.

### "Not Sure"
The user cannot evaluate the hypothesis. This typically means:
- The hypothesis is at the wrong level of abstraction
- The user hasn't yet formed a clear enough view of their own goal
- The hypothesis used unfamiliar framing

System response: return to Exploration Mode, Phase A (Goal Abstraction). Do not attempt another hypothesis at the same level.

### "Yes, but..."
The hypothesis direction is confirmed but requires refinement. This is the richest signal.

System response:
1. Lock the confirmed portion of the hypothesis (this dimension is resolved)
2. Extract the "but" as a new constraint or qualifier
3. Generate a scoped hypothesis for the qualifier
4. Continue confirmation loop on the qualifier
5. When all qualifiers are resolved, assemble the composite goal for Goal Lock

Maximum "yes, but" depth: 3 layers before the system must present a Composite Confirmation Summary and request a clean confirmation. On confirmation, the standard `CONFIDENCE_EVALUATION → GOAL_LOCKED → GOAL_PREVIEW` path runs — Goal Lock is never bypassed.

---

## Hypothesis Versioning

Each hypothesis generated in a session is assigned a version number and permanently stored in the session record. Hypotheses are immutable once created — they may be superseded but never edited.

The version history enables:
- Debugging: understanding why the session converged or failed
- Minimal UOM training (MVP): the sequence of rejected/confirmed hypotheses is a learning signal
- Audit: showing the path from initial input to locked goal

---

## Hypothesis Templates by Goal Type

Templates guide structure. The system adapts them to natural user language — hypotheses must never feel formulaic.

**Achievement Goal**
> "I think your real goal is [achieving X] by [timeframe or condition], so that [deeper value]. Is that right?"

**Problem Resolution**
> "I think you're trying to [resolve / eliminate X] so that [normal state] is restored. Is that it?"

**Capability / Transition**
> "I think you want to [gain / develop X] so you can [do / become Y]. Is that what you're after?"

**Validation / Discovery**
> "I think you want to [understand / test X] well enough to decide whether to [action Y]. Does that capture it?"

**Constraint Navigation**
> "I think you want [X], and the main constraint is [limitation]. Is that the right frame?"

---

## What Hypotheses Are Not

- A hypothesis is not a task plan. It does not specify how the goal will be achieved.
- A hypothesis is not a final goal. Goal Lock has not occurred until the dual conditions are met.
- A hypothesis is not a menu item. The system commits to one hypothesis at a time; it does not present options.
- A hypothesis is not negotiable in its form. The user can only confirm, reject, or qualify — they cannot edit the hypothesis directly.
