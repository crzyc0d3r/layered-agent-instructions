---
applyTo: "src/api/**"
---
# API layer rules

- Every endpoint validates input with the shared zod schemas in `src/schemas/`.
- All handlers must be idempotent or explicitly documented otherwise.
- Return RFC 7807 problem-details bodies for errors; never raw stack traces.
- New endpoints require an entry in `docs/openapi.yaml`.
