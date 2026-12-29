# Lead Desk

Lead Desk qualifies inbound enquiries for a technology-services team. Instagram and website events share a CRM record when their contact keys match. A model extracts evidence. Code decides priority, enforces contact rules, assigns a human owner and reserves simulated consultation slots.

[Watch the four-case demo](demo.webm) · [Evaluation and failure analysis](reports/findings.md) · [Workflow diagram](docs/workflow.md) · [Product brief](docs/product.md)

## Run it locally

Use Python 3.10+ from the repository root. The console, SQLite CRM, offline control and tests use the standard library.

```sh
python app.py
```

Open http://127.0.0.1:8765. Submit a synthetic enquiry, select its lead ID, and inspect the extracted details, score, owner, history and outbox. To try booking, enter “Founder here. Need a crm next week. Budget $8000.” with a synthetic email, then submit the offered slot label using the same email. The demo console is loopback-only. For a repeatable four-case walkthrough:

```sh
python demo.py
python -m unittest -v
python evaluate.py
```

## Run the LLM workflow

The default offline extractor is a deterministic control for debugging. For the AI workflow, start an OpenAI-compatible chat-completions endpoint. The measured local run uses Ollama with `qwen2.5vl:7b`. With that model installed and the local Ollama service running, use PowerShell:

```powershell
$env:LEAD_MODEL = 'qwen2.5vl:7b'
$env:LLM_URL = 'http://127.0.0.1:11434/v1/chat/completions'
$env:INPUT_USD_PER_M = '0'
$env:OUTPUT_USD_PER_M = '0'
python evaluate.py --out reports/fresh-run
python app.py
```

On macOS or Linux set the same variables using `export`. For a hosted endpoint set `LLM_URL`, its model ID, `LLM_KEY`, and the provider's input/output USD prices per million tokens. Credentials stay in the environment. The local cost figure covers API charges and excludes electricity and hardware. The evaluator records wall-clock latency, including retries.

## Intake and storage

```sh
python desk.py examples/hot.json --db leads.sqlite
curl -X POST http://127.0.0.1:8765/webhook -H "Content-Type: application/json" --data-binary @examples/hot.json
```

An event carries a source, source-specific event ID and payload. Website payloads use `message`; Instagram payloads use `text`. Both accept email, phone and handle. Synthetic replay payloads exercise both channels without Meta credentials. By default the app and CLI use `leads.sqlite`. Override the console path using `LEAD_DB`. The schema includes leads, contact identities, event IDs, masked audit history, the simulated outbox, consultation slots and an error queue.

Python keeps state transitions, extraction validation and side effects in inspectable code. SQLite transactions support a small, single-machine sales desk. A framework would add setup without changing the five workflow stages. The same model adapter runs against a local or hosted provider.

## Operating assumptions

- Email and handle match case-insensitively; phone matching uses digits. A shared identifier is required for cross-channel identity resolution. Conflicting identities enter the error queue. A web retry must reuse its original event ID. Identical enquiries arriving on another channel within 24 hours attach to the existing lead and suppress a repeated follow-up.
- Four automated messages per lead, including clarification and booking. Opt-out takes immediate precedence. Complaints, legal threats, abusive language and requests for human help enter the sales queue.
- No paid messaging integration is needed. Every simulated send is a committed outbox row; templates constrain service and booking language. The calendar simulator maintains a finite pool of test slots. It commits a reservation on reply. `DEMO_MEETING_URL` can identify a preconfigured test meeting. A production calendar would need availability, time zone and provider confirmation.
- Missing budget or timing triggers a clarification on Warm leads. After 24 hours without a reply the console parks a followed lead while keeping its conservative score. `python sweep.py` runs the same policy once. An uncertain lead enters human review immediately.
- Malformed model JSON, missing keys, unsupported evidence and timeouts trigger up to three attempts. Exhaustion uses conservative extraction and human review. Write/delivery failures roll back the transaction and retry; exhausted events are recorded in the error queue. Correct the failure and replay the original payload using the same ID. For web intake, an independent local file queue preserves the synthetic payload if SQLite is unavailable. Set `LEAD_RECOVERY_DIR` to writable storage and run `python recovery.py` after restoring the database. Replaying a recovered event is idempotent.
- Use synthetic data only. Logs include a redacted input, an input fingerprint, source, model/prompt versions, redacted output, decision and simulated delivery sequence. The local CRM holds contact details for matching. All configuration secrets use environment variables.

## Reviewer materials

| Deliverable | Location |
|---|---|
| Architecture and failure paths | [Workflow](docs/workflow.md) |
| Versioned prompts, design notes and JSON schema | [Prompt pack](prompts/README.md), [schema](schema.json) |
| Scoring signals, thresholds and confidence | [Scoring rubric](docs/scoring.md) |
| Dataset, evaluator and per-case results | [Fixtures](fixtures/leads.json), [runner](evaluate.py), [reports](reports/) |
| Product goals, human responsibilities and risks | [Mini PRD](docs/product.md) |
| Four end-to-end cases | [Video](demo.webm), [replay script](demo.py) |
| Limitations and next steps | [Reflection](docs/reflection.md) |

## Walkthrough

[30-minute walkthrough and rehearsal](docs/walkthrough.md)

## AI assistance disclosure

OpenAI Codex was used to draft and implement the workflow, build synthetic fixtures, run tests and local model evaluations, prepare documentation and generate the captioned demo from replayed workflow output. This disclosure describes the assistance used in producing this repository.
