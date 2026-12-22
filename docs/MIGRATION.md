# Migration notes, 0.1.0

Upstream: HaqpYc/claude-jobs-template, MIT, original copyright 2026.
Upstream tree: cbd7cf07d64b939ae607f0ebb214b6a35911d1ac.

| Upstream | Adaptation |
|---|---|
| .claude/CLAUDE.md | AGENTS.md routes to docs/WORKFLOW.md |
| .claude/skills | .agents/skills; removes vendor-specific model pins |
| .claude/agents | docs/roles plus .codex/agents TOML definitions |
| Claude settings permissions | Explicit parent supervision and runtime policy; no fabricated equivalent ACL |
| Claude browser & Gmail tool names | Capability-based routing and manual fallback |
| Claude transcript script | Legacy reader preserved for upstream compatibility; explicit OpenAI usage export reader added |
| Deterministic tracker, reporting, rendering, tests | Retained; contract validator paths migrated |
| Generic jobs sweep | Added career research, availability and qualitative accessibility notes |

Native custom agents are documented for Codex local clients. On hosted chat, use
role instructions in a supervised session if native role loading is unavailable.
The original nine agents and nine skills are preserved conceptually, plus one
new career-research skill. The public template does not contain real candidate data.
Source route observations from upstream require current verification.

Not yet verified against real job portals, an actual email draft with attachments,
or a user's private profile. Local browser integration depends on an installed,
working Chromium binary. No external sends or application submissions are
performed during development. A separately packaged ChatGPT plugin and scheduled
private workflow are follow-on work, not features of this release.
