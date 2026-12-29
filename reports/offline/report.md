# Evaluation

Model: offline. 30 synthetic labelled cases. Each variant starts with an empty database. Latency covers first-event processing. Field accuracy includes nulls. Costs cover reported successful calls; failed requests may incur additional charges.

|Prompt|Score accuracy|Hot recall|Field accuracy|Routing|Duplicates|Seconds/lead|USD/lead|
|---|---:|---:|---:|---:|---:|---:|---:|
|v1|100.0%|100.0%|100.0%|100.0%|100.0%|0.0012|0|
|v2|100.0%|100.0%|100.0%|100.0%|100.0%|0.0015|0|

## v1

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|6|0|0|100.0%|100.0%|
|Warm|0|10|0|100.0%|100.0%|
|Cold|0|0|14|100.0%|100.0%|

### Failure analysis

No mismatches in these fixtures. Their small size and shared service vocabulary limit generalization.

## v2

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|6|0|0|100.0%|100.0%|
|Warm|0|10|0|100.0%|100.0%|
|Cold|0|0|14|100.0%|100.0%|

### Failure analysis

No mismatches in these fixtures. Their small size and shared service vocabulary limit generalization.

## Choice and limitations

The offline control bypasses prompts, so identical runs cannot rank them. Run both with a configured model before claiming a prompt improvement.

V2 adds explicit evidence and negation guidance. Hot scoring does not require a buyer title when supported need, budget and urgency are present. Low-confidence cases enter review. See per-case evidence in results.json.