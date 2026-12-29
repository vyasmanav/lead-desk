# 30-minute walkthrough

| Minutes | Show | Explain |
|---|---|---|
| 0–3 | Mini PRD and workflow diagram | A services team needs a fast first response and a clear point where sales owns the conversation. Explain why missing evidence lowers confidence. |
| 3–9 | Console intake and CRM history | Submit a website enquiry with a named service, positive budget and short timeline. Reply with the offered slot using the same synthetic contact. Inspect the committed booking and outbox. |
| 9–13 | Instagram intake | Try a Warm lead, then reply with missing details. Show the updated evidence and status. Try a browsing message and inspect the parked record. |
| 13–17 | Human handover | Send a complaint or ask for a person. Open the record, accept the handover and record a human label. Send an opt-out and show that later input produces no automated outreach. |
| 17–22 | Evaluation report | Explain the denominator of Hot recall. Read one misclassified case and compare the actual extracted spans with its labels. Explain why exact-span accuracy can penalize equivalent wording. |
| 22–26 | Reliability tests | Show the replay test, duplicate channels, slot contention, simulated CRM/delivery failures and schema-repair test. Explain the SQLite transaction boundary. |
| 26–30 | Reflection and questions | Discuss how a real calendar, delivery outbox, multilingual evaluation and a production privacy policy would change the design. Describe how AI assistance was used. |

## Rehearsal commands

```sh
python -m unittest -v
python demo.py
python app.py
```

The README explains how to select a live model. In the walkthrough, identify which mode is running before showing any output.
