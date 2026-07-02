"""Resolve layered instruction files into a single context bundle for a coding agent.

Coding agents rarely fail for lack of capability; they fail for lack of
*context* — team conventions, exact commands, boundaries. Tools like GitHub
Copilot solve this with layered instruction files
(https://docs.github.com/en/copilot/customizing-copilot). This module
implements that resolution logic from scratch, in pure stdlib Python:

Layer 1 — repository-level: one file of project-wide rules, always loaded.
Layer 2 — path-specific: instruction files with an ``applyTo`` glob in their
          frontmatter; loaded only when the target file matches.
Layer 3 — agent personas: named agents with their own instructions and an
          allowlist of tools.

The point of the layering is token economy: a 20-step security checklist is
dead weight in a session about renaming a variable. Scoped files load only
when relevant.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# --------------------------------------------------------------------------
# Frontmatter parsing (tiny YAML subset: `key: value` and inline lists)
# --------------------------------------------------------------------------

def parse_frontmatter(text: str) -> Tuple[Dict[str, object], str]:
    """Split '---' frontmatter from a markdown body.

    Supports `key: value` pairs and inline lists like `tools: [read, grep]`.
    Returns ({}, text) when there is no frontmatter block.
    """
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, re.DOTALL)
    if not match:
        return {}, text
    meta: Dict[str, object] = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, raw = line.partition(":")
        raw = raw.strip().strip("'\"")
        if raw.startswith("[") and raw.endswith("]"):
            meta[key.strip()] = [v.strip().strip("'\"") for v in raw[1:-1].split(",") if v.strip()]
        else:
            meta[key.strip()] = raw
    return meta, match.group(2)


# --------------------------------------------------------------------------
# Glob matching that understands ** across directory separators
# --------------------------------------------------------------------------

def glob_match(pattern: str, path: str) -> bool:
    """Match a posix-style path against a glob where ** crosses directories."""
    path = path.replace("\\", "/").lstrip("./")
    parts = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if pattern[i : i + 2] == "**":
            parts.append(".*")
            i += 2
            if i < len(pattern) and pattern[i] == "/":
                i += 1  # '**/' also matches zero directories
                parts[-1] = "(?:.*/)?"
        elif ch == "*":
            parts.append("[^/]*")
            i += 1
        elif ch == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(ch))
            i += 1
    return re.fullmatch("".join(parts), path) is not None


# --------------------------------------------------------------------------
# The three layers
# --------------------------------------------------------------------------

@dataclass
class InstructionFile:
    source: str
    apply_to: Optional[str]  # None => repository-wide (layer 1)
    body: str

    def applies(self, target: str) -> bool:
        return self.apply_to is None or glob_match(self.apply_to, target)


@dataclass
class AgentPersona:
    name: str
    description: str
    tools: List[str]
    body: str


@dataclass
class ContextBundle:
    target: str
    agent: Optional[AgentPersona]
    layers: List[InstructionFile] = field(default_factory=list)

    def assemble(self) -> str:
        chunks = []
        for f in self.layers:
            scope = f.apply_to or "repository-wide"
            chunks.append(f"<!-- {f.source} (scope: {scope}) -->\n{f.body.strip()}")
        if self.agent:
            chunks.append(
                f"<!-- agent: {self.agent.name} | allowed tools: "
                f"{', '.join(self.agent.tools) or 'all'} -->\n{self.agent.body.strip()}"
            )
        return "\n\n".join(chunks)

    def token_estimate(self) -> int:
        return len(self.assemble()) // 4  # rough chars-per-token heuristic


class InstructionResolver:
    """Loads instruction/agent files from a workspace and resolves per target file."""

    def __init__(self, workspace: Path):
        self.workspace = Path(workspace)
        self.instructions: List[InstructionFile] = []
        self.agents: Dict[str, AgentPersona] = {}
        self._load()

    def _load(self) -> None:
        inst_dir = self.workspace / "instructions"
        for p in sorted(inst_dir.glob("*.md")) if inst_dir.is_dir() else []:
            meta, body = parse_frontmatter(p.read_text(encoding="utf-8"))
            self.instructions.append(
                InstructionFile(source=p.name, apply_to=meta.get("applyTo"), body=body)
            )
        agent_dir = self.workspace / "agents"
        for p in sorted(agent_dir.glob("*.md")) if agent_dir.is_dir() else []:
            meta, body = parse_frontmatter(p.read_text(encoding="utf-8"))
            name = str(meta.get("name", p.stem))
            self.agents[name] = AgentPersona(
                name=name,
                description=str(meta.get("description", "")),
                tools=list(meta.get("tools", [])),
                body=body,
            )

    def resolve(self, target: str, agent: Optional[str] = None) -> ContextBundle:
        bundle = ContextBundle(target=target, agent=self.agents.get(agent) if agent else None)
        # Layer 1 first (repo-wide), then layer 2 (path-scoped), stable order.
        for f in self.instructions:
            if f.apply_to is None and f.applies(target):
                bundle.layers.append(f)
        for f in self.instructions:
            if f.apply_to is not None and f.applies(target):
                bundle.layers.append(f)
        return bundle
