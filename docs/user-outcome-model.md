# User Outcome Model (UOM)

## Status: Ecosystem Adapter — Not OFP Core

The User Outcome Model is **not part of OFP Core**, in MVP or in any future version.

The UOM is an **ecosystem adapter**: an optional capability that any implementor may build by consuming OFP's `OutcomeLearningRecord` events and implementing the `read_uom_signals(user_id)` interface that OFP Core calls at hypothesis generation time. If no UOM Adapter is registered, OFP continues to function — first-hypothesis accuracy is simply lower.

This document defines the UOM concept, the interface OFP Core expects, the OLR data the UOM Adapter consumes, and the design constraints a compliant UOM Adapter must satisfy.

---

## What the UOM Is

The User Outcome Model is a persistent, per-user record of how that user's natural language maps to their real Outcomes over time.

Its purpose is to improve first-hypothesis accuracy — enabling the system to correctly guess a user's Outcome on the first attempt, rather than requiring multiple confirmation cycles.

The core insight the UOM encodes:

> The same phrase means different things from different users.
> The same user's phrase means different things at different points in their life.
> A system that learns these mappings individually becomes dramatically more useful than one that treats all users identically.

**The vision:** Shift from *"AI gets smarter"* to *"AI gets better at understanding this specific user."*

---

## Why UOM Is Deferred

### MVP Must Validate the Core Mechanism First

The value of UOM depends entirely on whether the core Exploration → Hypothesis → Confirmation → Goal Lock → Preview cycle works at all. If the MVP proves that users are willing to confirm hypotheses and that the process reduces misaligned execution, UOM becomes clearly worth building. If the MVP reveals that the core cycle is flawed, UOM would be built on a broken foundation.

Deferred.

### UOM Requires Volume to Function

A model that learns from confirmations needs a meaningful number of confirmation events before it can influence hypothesis generation. A single session produces too few events. Cross-session data accumulation is required. This infrastructure does not belong in MVP.

### UOM Raises Privacy Considerations Not in MVP Scope

Storing user intent history across sessions is a different category of data than session state. It requires explicit consent, retention policies, deletion mechanisms, and potentially regulatory compliance depending on the domain. MVP does not address this.

---

## What MVP Records: Outcome Learning Record (OLR)

Even though the UOM is not built in MVP, every ended session produces an **Outcome Learning Record (OLR)** that will serve as training data for the v2 UOM. An ended session includes any session that reached `execution_authorized`, was reset, expired, or was abandoned — not only sessions that achieved Goal Lock.

The OLR is not a conversation transcript. It captures only the Outcome Discovery process: what the user expressed, what the system guessed at each step, and how the user responded. This is precisely the signal the v2 UOM needs to learn the mapping between user language and real intent.

**OutcomeLearningRecord (per session):**

```
{
  record_id:    string,
  session_id:   string,
  user_id:      string,            // anonymized or opaque

  raw_input:    string,            // user's first expression of need

  hypothesis_path: [               // the core learning signal
    {
      version:          int,
      hypothesis_text:  string,    // the system's exact hypothesis
      response:         "yes" | "no" | "not_sure" | "yes_but",
      qualifier:        string | null  // content of "but" if yes_but
    }
  ],

  locked_goal:           string | null,
  goal_type:             string | null,
  turns_to_lock:         int | null,
  goal_preview_confirmed: boolean | null,

  session_end_reason:    "execution_authorized" | "reset" | "expired" | "abandoned",
  final_confidence:      float | null
}
```

**What this enables in v2:**

When a returning user says "我想做一个品牌," the UOM reads their past OLRs and computes:

```
Prior distribution for this user + this input pattern:
  商业变现  → 22%
  个人表达  → 68%
  兴趣探索  → 10%
```

The system generates "个人表达" as its first hypothesis — and is right significantly more often than a cold-start system would be.

Without `hypothesis_path`, the UOM can only observe final outcomes. With it, the UOM learns which *directions were explored and rejected*, which is the precise signal needed to avoid repeating wrong guesses.

---

## v2 UOM Design Principles (Forward Guidance)

When the UOM is built in v2, the following principles must govern its design:

### 1. Confirmation-Based Learning, Not Outcome-Based Learning

The UOM learns from the moment of confirmation — what hypothesis was confirmed, how many attempts it took, what qualifiers were added. It does NOT require tracking whether the subsequent execution was successful. Confirmation signal is earlier, cheaper, and more directly tied to goal alignment than execution outcome.

### 2. Intent Mapping, Not Behavior Profiling

The UOM maps user language to user Outcomes. It does not profile user behavior, personality, preferences, or patterns beyond what is directly relevant to goal discovery. The UOM is a narrow tool for a narrow purpose.

### 3. Transparency and User Control

Users must be able to:
- Know that a UOM exists for them
- View what has been recorded
- Delete their UOM data
- Opt out of UOM-based hypothesis generation

### 4. Cross-Session, Not Cross-User

UOM data is per-user. One user's mappings are never used to influence hypothesis generation for another user. The UOM is about individual understanding, not aggregate pattern-matching.

### 5. Graceful Degradation

A session with no UOM (new user, UOM disabled, UOM deleted) must function identically to a session with UOM, except that first-hypothesis accuracy will be lower. UOM is an enhancement, not a dependency.

### 6. Decay and Recency Weighting

User language and user goals change over time. A confirmation from 18 months ago should carry less weight than one from last week. The UOM must implement recency weighting and eventually decay older signals to avoid learning from stale user states.

---

## How v2 UOM Influences Hypothesis Generation

In v2, UOM data is added as Layer 4 input to hypothesis generation:

```
Hypothesis = LLM(
  current_input,         // Layer 1
  session_state,         // Layer 2
  protocol_rules,        // Layer 3
  uom_signals            // Layer 4 (v2 only)
)
```

UOM signals provided at hypothesis generation time:

- **Input pattern match:** Has this user expressed similar language before? What did it resolve to?
- **Common qualifiers:** Does this user frequently add geographic, temporal, or quality constraints?
- **Average turns to lock:** How many confirmation rounds does this user typically need?
- **Common goal categories:** What types of Outcomes has this user confirmed in the past?
- **Rejection patterns:** What types of hypotheses does this user consistently reject?

These signals shift the probability distribution over possible Outcomes, improving the first-hypothesis accuracy over time.

---

## What UOM Is Not

- **UOM is not a memory system.** It does not store conversation transcripts, personal details, or general facts about the user. It stores confirmation events and their associated signals — nothing more.
- **UOM is not a user profile.** It is an intent-mapping model. It answers one question: "Given this user's history, what Outcome is most likely when they express this kind of input?"
- **UOM is not shared.** No aggregation of UOM data across users is permitted in any form that could reverse-identify an individual.
- **UOM is not required for OFP to function.** It is an optimization layer. The core protocol operates without it.

---

## Success Metrics for v2 UOM

| Metric | Definition | Target |
|---|---|---|
| First-hypothesis accuracy | % of sessions where first hypothesis is confirmed | Improve from MVP baseline by ≥ 20% |
| Average turns to lock | Mean confirmation rounds per session | Reduce from MVP baseline by ≥ 30% |
| UOM hit rate | % of sessions where UOM data contributed a correct signal | > 60% after sufficient history |
| Recall precision | Sessions where UOM improved accuracy vs. sessions where it introduced error | Positive net improvement |
