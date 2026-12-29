# Workflow

```mermaid
flowchart TD
  IG[Instagram DM payload] --> N[Normalize event and contact keys]
  Web[Website form] --> N
  N --> Replay{Event seen?}
  Replay -->|Yes| Prior[Return original lead ID]
  Replay -->|No| CRM[(SQLite identity and lead lookup)]
  CRM --> Policy{Opt-out or sensitive?}
  Policy -->|Opt-out| Stop[Suppress outbound permanently]
  Policy -->|Sensitive| Human[Sales review queue with history]
  Policy -->|No| Agent[LLM extraction with versioned prompt]
  Agent --> Validate{Schema and evidence valid?}
  Validate -->|Invalid| Retry[Repair prompt and retry]
  Retry --> Agent
  Retry -->|Exhausted| Error[Error queue and conservative fallback]
  Error --> Human
  Validate -->|Valid| Score[Weighted signals and confidence]
  Score -->|Uncertain| Human
  Score -->|Hot| Book[Offer simulated Google Meet consultation]
  Book --> Reply[Slot reply and booking confirmation]
  Score -->|Warm| Follow[Personalized follow-up and clarification]
  Score -->|Cold| Park[Park lead]
  Reply --> Save[(Commit state, history and outbox)]
  Follow --> Save
  Park --> Save
  Stop --> Save
  Human --> Save
  Save -->|Write or delivery fault| Rollback[Roll back, retry, then queue]
```

The transaction covers the event key, identity links, lead update, history and simulated delivery. A replay returns the committed lead ID. A live messaging provider would need a separate outbox worker with provider idempotency keys. The demo holds the SQLite write lock during model inference to keep the single-worker implementation easy to audit; a production worker should release it before the network call.
