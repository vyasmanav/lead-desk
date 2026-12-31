# Final routing check

The live comparison in report.md records two calls to the full evaluation harness, one per prompt. This replay holds those extracted fields and model failures fixed and applies the current code to the original source events. It checks the scoring changes and cross-channel suppression independently of model sampling. The live report contains measured inference latency and cost.

|Prompt|Score accuracy|Hot recall|Routing|Duplicate handling|
|---|---:|---:|---:|---:|
|v1|100.0%|100.0%|96.7%|100.0%|
|v2|100.0%|100.0%|100.0%|100.0%|

## v1

- case-2 changed from Warm / followed to Hot / booking. Evidence: 8/9 need +4, budget +2, timeline +2.
- case-5 changed from Warm / followed to Hot / booking. Evidence: 8/9 need +4, budget +2, timeline +2.
- case-10 changed from Hot / booking to Warm / followed. Evidence: 6/9 need +4, timeline +2.

## v2

- case-2 changed from Warm / followed to Hot / booking. Evidence: 8/9 need +4, budget +2, timeline +2.
- case-5 changed from Warm / followed to Hot / booking. Evidence: 8/9 need +4, budget +2, timeline +2.
- case-10 changed from Hot / booking to Warm / followed. Evidence: 6/9 need +4, timeline +2.