# Boundary Conditions

## Overview

Boundary conditions define what happens at the edges — when inputs are ambiguous, when cycles run too long, when users behave unexpectedly, and when the system reaches its limits. A protocol that only works in the ideal case is not a protocol.

This document covers every known edge case and the system's defined response to each.

---

## 1. Hypothesis Generation Failures

### 1.1 — System Cannot Generate Any Hypothesis

**Condition:** After Exploration Mode completes both phases, the system still cannot produce a hypothesis with confidence ≥ 0.40 (Very Low band).

**Cause:** Input is too abstract, context is entirely missing, or the user has provided contradictory signals across the session.

**System Response:**
1. Do not present a hypothesis.
2. Issue a **Minimum Foothold Question** — the single most useful binary question that would enable at least partial Exploration.

The Minimum Foothold Question targets the highest-leverage unknown dimension. It is still binary.

Example:
> "Before we go further — is this about something you want to achieve in your professional life, or your personal life?"

This is the only circumstance in OFP where the system may ask a question without presenting a hypothesis first. It is a last resort, not a general pattern.

3. After the Minimum Foothold Question is answered, re-enter Exploration Mode Phase A.

---

### 1.2 — Duplicate Hypothesis Generated

**Condition:** The system generates a hypothesis that is substantively identical to one already rejected in this session.

**Prevention:** The protocol layer must check generated hypotheses against the session's rejection history before surfacing them.

**System Response:** Discard silently, regenerate. The user is never shown a duplicate hypothesis.

**Cycle cap:** If three generation attempts produce duplicates (unlikely but possible with limited context), return to Exploration Mode.

---

### 1.3 — Hypothesis Rejected Three Times Consecutively

**Condition:** The user has said "no" to three consecutive hypotheses without any "yes" or "yes, but" response.

**System Response:**
1. Do not generate a fourth hypothesis immediately.
2. Return to Exploration Mode Phase A.
3. If the session has already been through Exploration once, issue a Minimum Foothold Question on the most contested dimension (based on rejection patterns).
4. If the session has already been through Exploration twice and three more hypotheses are rejected: present a **Session Reset Option** — a protocol-defined offer to start fresh with a different framing.

Repeated rejection signals that the system's model of the user's goal space is fundamentally incorrect, not that individual hypotheses are slightly wrong.

---

## 2. Confidence Boundary Conditions

### 2.1 — User Confirms but Confidence Below Threshold

**Condition:** User says "yes" but Final Confidence < Threshold.

**System Response:**
1. Do not issue Goal Lock.
2. Do not explain confidence to the user.
3. Generate a scoped follow-up hypothesis targeting the detected ambiguity.
4. Present it as a natural extension of the confirmed hypothesis, not as a re-examination.

Example:
> User confirmed: "Yes, I want a job in AI."
> Confidence: 0.55 (below 0.75 default threshold)
> System detects: geography dimension unresolved.
>
> System: "Great — and is location important? For instance, are you open to relocating or focused on a specific city?"

This is not a violation of the no-option-list rule — it is a dimension question with a binary framing.

---

### 2.2 — LLM and Protocol Confidence Diverge Significantly

**Condition:** |LLM Confidence – Protocol Confidence| > 0.40.

This signals that the LLM believes the goal is clear but session signals show instability (or vice versa).

**System Response:**
- If LLM Confidence >> Protocol Confidence: Trust Protocol. The session has more contradictions or revisions than the LLM is accounting for. Lower the effective confidence. Do not lock.
- If Protocol Confidence >> LLM Confidence: Investigate. Re-examine the hypothesis. A high Protocol score with low LLM confidence often means the session is consistent but the hypothesis itself is weakly stated. Rephrase and represent before locking.

---

### 2.3 — Confidence Never Reaches Threshold

**Condition:** After 5+ confirmation cycles, Final Confidence has not exceeded the threshold, despite multiple attempts.

**System Response:**
1. If Protocol Confidence is consistently high but LLM Confidence is low: suspect that the goal is clear but the hypothesis language is wrong. Force a hypothesis rephrase.
2. If Protocol Confidence is consistently low: the session has accumulated too many contradictory signals. Present a **Contradiction Summary** to the user — a natural-language statement noting that several different directions have come up, and asking which to prioritize.
3. If no resolution after Contradiction Summary: offer Session Reset.

Contradiction Summary example:
> "I've noticed we've explored a few different directions — career change, side income, and skill development. Which of these is most important to focus on right now?"

This is a scoped option — not a general menu, but a synthesis of the session's own signal. It is permitted because the options are derived from confirmed session content, not presented as pre-authored choices.

---

## 3. User Behavior Boundary Conditions

### 3.1 — User Provides No Input (Empty or Null)

**Condition:** The user submits an empty message or a message with no interpretable content.

**System Response:** Do not enter hypothesis generation. Prompt naturally for any starting point, without asking "what do you want?"

Example:
> "Whenever you're ready — what's on your mind?"

---

### 3.2 — User Provides Extremely Vague Input

**Condition:** Input is a single word or non-specific phrase ("help," "stuff," "I don't know").

**System Response:** Enter Exploration Mode Phase A immediately. Do not attempt hypothesis generation from this input.

The first Exploration question targets the broadest useful dimension: professional vs. personal, problem vs. opportunity, short-term vs. long-term.

---

### 3.3 — User Abandons Mid-Session

**Condition:** The user stops responding during a Hypothesis cycle, Exploration, or Goal Preview.

**System Response:**
1. Preserve session state (partial confirmations, rejected hypotheses, any "yes, but" qualifiers received).
2. On session resume, present a brief summary of where the session was and offer to continue from that point.
3. Do not regenerate hypotheses that were already confirmed.
4. Do not carry over Goal Lock state across sessions (MVP: each session starts fresh with session state preserved only within the session).

