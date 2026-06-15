# Transcript 01: Successful Goal Lock

**Scenario:** User provides an ambiguous input. System runs Exploration, generates a hypothesis, handles a "yes, but" qualifier, and reaches Goal Lock through the standard path.

**Use this transcript to understand:** The complete happy-path flow from vague input to `execution_authorized`.

---

## Transcript

```
USER:   我想做一个品牌。

---

[OFP enters Exploration Mode — Phase A: Goal Abstraction]

SYSTEM: 我想先了解一下大方向——这件事和你的职业发展有关，还是更多是个人表达？

USER:   更多是个人表达。

---

[Exploration Phase B: Goal Decomposition]

SYSTEM: 明白了。你最终想通过这个品牌达到的是——被更多人认识，还是为自己创造收入？

USER:   被认识，但如果能有收入就更好了。

---

[Exploration exits — stable hypothesis can be formed]
[OFP generates Outcome Hypothesis v1]

SYSTEM: 我的理解是，你想建立一个能体现个人审美或想法的品牌，让更多人看到你。收入不是首要目标，但如果有的话更好。这是你的目标吗？

USER:   是，但我希望先从服装方向切入。

---

[OFP receives YES_BUT — enters Goal Refinement]
[Confirmed: "建立体现个人审美的品牌，让更多人看到你"]
[Qualifier: "从服装方向切入"]

[OFP generates Outcome Hypothesis v2 — scoped to qualifier]

SYSTEM: 好的，所以你会以服装作为品牌的起点，通过服装来表达你的美学风格，并借此建立个人影响力。是这样吗？

USER:   对，就是这样。

---

[OFP receives YES]
[Confidence evaluation: LLM 0.88, Protocol 0.79, Final 0.827 — above threshold 0.75]
[Goal Lock issued]

[Goal Preview generated]

SYSTEM: 让我确认一下我们的目标：

        目标：建立一个以服装为切入点的个人品牌，通过服装表达个人审美，建立个人影响力。

        成功标准：品牌有可辨识的风格，形成稳定的受众群体，获得社群认可。

        约束条件：以服装品类为起点；收入增长是附带目标而非核心驱动。

        不在此次范围内：产品大规模商业化、融资、团队建设。

        这是你确认的目标吗，我们可以开始了吗？

USER:   可以，开始吧。

---

[goal_preview_confirmed]
[execution_authorized emitted]
[OLR emitted]
```

---

## Event Sequence

```
session_started
exploration_started { phase: "GOAL_ABSTRACTION" }
exploration_question_ready { question_id: "q1", phase: "GOAL_ABSTRACTION" }
  // "这件事和你的职业发展有关，还是更多是个人表达？"
exploration_phase_changed { to_phase: "GOAL_DECOMPOSITION" }
exploration_question_ready { question_id: "q2", phase: "GOAL_DECOMPOSITION" }
  // "被更多人认识，还是为自己创造收入？"
exploration_completed { confirmed_elements: ["个人表达", "影响力优先于收入"] }
hypothesis_generated { version: 1, final_confidence: 0.72, confidence_band: "MEDIUM" }
hypothesis_ready { hypothesis_id: "h1", version: 1 }
confirmation_received { response: "YES_BUT", qualifier_text: "先从服装方向切入" }
goal_refinement_started { confirmed_portion: "建立体现个人审美的品牌", qualifier: "从服装方向切入", yes_but_count: 1 }
hypothesis_generated { version: 2, final_confidence: 0.827, confidence_band: "HIGH" }
hypothesis_ready { hypothesis_id: "h2", version: 2 }
confirmation_received { response: "YES" }
confidence_evaluated { final_confidence: 0.827, threshold: 0.75, threshold_met: true }
goal_lock_confirmed { lock_id: "lock_001", locked_goal: "建立以服装为切入点的个人品牌..." }
goal_preview_ready { preview_id: "prev_001", goal: "...", success_criteria: "...", constraints: [...], non_goals: [...] }
goal_preview_confirmed
execution_authorized { locked_goal: "...", success_criteria: "...", constraints: [...], non_goals: [...] }
olr_emitted { record.session_end_reason: "EXECUTION_AUTHORIZED", record.turns_to_lock: 2 }
```

---

## OLR (OutcomeLearningRecord)

```json
{
  "record_id": "olr_001",
  "session_id": "ses_001",
  "user_id": "usr_opaque",
  "raw_input": "我想做一个品牌。",
  "hypothesis_path": [
    {
      "version": 1,
      "hypothesis_text": "你想建立一个能体现个人审美或想法的品牌，让更多人看到你。收入不是首要目标，但如果有的话更好。",
      "response": "YES_BUT",
      "qualifier": "先从服装方向切入"
    },
    {
      "version": 2,
      "hypothesis_text": "你会以服装作为品牌的起点，通过服装来表达你的美学风格，并借此建立个人影响力。",
      "response": "YES",
      "qualifier": null
    }
  ],
  "locked_goal": "建立以服装为切入点的个人品牌，通过服装表达个人审美，建立个人影响力。",
  "goal_type": "ACHIEVEMENT",
  "turns_to_lock": 2,
  "goal_preview_confirmed": true,
  "session_end_reason": "EXECUTION_AUTHORIZED",
  "exploration_phases_used": ["GOAL_ABSTRACTION", "GOAL_DECOMPOSITION"],
  "final_confidence": 0.827
}
```

---

## Notes

- The system never asked "what do you want?" — it moved directly to a binary exploration question.
- The "yes, but" qualifier was handled without re-entering full Exploration Mode — only a scoped hypothesis was generated.
- Goal Preview content was derived entirely from confirmed elements and the resolved qualifier.
- `execution_authorized` was emitted only after Goal Preview confirmation, not after the earlier "yes."
