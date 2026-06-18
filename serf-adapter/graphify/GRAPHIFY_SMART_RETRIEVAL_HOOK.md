# Graphify Smart Retrieval Hook

## Policy

- Prefer Graphify or semantic retrieval for architecture discovery.
- Allow bounded grep/find fallback for exact lookup.
- Log the reason, scope, and bounds whenever fallback is used.
- Do not hard-block raw grep/find in the MVP.

## Guardrails

- Require a path scope argument.
- Cap results.
- Exclude secrets files by default.
- Avoid unbounded repository scans.

