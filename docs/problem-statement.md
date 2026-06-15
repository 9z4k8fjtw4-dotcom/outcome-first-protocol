# Problem Statement

## The Root Cause of AI Failure

Current large language models do not fail because they lack capability. They fail because they execute confidently toward the wrong goal.

The failure is not in the execution layer. It is in the goal layer.

---

## Three Levels of the Problem

### P1 — AI Executes the Wrong Goal (Highest Priority)

This is the problem OFP is primarily designed to solve.

When a user says: *"Help me build an AI product,"* the AI begins designing a product. It writes specs, suggests features, proposes architectures. The execution is competent. The direction is wrong.

The user's actual goal might be any of:
- Find a job in the AI industry
- Validate a business hypothesis
- Increase personal income
- Build a professional reputation

None of these require "building an AI product" as the first step. Many of them require something entirely different. The AI executed against the surface request — the Task — rather than the underlying reality — the Outcome.

The cost of this failure is not a wrong sentence. It is wasted hours, misdirected effort, and a user who must now undo what was done and restart from a clearer framing. In agentic contexts where actions are irreversible (emails sent, code deployed, data deleted), the cost is higher still.

**The fundamental issue:** AI systems are trained to respond to what users say. Users express Tasks, not Outcomes. The gap between what is said and what is actually needed is where execution goes wrong.

---

### P2 — Users Do Not Know Their Own Goal

Users do not arrive at AI systems with fully-formed, precisely-stated Outcomes. They arrive with:
- A vague idea
- An emotional need
- A direction
- A solution they've already half-decided on

When a user says *"I want to learn Python,"* that is not an Outcome. It is a proposed solution. The real Outcome hiding behind it might be:
- Career change into software engineering
- Automation of repetitive work tasks
- Building a side project
- Getting a promotion

Each of these requires a different path. Learning Python might be correct for some, irrelevant for others. A system that takes "learn Python" at face value and executes accordingly has not helped the user — it has helped the user's stated task while potentially ignoring their actual life situation.

**The fundamental issue:** Users cannot be expected to fully articulate their Outcomes before engaging a system. The system must help users discover what they actually want — not assume the articulation is already complete.

---

### P3 — AI Does Not Understand the Individual User Across Time

The same phrase means different things from different users.

*"I want to build a brand"* from a freelance designer means something different than the same phrase from a first-time founder or a corporate marketer.

Systems that treat all users identically will systematically misinterpret users whose language patterns diverge from the training distribution. A system that interacts with the same user over many sessions accumulates no memory of what that user's language actually maps to in terms of real Outcomes.

**The fundamental issue:** Without a persistent model of how a specific user's language maps to their actual intent, every session starts from zero. The system cannot improve its first-guess accuracy because it does not remember what it learned.

*Note: P3 is deferred to v2. The User Outcome Model (UOM) is not in scope for MVP. MVP addresses P1 and P2.*

---

## Why Existing Approaches Fail

| Approach | Failure Mode |
|---|---|
| Literal interpretation | Executes against surface task, not Outcome |
| Presenting option menus | Shifts cognitive burden to user; doesn't help users who don't know what they want |
| Open-ended clarification ("what do you mean?") | Returns the problem to the user without reducing uncertainty |
| Asking multiple questions | Compounds confusion; hard to track what's been resolved |
| Acting then asking for feedback | Correction cost exceeds prevention cost; may produce irreversible actions |
| One-size-fits-all interpretation | Cannot account for individual user language patterns |

All of these approaches share a common flaw: they treat goal-understanding as the user's responsibility. OFP reassigns that responsibility to the system.

---

## The Specific Gap OFP Fills

OFP is not a general intelligence layer. It is a narrow protocol that fills the gap between user expression and execution alignment.

It covers exactly three responsibilities:

1. **Goal Discovery** — Help the user surface their real Outcome through structured hypothesis-confirmation cycles.
2. **Goal Validation** — Confirm that the surfaced goal accurately reflects the user's intent before any execution begins.
3. **Goal Lock** — Establish a formal, confirmed, documented goal that downstream execution systems can act on with confidence.

OFP does not execute. OFP does not remember across sessions (in MVP). OFP does not replace the AI system. OFP is the layer that ensures the AI system is pointed at the right target before it moves.

---

## The Cost of Not Solving This

In low-stakes contexts: minor inefficiency, slight frustration, a few extra exchanges.

In high-stakes contexts:
- An agent that autonomously takes actions based on a misunderstood goal
- A business decision supported by AI analysis that answered the wrong question
- A product built toward the wrong user need
- A document, email, or communication sent with the wrong intent

The asymmetry is stark: **one binary confirmation question costs seconds. Executing against the wrong goal can cost days.**

OFP is designed around this asymmetry.
