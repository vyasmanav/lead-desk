# Mini PRD · Lead Desk

## Problem and users

A small services team receives the same kind of buying enquiry through Instagram and its website. A founder with a budget and a launch date can wait behind casual messages while someone copies details into a spreadsheet. The first user is the sales coordinator who owns the shared queue. The second is the consultant who needs a short, evidence-backed reason to take a meeting.

## User journey

A visitor describes a need through either channel. The service resolves their identity when an email, phone or handle matches, saves the source event and records qualification. A sufficiently strong lead sees a consultation offer. A lead missing budget or timing receives a focused follow-up. A casual browser is parked. A person can opt out at any point.

The coordinator opens the console, selects the lead, and reviews the score, reason, extracted details, outbound history and transitions. A complaint or request for human help immediately assigns the record to sales. Automated outreach stops in review. The coordinator accepts the handover in the console and records a human Hot, Warm or Cold label. The reviews table preserves that outcome for comparison with the original decision. The coordinator takes the conversation forward outside the prototype.

## Product boundaries

Automate extraction, conservative scoring, routing and template-based responses. Reserve sensitive judgments, conflicts of identity and ambiguous intent for a human. The demo uses synthetic leads, a local CRM and a simulated Google Meet conversation. The workflow supports local model inference so the candidate can demonstrate it without a paid API.

## Success measures

| Measure | Definition | Initial target for pilot |
|---|---|---|
| Hot capture | Correctly labelled Hot divided by all true Hot | At least 90% |
| Speed to lead | Intake to first appropriate action, including queueing | Under 2 minutes at p95 |
| Handover acceptance | Sales-accepted handovers divided by reviewed handovers | Establish baseline in first pilot week |
| Duplicate outreach | Replayed events causing a second send | Zero |
| Opt-out compliance | Outbound messages after opt-out | Zero |

Targets are product goals. The evaluation report contains measured synthetic results. A pilot would also measure attended consultations and track cases where a human corrects the assigned class.

## Risks and rollout

False negatives lose sales. Evaluate recall separately and send uncertain leads to review. False positives consume consultation capacity. Keep the signals visible and ask sales to label outcomes. Cross-channel matching needs shared identity evidence. Restrict data collection, avoid raw message bodies in logs, and secure the CRM before real customer use. Verify actual calendar availability and confirmation delivery before connecting real customers.
