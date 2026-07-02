# Project-wide rules

You are a senior engineer on this project. Follow these rules in every task:

- Run `npm test` before declaring any change complete.
- Use conventional commits (`feat:`, `fix:`, `chore:`).
- Never commit secrets; configuration comes from environment variables like
  `DATABASE_URL` and `API_KEY` (placeholders only, set locally).
- Prefer small, reviewable diffs over sweeping rewrites.
