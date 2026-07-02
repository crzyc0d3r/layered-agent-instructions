# layered-agent-instructions

A pure-stdlib Python implementation of the **three-layer context system**
used by modern coding agents: repository-wide instructions, path-scoped
instruction files, and tool-restricted agent personas — resolved into a
single context bundle for any target file.

## Why

Coding agents mostly don't have a capability problem; they have a **context
problem**. A raw agent can write code but doesn't know your naming
conventions, lint setup, or framework patterns, so its first attempt is
off-target. Studies of thousands of public instruction files show effective
setups share the same traits: a specific persona, exact commands, defined
boundaries, and scoping so that irrelevant rules never load.

Tools like [GitHub Copilot custom
instructions](https://docs.github.com/en/copilot/customizing-copilot) encode
this as three layers:

1. **Repository-level** — project-wide rules, always in context.
2. **Path-specific** — files with an `applyTo` glob in YAML frontmatter,
   loaded only when the file being worked on matches (a TypeScript rules
   file activates for `**/*.ts`, API rules for `src/api/**`).
3. **Agent personas** — named agents with their own instructions *and an
   allowlist of tools* (a security auditor gets read/grep/lint and nothing
   that writes).

This repo reimplements that resolution logic from scratch so you can see —
and measure, in tokens — why layering beats one giant always-loaded config.

## Code map

| Path | What it does |
|------|--------------|
| `resolver.py` | Frontmatter parser (tiny YAML subset), a `**`-aware glob matcher, and `InstructionResolver`, which loads a workspace and resolves `(target path, agent)` into a `ContextBundle` with an assembled prompt and token estimate. |
| `main.py` | CLI demo. No args: walks four scenarios showing which layers activate. Or pass a path and `--agent` to resolve one case. |
| `example-workspace/instructions/repo.md` | Layer 1: always-on project rules. |
| `example-workspace/instructions/typescript.instructions.md` | Layer 2: activates for `**/*.ts`. |
| `example-workspace/instructions/api.instructions.md` | Layer 2: activates for `src/api/**`. |
| `example-workspace/agents/security-auditor.md` | Layer 3: read-only persona with `tools: [read, grep, glob, lint]`. |

## How resolution works

```mermaid
flowchart TD
    T[Target file + optional agent] --> R[InstructionResolver]
    R --> L1[Layer 1: repo.md\nalways loaded]
    R --> L2{applyTo glob\nmatches target?}
    L2 -- yes --> P[Layer 2: path-scoped rules]
    L2 -- no --> X[skipped: zero tokens]
    R --> L3[Layer 3: agent persona\n+ tool allowlist]
    L1 --> B[ContextBundle\nassembled prompt + token estimate]
    P --> B
    L3 --> B
```

## Run it

```bash
python main.py                                   # all scenarios
python main.py src/api/users.ts                  # one path
python main.py src/api/users.ts --agent security-auditor
```

No dependencies beyond the standard library. Expected outcome: `README.md`
loads only the repo-wide rules; `src/utils/format.ts` adds the TypeScript
layer; `src/api/users.ts` adds both TypeScript and API layers; adding the
`security-auditor` agent appends its persona and tool allowlist. The printed
token estimates make the economy argument concrete: rules you don't need
cost nothing.
