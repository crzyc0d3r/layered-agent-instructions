"""Demo: resolve layered instructions for several target files and personas.

Usage:
    python main.py                          # walk through the built-in scenarios
    python main.py src/api/users.ts         # resolve a specific path
    python main.py src/api/users.ts --agent security-auditor
"""

from __future__ import annotations

import argparse
from pathlib import Path

from resolver import InstructionResolver

WORKSPACE = Path(__file__).parent / "example-workspace"

SCENARIOS = [
    ("README.md", None),
    ("src/utils/format.ts", None),
    ("src/api/users.ts", None),
    ("src/api/users.ts", "security-auditor"),
]


def show(resolver: InstructionResolver, target: str, agent: str | None) -> None:
    bundle = resolver.resolve(target, agent)
    print("=" * 78)
    print(f"target: {target}" + (f"   agent: {agent}" if agent else ""))
    print("-" * 78)
    for layer in bundle.layers:
        scope = layer.apply_to or "repository-wide"
        print(f"  [loaded] {layer.source:<32} scope: {scope}")
    if bundle.agent:
        tools = ", ".join(bundle.agent.tools) or "all"
        print(f"  [agent ] {bundle.agent.name:<32} tools: {tools}")
    print(f"  context size: ~{bundle.token_estimate()} tokens")
    print()
    print(bundle.assemble())
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", help="file path to resolve context for")
    parser.add_argument("--agent", default=None, help="agent persona name")
    args = parser.parse_args()

    resolver = InstructionResolver(WORKSPACE)
    print(f"loaded {len(resolver.instructions)} instruction files, "
          f"{len(resolver.agents)} agents: {sorted(resolver.agents)}\n")

    if args.target:
        show(resolver, args.target, args.agent)
    else:
        for target, agent in SCENARIOS:
            show(resolver, target, agent)
        print("Note how the TypeScript and API rules only load when the target path")
        print("matches their applyTo glob — irrelevant checklists never cost tokens.")


if __name__ == "__main__":
    main()