---

### 3.4 — User Changes Goal Mid-Session

**Condition:** After a hypothesis has been confirmed (or even after Goal Lock), the user expresses a new or contradictory goal.

**System Response:**
1. Acknowledge the change without judgment.
2. If Goal Preview has not yet been shown: invalidate the existing hypothesis. Return to Exploration with the new input as context.
3. If Goal Preview has been shown and user confirmed: present a **Goal Revision Notice** — explicitly note that the confirmed goal will be replaced, confirm that this is the user's intent, then return to Exploration.
4. Do not silently discard a confirmed goal. The change must be made explicit.

---

### 3.5 — Contradictory "Yes, but" Qualifiers

**Condition:** The user adds qualifiers that contradict each other across multiple "yes, but" responses.

Example: "Yes, but it has to be in Shanghai" followed later by "Yes, but I can't relocate, so only Jinhua."

**System Response:**
1. Detect the contradiction via Protocol layer signal tracking.
2. Surface it explicitly, as a natural observation — not an error message.

Example:
> "I want to make sure I understand — earlier you mentioned Shanghai, and just now Jinhua. Which city is the priority?"

This is one of the few cases where the system references its own session history explicitly to the user.

---

### 3.6 — "Yes, but" Depth Exceeds Three Layers

**Condition:** Three "yes, but" responses have been processed and more qualifiers are being added.

**Risk:** Infinite refinement. The goal never locks because new qualifiers keep arriving.

**System Response:**
1. After the third "yes, but" qualifier, do not continue the refinement loop.
2. Assemble a **Composite Confirmation Summary** from all confirmed elements and qualifiers so far. Present it as a "let me make sure I have this right" moment — not as a Goal Preview.
3. If the user confirms the Composite Confirmation Summary: run the standard `CONFIDENCE_EVALUATION → GOAL_LOCKED → GOAL_PREVIEW` path. The Goal Lock invariant is never bypassed.
4. If the user adds more qualifiers at this point: incorporate them into the summary and re-present once. Do not re-enter the Hypothesis cycle.

The Composite Confirmation Summary is a convergence mechanism, not an alternate route to execution. `GOAL_LOCKED` and `GOAL_PREVIEW` must still occur before `execution_authorized` is emitted.

---

## 4. Goal Lock Boundary Conditions

### 4.1 — Goal Preview Rejected After Goal Lock

**Condition:** The user said "yes" to the hypothesis, Goal Lock was issued, but during Goal Preview, the user says "that's not right."

**System Response:**
1. Do not execute.
2. Invalidate the Goal Lock record.
3. Preserve all confirmed session elements (geography, constraints, etc.).
4. Return to Hypothesis Generation — the preserved elements serve as context. The system generates a corrected hypothesis that incorporates them.

Goal Preview rejection is not a failure state. It is a safety net that caught a premature lock. The protocol accounts for it.

---

### 4.2 — Implementor Sets Threshold at 1.0

**Condition:** An implementor configures the Goal Lock threshold at 1.0 (maximum certainty required).

**Risk:** No session will ever lock (Final Confidence is never exactly 1.0 in practice).

**Guidance:** The protocol specification should document that 1.0 is not a valid production threshold. The maximum recommended threshold is 0.95. Implementors setting above 0.90 should be warned that sessions may frequently fail to lock.

---

### 4.3 — Implementor Sets Threshold at 0.0

**Condition:** An implementor configures the threshold at 0.0 (lock on any user confirmation).

**Risk:** Goal Lock becomes purely user-confirmation-driven with no Protocol signal required. This removes the system's right to withhold lock. Sessions will lock on poorly-formed confirmations.

**Guidance:** The protocol specification documents that 0.0 is not a recommended configuration. It may be appropriate for low-stakes use cases (casual assistants) but negates the protocol's core protection against premature lock. Implementors must explicitly acknowledge this tradeoff.

---

## 5. Exploration Mode Boundary Conditions

### 5.1 — Exploration Mode Does Not Converge

**Condition:** Exploration Mode Phase A runs for 3+ cycles without producing a stable Outcome direction.

**Cause:** User's goal space is genuinely unclear, or the system's Abstraction questions are not landing.

**System Response:**
1. Switch to Phase B (Goal Decomposition) using the most confirmed element so far, even if it's weak.
2. If Phase B also fails to converge after 3 cycles: issue Minimum Foothold Question.
3. If Minimum Foothold Question does not unlock the session: offer Session Reset.

---

### 5.2 — User Confirms Exploration Abstraction But Outcome Is Still Ambiguous

**Condition:** User confirms "career outcome" in Phase A, but this still does not produce a stable hypothesis (too many sub-types of career outcome are possible).

**System Response:** Remain in Exploration Phase B. Decompose the confirmed category before generating a hypothesis. Do not force a hypothesis at low confidence.

---

## 6. Session Reset

Session Reset is the protocol's defined escape from an unresolvable session. It is offered only after all other mechanisms have been attempted.

**What Session Reset does:**
1. Preserves all session data (for minimal UOM seeding).
2. Clears the active session state.
3. Returns to IDLE.
4. Presents a single reframe question to open the next attempt from a different angle.

**What Session Reset does NOT do:**
1. Delete session history (the OLR is emitted to the Memory Adapter; OFP Core does not retain it).
2. Change the user's actual goal (that hasn't changed — only the system's ability to identify it).
3. Allow the user to input an option list (the protocol's binary confirmation constraint remains in force).

Session Reset is a last resort. A well-implemented OFP deployment should rarely reach it.
