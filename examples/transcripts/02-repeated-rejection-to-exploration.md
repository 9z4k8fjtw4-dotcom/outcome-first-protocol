# Transcript 02: Repeated Rejection → Exploration Restart

**Scenario:** User's input is ambiguous and the system's initial hypothesis guesses are all wrong. After three consecutive rejections, the system returns to Exploration Mode rather than generating a fourth hypothesis.

**Use this transcript to understand:** How OFP handles repeated hypothesis failure gracefully, without asking "why not?" and without presenting option lists.

---

## Transcript

```
USER:   I want to learn something new.

---

[OFP: input is ambiguous — system generates first hypothesis from context]
[Hypothesis v1 — confidence: MEDIUM]

SYSTEM: I think your goal is to learn a new technical skill — like programming, data analysis,
        or a tool relevant to your work. Is that right?

USER:   No.

---

[OFP: rejection recorded — no "why not?" asked]
[Hypothesis v2 — shifts dimension: from technical to creative/personal]

SYSTEM: I think your goal is to explore a creative hobby — something like drawing, music,
        or writing — as a way to develop a new side of yourself. Is that right?

USER:   No, that's not it either.

---

[OFP: 2 rejections — shifts dimension again: from skill-type to life-change]

SYSTEM: I think you're looking to make a meaningful transition — like shifting careers
        or entering a completely new field. Is that right?

USER:   No.

---

[OFP: 3 consecutive rejections — return to Exploration Mode]
[exploration_started { reason: "hypothesis_rejected_3x" }]

SYSTEM: Let me take a step back. Is what you want to learn connected to your work and career,
        or is it more for your personal life outside of work?

USER:   It's personal, not work-related.

---

[Exploration Phase B — decompose the "personal" direction]

SYSTEM: Got it. Is this something you'd want to do with other people — like joining a
        community or class — or something you'd explore on your own?

USER:   On my own, at first at least.

---

[Exploration exits — stable hypothesis can be formed]

SYSTEM: I think you want to find a self-directed learning path in something personally
        meaningful to you — something you can explore privately and at your own pace,
        outside of your professional identity. Is that right?

USER:   Yes, exactly.

---

[Confidence evaluation: 0.81 — above threshold]
[Goal Lock → Goal Preview → execution_authorized]
```

---

## Event Sequence

```
session_started
hypothesis_generated { version: 1, confidence_band: "MEDIUM" }
hypothesis_ready { hypothesis_id: "h1", version: 1 }
confirmation_received { response: "NO" }

hypothesis_generated { version: 2, confidence_band: "MEDIUM" }
hypothesis_ready { hypothesis_id: "h2", version: 2 }
confirmation_received { response: "NO" }

hypothesis_generated { version: 3, confidence_band: "LOW" }
hypothesis_ready { hypothesis_id: "h3", version: 3 }
confirmation_received { response: "NO" }

exploration_started { reason: "hypothesis_rejected_3x", phase: "GOAL_ABSTRACTION" }
exploration_question_ready { phase: "GOAL_ABSTRACTION" }
  // "Is this connected to work and career, or personal life?"

exploration_phase_changed { to_phase: "GOAL_DECOMPOSITION" }
exploration_question_ready { phase: "GOAL_DECOMPOSITION" }
  // "With others or on your own?"

exploration_completed
hypothesis_generated { version: 4, confidence_band: "HIGH" }
hypothesis_ready { hypothesis_id: "h4", version: 4 }
confirmation_received { response: "YES" }
confidence_evaluated { final_confidence: 0.81, threshold_met: true }
goal_lock_confirmed
goal_preview_ready
goal_preview_confirmed
execution_authorized
olr_emitted
```

---

## OLR (OutcomeLearningRecord)

```json
{
  "record_id": "olr_002",
  "session_id": "ses_002",
  "user_id": "usr_opaque",
  "raw_input": "I want to learn something new.",
  "hypothesis_path": [
    {
      "version": 1,
      "hypothesis_text": "I think your goal is to learn a new technical skill.",
      "response": "NO",
      "qualifier": null
    },
    {
      "version": 2,
      "hypothesis_text": "I think your goal is to explore a creative hobby.",
      "response": "NO",
      "qualifier": null
    },
    {
      "version": 3,
      "hypothesis_text": "I think you're looking to make a meaningful career transition.",
      "response": "NO",
      "qualifier": null
    },
    {
      "version": 4,
      "hypothesis_text": "I think you want a self-directed learning path in something personally meaningful, explored privately and at your own pace.",
      "response": "YES",
      "qualifier": null
    }
  ],
  "locked_goal": "Find a self-directed, personally meaningful learning path outside of professional identity.",
  "goal_type": "CAPABILITY_TRANSITION",
  "turns_to_lock": 4,
  "goal_preview_confirmed": true,
  "session_end_reason": "EXECUTION_AUTHORIZED",
  "exploration_phases_used": ["GOAL_ABSTRACTION", "GOAL_DECOMPOSITION"],
  "final_confidence": 0.81
}
```

---

## Notes

- The system never asked "why not?" — all three rejections were absorbed silently, and the system simply generated a different hypothesis each time.
- After three rejections, the system shifted to Exploration Mode rather than generating a fourth hypothesis from the same signal pool.
- Hypothesis v4 (generated after Exploration) was correct on the first attempt, demonstrating that Exploration reduces the search space when cold hypothesis generation fails.
- The OLR captures all four hypothesis steps, including the three rejected ones. This is valuable for UOM training: the system learns that when this user says "I want to learn something new," career/technical guesses are wrong — personal/self-directed is right.
