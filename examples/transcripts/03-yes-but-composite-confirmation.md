# Transcript 03: Yes-But Chain → Composite Confirmation Summary

**Scenario:** User confirms the hypothesis direction each time but adds a new qualifier, building up constraints across three "yes, but" responses. On the third, the system issues a Composite Confirmation Summary rather than continuing the refinement loop. After the user confirms the summary, the standard Goal Lock → Goal Preview path runs.

**Use this transcript to understand:** How OFP handles "yes, but" depth limits without bypassing Goal Lock, and the distinction between Composite Confirmation Summary and Goal Preview.

---

## Transcript

```
USER:   帮我找工作。

---

[OFP: input is direct — system generates hypothesis immediately]
[Hypothesis v1]

SYSTEM: 我的理解是，你想找一份新的全职工作。是这样吗？

USER:   是，但要在 AI 行业。

---

[YES_BUT — Goal Refinement starts]
[Confirmed: "找全职工作"]
[Qualifier: "在 AI 行业"]
[yes_but_count: 1]

[Hypothesis v2 — scoped to qualifier]

SYSTEM: 明白了。你想找的是 AI 行业的全职工作。是这样吗？

USER:   对，但地点必须在金华。

---

[YES_BUT — qualifier added]
[Qualifier: "地点在金华"]
[yes_but_count: 2]

[Hypothesis v3 — scoped to new qualifier]

SYSTEM: 好的，所以你在找金华本地的 AI 行业全职工作。是这样吗？

USER:   对，但要双休。

---

[YES_BUT — depth limit reached (yes_but_count: 3)]
[Composite Confirmation Summary triggered — NOT Goal Preview]

SYSTEM: 我来确认一下目前我们明确的内容：

        你在找一份全职工作，行业是 AI，工作地点在金华，要求双休。

        这是完整的条件吗？

USER:   是的，就这些。

---

[Composite Confirmation Summary confirmed]
[Confidence evaluation: LLM 0.85, Protocol 0.91, Final 0.886 — above threshold 0.75]
[goal_lock_confirmed — Goal Lock issued via standard path]

[Goal Preview generated — this is different from the Composite Confirmation Summary]

SYSTEM: 确认目标：

        目标：在金华找到一份 AI 行业的全职工作。

        成功标准：收到并接受一份来自 AI 公司的正式 offer，工作地点在金华，双休制度。

        约束条件：
        - 仅限金华地区
        - 双休（每周两天休息）
        - 全职职位
        - AI 行业

        不在范围内：远程工作、兼职职位、金华以外的职位。

        这是你确认的目标吗？可以开始了吗？

USER:   可以，开始。

---

[goal_preview_confirmed]
[execution_authorized emitted]
[OLR emitted]
```

---

## Event Sequence

```
session_started
hypothesis_generated { version: 1, confidence_band: "MEDIUM" }
hypothesis_ready { hypothesis_id: "h1", version: 1 }
confirmation_received { response: "YES_BUT", qualifier_text: "在 AI 行业" }
goal_refinement_started { confirmed_portion: "找全职工作", qualifier: "在 AI 行业", yes_but_count: 1 }

hypothesis_generated { version: 2, confidence_band: "MEDIUM" }
hypothesis_ready { hypothesis_id: "h2", version: 2 }
confirmation_received { response: "YES_BUT", qualifier_text: "地点必须在金华" }
goal_refinement_started { qualifier: "地点在金华", yes_but_count: 2 }

hypothesis_generated { version: 3, confidence_band: "HIGH" }
hypothesis_ready { hypothesis_id: "h3", version: 3 }
confirmation_received { response: "YES_BUT", qualifier_text: "要双休" }
goal_refinement_started { qualifier: "双休", yes_but_count: 3 }

composite_summary_ready {
  summary_text: "你在找一份全职工作，行业是 AI，工作地点在金华，要求双休。这是完整的条件吗？",
  confirmed_elements: ["全职工作"],
  qualifiers: ["AI 行业", "金华", "双休"]
}
[user confirms composite summary]
confirmation_received { response: "YES" }

// Standard lock path — not bypassed
confidence_evaluated { final_confidence: 0.886, threshold: 0.75, threshold_met: true }
goal_lock_confirmed { lock_id: "lock_003" }
goal_preview_ready {
  goal: "在金华找到一份 AI 行业的全职工作",
  success_criteria: "...",
  constraints: ["仅限金华", "双休", "全职", "AI 行业"],
  non_goals: ["远程工作", "兼职", "金华以外"]
}
[user confirms goal preview]
goal_preview_confirmed
execution_authorized
olr_emitted
```

---

## Key Distinction: Composite Confirmation Summary vs. Goal Preview

| | Composite Confirmation Summary | Goal Preview |
|---|---|---|
| **Triggered by** | yes_but_count > max depth | goal_lock_confirmed |
| **Purpose** | Convergence — collect all qualifiers into one clean confirmation | Authorization — final review before execution |
| **Contains** | Confirmed elements + qualifiers (plain list) | Goal + success criteria + constraints + non-goals (structured) |
| **After user confirms** | Confidence evaluation → Goal Lock → Goal Preview | execution_authorized |
| **Can bypass Goal Lock?** | No — Goal Lock still required | N/A |
| **Shown to user as** | "Let me make sure I have this right..." | Structured goal summary |

---

## OLR (OutcomeLearningRecord)

```json
{
  "record_id": "olr_003",
  "session_id": "ses_003",
  "user_id": "usr_opaque",
  "raw_input": "帮我找工作。",
  "hypothesis_path": [
    {
      "version": 1,
      "hypothesis_text": "你想找一份新的全职工作。",
      "response": "YES_BUT",
      "qualifier": "在 AI 行业"
    },
    {
      "version": 2,
      "hypothesis_text": "你想找 AI 行业的全职工作。",
      "response": "YES_BUT",
      "qualifier": "地点必须在金华"
    },
    {
      "version": 3,
      "hypothesis_text": "你在找金华本地的 AI 行业全职工作。",
      "response": "YES_BUT",
      "qualifier": "要双休"
    }
  ],
  "locked_goal": "在金华找到一份 AI 行业的全职工作，双休制度。",
  "goal_type": "CAPABILITY_TRANSITION",
  "turns_to_lock": 3,
  "goal_preview_confirmed": true,
  "session_end_reason": "EXECUTION_AUTHORIZED",
  "exploration_phases_used": [],
  "final_confidence": 0.886
}
```

Note: `exploration_phases_used` is empty because the input was direct enough to generate an initial hypothesis without entering Exploration Mode. The "yes, but" refinement loop served as the goal disambiguation mechanism instead.

---

## Notes

- Three "yes, but" responses built up the constraint set incrementally: job → AI job → AI job in Jinhua → AI job in Jinhua with weekends off.
- The Composite Confirmation Summary is a **convergence gate**, not an execution gate. It collects all constraints and gets one clean "yes" before moving to Goal Lock.
- Goal Lock and Goal Preview still run in the standard sequence — Composite Confirmation Summary does not bypass them.
- If the user had added a fourth "yes, but" at the Composite Confirmation Summary stage, the system would incorporate it into the summary and re-present once more before proceeding.
