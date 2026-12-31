# Evaluation findings

Two versioned extraction prompts ran against the same 30 synthetic leads using local Qwen2.5-VL 7B. Each prompt started with an empty CRM. Three duplicate scenarios included extra same-event and cross-channel submissions. Qualification extraction, CRM writes, routing decisions and simulated delivery ran together. The 30 labels comprise six Hot, ten Warm and fourteen Cold leads. The fixture groups cover five obvious examples of each class, five incomplete enquiries, three duplicate scenarios, four adversarial or sensitive cases and three noisy messages.

| Metric | Live v1 | Live v2 |
|---|---:|---:|
| Correct priority | 27 / 30 | 27 / 30 |
| Hot recall | 4 / 6 | 4 / 6 |
| Correct route | 26 / 30 | 27 / 30 |
| Exact field matches, including nulls | 188 / 210 | 196 / 210 |
| Correct duplicate handling | 3 / 3 | 3 / 3 |
| Model failures requiring fallback | 1 | 0 |
| Mean elapsed seconds per initial event | 6.40 | 6.60 |
| API cost per lead using local inference | $0 | $0 |

**Selected prompt: v2.** It tied v1 on priority and Hot recall, matched eight more fields and routed one additional lead correctly. Both the underlying evidence and each mismatch are available in the [live results](qwen2.5vl-7b/results.json). The [live report](qwen2.5vl-7b/report.md) includes confusion matrices and per-class precision and recall.

## Failure analysis and final rules

- **Case 2, urgent portal project.** Both prompts extracted “20 days” from “within 20 days”. The original timeline matcher dropped the urgency points and routed a Hot lead to follow-up. The final rule accepts the short duration as evidence.
- **Case 10, integration with pending budget.** Both models supplied “pending” as the budget span. The original rule rewarded the populated field. The final check requires a positive numeric amount and rejects explicit pending-budget language.
- **Case 5, chatbot project.** Both prompts omitted “this month”. The final workflow recovers a deadline attached directly to the named project when the model omits it. Tests cover invoice timing and negation. A second evaluation set should test whether date recovery improves recall without treating unrelated invoice dates as delivery deadlines.
- **Case 9, founder exploring CRM.** V1 exhausted validation attempts. The conservative fallback retained Warm priority and handed the lead to a person. V2 produced usable structured evidence and sent the expected follow-up.

The [final-rules replay](qwen2.5vl-7b/rules-replay.md) feeds the stored model evidence and recorded failure outcomes back through the updated workflow. V2 reached **30/30 correct priorities, 30/30 correct routes, 6/6 Hot leads captured and 3/3 duplicate scenarios passed**. This replay measures the effect of the code changes on the same examples used to diagnose them. It does not estimate performance on unseen leads. Run `python verify_evidence.py` to reproduce it. To run the final code with fresh model calls and preserve the original measurements, use `python evaluate.py --out reports/fresh-run` with the model settings from the README.
