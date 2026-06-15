# Quickstart

**5 minutes to understand OFP. 15 minutes to integrate it.**

---

## What You're Building

You're adding a goal-discovery layer to your AI system. Before your agent does anything, OFP confirms what the user actually wants.

```
User input
    │
    ▼
[OFP] — asks one binary question at a time until the goal is clear
    │
    ▼
execution_authorized  ← your agent runs only when this arrives
    │
    ▼
Your execution agent
```

---

## The Five-Minute Version

OFP works in a loop:

**1.** User says something. OFP generates its best guess at the real goal.

**2.** OFP asks the user one yes/no question:
> "I think your real goal is X. Is that right?"

**3.** The user responds:
- **Yes** → OFP checks confidence. If sufficient, locks the goal.
- **No** → OFP refines and asks again.
- **Not sure** → OFP zooms out and asks a broader question.
- **Yes, but...** → OFP locks the "yes" part, refines the "but."

**4.** When both the user and OFP's confidence agree, the goal is **locked**.

**5.** OFP presents a **Goal Preview** (goal + success criteria + constraints + non-goals). User confirms.

**6.** OFP emits `execution_authorized`. Your agent runs.

That's it. OFP never asks open-ended questions. It never presents option lists. One hypothesis at a time.

---

## Integration in Six Steps

### Step 1: Start a session

```python
session = ofp.start_session(
    user_id="usr_opaque",
    message="I want to build an AI product",
    threshold=0.75          # Goal Lock confidence threshold
)
```

### Step 2: Route events from OFP

```python
execution_gate = False

while not session.terminal:
    event = session.next_event()

    if event.type == "exploration_question_ready":
        # Step 3: Render and collect
        display(event.question_text)
        response = get_user_input()
        session.send_exploration_response(event.question_id, response)

    elif event.type == "hypothesis_ready":
        # Step 3: Render and collect
        display(event.hypothesis_text)
        response, qualifier = get_confirmation()   # yes/no/not_sure/yes_but
        session.send_confirmation(
            confirmation_target_type="HYPOTHESIS",
            confirmation_target_id=event.hypothesis_id,
            response=response,
            qualifier=qualifier
        )

    elif event.type == "composite_summary_ready":
        # Composite Summary before Goal Lock — use summary_id, not hypothesis_id
        display(event.summary_text)
        response, qualifier = get_confirmation()
        session.send_confirmation(
            confirmation_target_type="COMPOSITE_SUMMARY",
            confirmation_target_id=event.summary_id,
            response=response,
            qualifier=qualifier
        )

    elif event.type == "goal_preview_ready":
        # Step 4: Show preview, get final confirmation
        display_goal_preview(event)
        if user_confirms():
            session.confirm_goal_preview(event.preview_id)
        else:
            session.reject_goal_preview(event.preview_id)

    elif event.type == "execution_authorized":
        # Step 5: Open the gate
        execution_gate = True
        locked_payload = event

    elif event.type == "olr_emitted":
        # Step 6: Route to storage (optional)
        if memory_adapter:
            memory_adapter.on_olr_emitted(event.record)
```

### Step 3: Render and collect

Your UI renders `hypothesis_text` and `question_text` as natural language. Collect the response and map it to the four canonical types:

```python
def get_confirmation():
    raw = input()
    if raw in ["yes", "correct", "right", "yep", "yeah"]:
        return "YES", None
    elif raw in ["no", "nope", "wrong", "not quite"]:
        return "NO", None
    elif raw in ["not sure", "maybe", "I don't know"]:
        return "NOT_SURE", None
    elif raw.lower().startswith(("yes but", "yes, but", "right but", "correct but")):
        qualifier = raw.split("but", 1)[1].strip()
        return "YES_BUT", qualifier
```

### Step 4: Render Goal Preview

```python
def display_goal_preview(event):
    print(f"Goal: {event.goal}")
    print(f"Success: {event.success_criteria}")
    print(f"Constraints: {', '.join(event.constraints)}")
    print(f"Out of scope: {', '.join(event.non_goals)}")
    print("Confirm? (yes/no)")
```

### Step 5: Gate your execution

```python
# After the loop ends:
if execution_gate:
    run_your_agent(
        goal=locked_payload.locked_goal,
        success_criteria=locked_payload.success_criteria,
        constraints=locked_payload.constraints,
        non_goals=locked_payload.non_goals
    )
else:
    print("Session ended without a confirmed goal.")
```

### Step 6: Route the OLR (optional but recommended)

```python
# Implement the Memory Adapter interface:
class MyMemoryAdapter:
    def on_olr_emitted(self, record):
        db.insert("olr_records", record)

# Pass it in at session start (from Step 2):
memory_adapter = MyMemoryAdapter()
```

No storage backend? Discard the `olr_emitted` event — OFP works fine without one.

---

## Threshold Reference

Set `threshold` when starting a session:

| Your use case | Threshold |
|---|---|
| Casual chat assistant | 0.60 |
| Planning or advice tool | 0.75 |
| Autonomous agent with real-world actions | 0.90 |

---

## What NOT to Do

```python
# WRONG — never run your agent on goal_lock_confirmed
if event.type == "goal_lock_confirmed":
    run_your_agent(...)   # protocol violation

# WRONG — never show option lists
display("Did you mean: (1) find a job (2) build a product (3) learn a skill?")

# WRONG — never ask why on "no"
if response == "NO":
    display("Can you explain what you actually want?")

# CORRECT — pass "NO" to OFP and let it handle it
session.send_confirmation(event.hypothesis_id, "NO", None)
```

---

## Three Things OFP Handles for You

1. **Exploration** — when input is vague, OFP runs binary questions to narrow the goal space.
2. **Confidence gating** — OFP won't lock a goal if its confidence is below your threshold, even if the user said "yes."
3. **Yes-but depth control** — OFP caps refinement loops and produces a Composite Confirmation Summary instead of looping forever.

---

## Full Documentation

| Document | What it covers |
|---|---|
| [Integration Guide](integration-guide.md) | Full pseudocode, error handling, common mistakes |
| [Events](events.md) | Complete event contract with all payloads |
| [Conformance](conformance.md) | Test cases to verify your implementation |
| [Adapters](adapters.md) | Memory Adapter and UOM Adapter specification |
| [State Machine](state-machine.md) | All states, transitions, and guards |
| [Schemas](schemas.md) | All data structures |

---

## Who Should Not Use OFP

OFP adds a confirmation step before execution. That step is worth it when the cost of executing the wrong goal is high. It's unnecessary when:

- **The goal is already explicit and unambiguous.** If the user says "set a 5-minute timer," there's nothing to discover.
- **The interaction is low-stakes and conversational.** Casual Q&A where no irreversible action follows doesn't need Goal Lock.
- **There is no execution layer.** OFP is designed for systems that *do* something based on the goal. Pure question-answering systems don't need it.
- **Speed is more important than alignment.** Real-time applications where latency matters more than goal correctness.

OFP is for systems where your agent takes meaningful, potentially hard-to-reverse actions — and where the cost of acting on the wrong goal is higher than the cost of one confirmation step.
