# Evaluation

Model: qwen2.5vl:7b. 30 synthetic labelled cases. Each variant starts with an empty database. Latency covers first-event processing. Field accuracy includes nulls. Costs cover reported successful calls; failed requests may incur additional charges.

|Prompt|Score accuracy|Hot recall|Field accuracy|Routing|Duplicates|Seconds/lead|USD/lead|
|---|---:|---:|---:|---:|---:|---:|---:|
|v1|90.0%|66.7%|89.5%|86.7%|100.0%|6.4011|0.0|
|v2|90.0%|66.7%|93.3%|90.0%|100.0%|6.5952|0.0|

## v1

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|4|2|0|80.0%|66.7%|
|Warm|1|9|0|81.8%|90.0%|
|Cold|0|0|14|100.0%|100.0%|

### Failure analysis

- case-1: expected Hot, predicted Hot; route booking; evidence 9/9 need +4, budget +2, timeline +2, decision_maker +1; mismatched fields: need.
- case-2: expected Hot, predicted Warm; route followed; evidence 6/9 need +4, budget +2; mismatched fields: need, timeline.
- case-5: expected Hot, predicted Warm; route followed; evidence 6/9 need +4, budget +2; mismatched fields: need, timeline.
- case-7: expected Warm, predicted Warm; route followed; evidence 6/9 need +4, budget +2; mismatched fields: need.
- case-8: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-9: expected Warm, predicted Warm; route review; evidence 5/9 need +4, decision_maker +1; mismatched fields: none.
- case-10: expected Warm, predicted Hot; route booking; evidence 8/9 need +4, budget +2, timeline +2; mismatched fields: need, budget.
- case-11: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-12: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-13: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-15: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-17: expected Cold, predicted Cold; route review; evidence 0/9 ; mismatched fields: need.
- case-18: expected Cold, predicted Cold; route review; evidence 0/9 ; mismatched fields: contact.
- case-19: expected Cold, predicted Cold; route review; evidence 0/9 ; mismatched fields: need.
- case-21: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-22: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-23: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-29: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need, timeline.
- case-30: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.

## v2

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|4|2|0|80.0%|66.7%|
|Warm|1|9|0|81.8%|90.0%|
|Cold|0|0|14|100.0%|100.0%|

### Failure analysis

- case-2: expected Hot, predicted Warm; route followed; evidence 6/9 need +4, budget +2; mismatched fields: need, timeline.
- case-5: expected Hot, predicted Warm; route followed; evidence 6/9 need +4, budget +2; mismatched fields: need, timeline.
- case-10: expected Warm, predicted Hot; route booking; evidence 8/9 need +4, budget +2, timeline +2; mismatched fields: budget.
- case-11: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-15: expected Cold, predicted Cold; route parked; evidence Explicit low buying intent; mismatched fields: need.
- case-18: expected Cold, predicted Cold; route review; evidence 0/9 ; mismatched fields: contact.
- case-19: expected Cold, predicted Cold; route review; evidence 0/9 ; mismatched fields: need.
- case-22: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-23: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.
- case-29: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need, timeline.
- case-30: expected Warm, predicted Warm; route followed; evidence 4/9 need +4; mismatched fields: need.

## Choice and limitations

Prefer the variant with the highest Hot recall, then routing accuracy, then extraction accuracy and lower cost. Selected: v2

V2 adds explicit evidence and negation guidance. Hot scoring does not require a buyer title when supported need, budget and urgency are present. Low-confidence cases enter review. See per-case evidence in results.json.