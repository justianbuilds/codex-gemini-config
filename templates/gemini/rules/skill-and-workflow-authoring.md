---
trigger: model_decision
description: "Load when creating, editing, pruning, auditing, or optimizing any agent Skill (SKILL.md), AGENTS.md, GEMINI.md, rules/*.md, hook, or multi-step automated workflow."
---

# Skill, Rule, and Workflow Authoring Guide

- **Deduplication & single source of truth**: Before creating a skill, inspect `<repo>/.agents/skills/`, `~/.agents/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/`. Reuse or extend instead of duplicating. Put repo-specific skills in `<repo>/.agents/skills/<name>/`. Put true cross-repo infrastructure skills in `~/.agents/skills/<name>/` and link other clients via symlinks only—never create independent copies that drift or shadow each other.
- **Read full files from disk & check byte limits**: Always read the complete file from disk and check its exact UTF-8 byte size before editing—never edit from a system-prompt preview that may have been silently truncated at `24,000 B`. Audit directory layout, `scripts/`, `references/`, and Codex/Gemini caller contracts first. List invariants vs. minimal diff before editing, and never break external entry points, env vars, or shared CLI flags without approval. Never leave `.bak` backups inside any `skills/` or `rules/` scan directory.
- **Single responsibility & progressive disclosure**: One skill owns one clear job. Keep `SKILL.md` concise (`< 500` lines and `< 24,000 B`): routing, inputs/outputs, and hard gates only. Move long specs to one flat `references/` folder, write `scripts/` only for deterministic execution or external tooling, and omit generic textbook knowledge. Use lowercase hyphenated verb-object names and concise third-person descriptions stating both when to trigger and when to skip.
- **Layered configuration design**:
  - Cross-task invariants and hard redlines -> lean global `AGENTS.md` / `GEMINI.md` (`< 24,000 B`)
  - Domain-specific guardrails -> flat `rules/*.md` with lowercase frontmatter (`trigger: model_decision | glob | always_on | manual`, `< 24,000 B` after expansion)
  - Reusable multi-step SOPs -> `skills/`
  - Deterministic hard blocks -> hooks or CLI scripts
  - One-off constraints -> current prompt only
- **Trajectory-driven pruning & redlines**: Before optimizing a skill or workflow, inspect real session logs, errors, and rework to locate actual friction. If there is no real failure trajectory, ask the user where friction occurred instead of rewriting from scratch. **Never strip empirically calibrated numeric/hardware thresholds, path/schema contracts, compliance redlines, or post-mortem guardrails as "micro-management."** Validate YAML frontmatter, relative links, byte ceilings, and a representative dry-run or static regression case after every edit.
- **No silent global drift**: Propose rule or skill updates at task wrap-up only for recurring friction, and clean up obsolete entries—never mutate global configs or unmentioned skills without confirmation.
