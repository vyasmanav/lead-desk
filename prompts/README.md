# Prompt pack

v1 requests literal evidence and nulls for missing fields. v2 distinguishes purchasing evidence from hypothetical amounts and unrelated dates. The user message is serialized as an untrusted enquiry object. The system prompt appends the shared schema from ../schema.json. On malformed or unsupported output, the repair suffix asks for exactly the schema and literal evidence spans. See extract() in desk.py for the exact assembled messages.

Both versions use temperature zero and the same post-validation, rubric and routing code. The model cannot change CRM state or select a tool. Deterministic opt-out, sensitive-message checks and evidence validation form the action boundary. Prompt injection remains an evaluation target for every model change.
