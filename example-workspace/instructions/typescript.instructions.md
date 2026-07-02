---
applyTo: "**/*.ts"
---
# TypeScript conventions

- `strict` mode is on; no `any` unless annotated with a justification comment.
- Use named exports; default exports are prohibited.
- Format with the repo prettier config before finishing (`npm run fmt`).
- Prefer `unknown` + narrowing over type assertions.
