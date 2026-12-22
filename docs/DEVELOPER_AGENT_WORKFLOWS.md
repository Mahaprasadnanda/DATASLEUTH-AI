# Using the coding agents with DATASLEUTH AI

This guide turns the repository's agent instructions into repeatable developer workflows. The configuration files do not install these tools or prove hands-on experience by themselves; open the repository in each tool and use it to perform the tasks below.

## 1. Claude Code — codebase-aware implementation

Repository configuration:
- `CLAUDE.md`
- `.claude/skills/investigate-financial-incident/SKILL.md`

From the repository root, launch Claude Code using the installation method appropriate for your machine:

```bash
claude
```

Suggested task:
> Read CLAUDE.md and inspect the LangGraph investigation graph. Trace the state from detection through Qdrant retrieval, PydanticAI reasoning, plan review, validation and memory write. Do not edit files yet. Explain the state contract and identify one testable improvement.

Then ask it to implement a narrowly scoped change:
> Add a regression test for the improvement you proposed. Keep tools read-only, preserve evidence references, and do not execute SQL. Run Python tests and the frontend build.

Record the diff, tests run, and design decisions. Review the patch yourself before committing.

## 2. Antigravity — workspace skills and multi-step task execution

Repository configuration:
- `AGENTS.md`
- `.agents/skills/financial-incident-investigation/SKILL.md`
- `.agents/skills/safe-agent-feature/SKILL.md`

Open the repository as an Antigravity workspace. The workspace skill files provide reusable procedures for investigating incidents and implementing safe agent features.

Suggested task:
> Use the financial-incident-investigation skill. Read the synthetic demo data generator and the quality rules. Explain which findings are observed facts, which causes are only hypotheses, and which follow-up checks would distinguish the causes. Do not use external customer data or execute SQL.

Then:
> Use safe-agent-feature to add one new deterministic data-quality rule, update the typed anomaly output, add tests, and show the complete diff. Preserve fallback behavior when Groq and Qdrant are disabled.

## 3. Kiro — steering-led design and implementation

Repository configuration:
- `.kiro/steering/product.md`
- `.kiro/steering/tech.md`
- `.kiro/steering/structure.md`

Open the repository in Kiro and let the steering files establish the product mission, architecture, safety rules, and code map.

Suggested task:
> Based on the steering documents, propose a design for a new source-system adapter that can profile a read-only staging dataset. Identify API contracts, Pydantic models, agent nodes, failure modes, and tests before writing code.

Then ask:
> Implement the adapter behind an interface so the synthetic CSV provider remains the default. Add tests for normal, malformed, and unavailable input. Do not add production write capability.

## What to save as portfolio evidence

For each tool, keep:
- The task prompt and plan.
- A screenshot of the tool operating on the DATASLEUTH repository.
- The code diff it produced.
- The test/build output.
- A short note describing what you reviewed or changed manually.

Never describe a configuration file as proof that you used a tool. Be ready to explain the actual task you completed with Claude Code, Antigravity, or Kiro.
