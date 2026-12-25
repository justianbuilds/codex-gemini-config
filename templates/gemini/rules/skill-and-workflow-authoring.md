---
trigger: model_decision
description: "Load when creating, editing, pruning, auditing, or optimizing any agent Skill (SKILL.md), AGENTS.md, GEMINI.md, rules/*.md, hook, or multi-step automated workflow."
---

# Skill, Rule, and Workflow Authoring Guide

## 1. Deduplication, Carrier Layering, and Single Source of Truth

- **Search before creating**: Check `<repo>/.agents/skills/`, `~/.agents/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, and `~/.gemini/antigravity-cli/skills/` first. Reuse or extend an existing skill rather than creating a parallel one.
- **Canonical placement**: Put repo-specific skills in `<repo>/.agents/skills/<name>/`. Put cross-repo infrastructure skills canonically in `~/.agents/skills/<name>/` and expose them to other clients via symlinks only—never copy standalone duplicates that drift apart or shadow each other. Move pure helper script libraries out of `skills/` into `tools/`.
- **Choose the right carrier**:
  - **Ambient rules (`AGENTS.md` / `GEMINI.md` + `rules/*.md`)**: Put cross-task invariants, hard redlines, and thin high-frequency indexes in `AGENTS.md` / `GEMINI.md` (`< 24,000 B` per file after any `@[label](path)` expansion). Put domain-specific guardrails in flat, single-level `rules/*.md` with lowercase frontmatter (`trigger: model_decision | glob | always_on | manual`). Keep project `AGENTS.md` strictly repo-specific.
  - **Implicit Skills (`skills/<name>/SKILL.md`)**: Use for reusable, vertical, multi-step workflows encoding domain procedures, taste, or scripts. Keep active skill catalogs lean to avoid semantic routing collisions.
  - **Explicit-only Skills**: For heavy, high-risk, or opt-in workflows, set `policy.allow_implicit_invocation: false` in `<skill_dir>/agents/openai.yaml` (zero ambient discovery tax in Codex). Disable local skills via `[[skills.config]]` in `~/.codex/config.toml` rather than deleting files.
  - **Deterministic scripts / schemas / hooks**: Offload fragile mechanical steps and hard compliance blocks to executable scripts, output schemas, or hooks instead of shouting `MUST`/`NEVER` in Markdown. Keep one-off task constraints in the current prompt.

## 2. Full Disk Audit, Cross-Host Compatibility, and Clean Backups

- **Read full files from disk before editing**: Always read the complete file on disk and verify its exact UTF-8 byte size—never edit from a system-prompt snapshot that may have been silently truncated at `24,000 B`. Audit directory layout, `scripts/`, `references/`, `<skill_dir>/agents/openai.yaml`, and Codex/Gemini caller contracts first. List invariants vs. minimal diff before touching code, and never break external entry points, env vars, or shared CLI flags without explicit approval.
- **Cross-host open-standard compatibility**:
  - Restrict shared `SKILL.md` frontmatter to open-standard keys (`name`, `description`, optional `license` / `metadata`)—never inject client-proprietary keys into shared files.
  - **Never include `<` or `>` in `description`** (rejected by OpenAI's validator and HTML-escaped by other runtimes).
  - Always invoke skill scripts via explicit interpreters—`python3 scripts/...` or `bash scripts/...` inside `<skill_dir>`, or `python3 "$SK/..."` (`SK=<skill_dir>/scripts`) when running inside an external project working directory—so stripped executable bits or working-directory changes never fail silently.
  - Keep standalone distributable skills self-contained with zero escaping `../` Markdown links and zero hardcoded personal home paths.
- **Clean backups**: Create a Git commit or tag rollback point before major refactors. In non-Git directories, store backups **outside** any `skills/` or `rules/` scan directory—never leave `.bak` copies in place.

## 3. Routing-Grade `name` and `description` Standards

- **`name`**: Use a lowercase, hyphenated, task-descriptive phrase (`<= 64` chars, matching the directory name) that remains self-explanatory even without `description` (critical for Codex CLI's default description-omission behavior).
- **`description`**: Write in third person, concise and high-signal (`<= 500` chars target; `1,024` chars hard spec cap to protect customization token budgets), containing exactly three elements: **core capability + applicable user intent + explicit negative boundaries only for easily confused sibling skills**.
- **Four strict prohibitions**:
  1. **Never summarize internal workflow steps in `description`** (models shortcut the summary and skip reading `SKILL.md`).
  2. Never embed internal mode codes, parameter tiers, or rigid duration/size locks.
  3. Never stuff long lists of quoted colloquial trigger phrases.
  4. Never include `<` / `>` brackets or first-/second-person phrasing.

## 4. Lean Body Architecture and Failure-Matched Phrasing

- **Short hub, rich spokes**: Keep `SKILL.md` compact (`3–8 KB`, `< 350` lines target; hard ceiling `< 500` lines and `< 20,000` chars to avoid compaction truncation and long-session re-read overhead). Focus each task on `1–3` core modules. Keep `references/` strictly **one level flat** (no nested chains) and label every link with an explicit *"Open when..."* condition. Use relative Markdown links for intra-skill files and backtick citations for sibling skills or external repo paths (no escaping `../` links; no extraneous `README.md` or `CHANGELOG.md`).
- **Route by user intent, not a monolithic waterfall**: Open `SKILL.md` with the target outcome/judgment bar plus a **task-entry routing table** keyed by user input or project state—stating which single reference to open first and which high-cost or irreversible gates require user confirmation.
- **Line-by-line no-op test**: Ask of every sentence: *"Would the model actually fail a real task if I deleted this?"* If not, delete it. Never repeat ambient `AGENTS.md` rules or generic textbook advice. Avoid bulky inline code samples that trap frontier models in retry loops (one minimal snippet for a custom format is enough).
- **Match instruction form to failure class**:
  - **Discipline shortcuts / real environment traps** -> **Anti-patterns + prominent `Gotchas` + rationalization traps** (consistently the highest-ROI negative module across frontier models).
  - **Output shape / visual aesthetics / layout** -> **Clean positive recipes + verified skeletons + anti-default calibration** (explicitly naming the model's bland statistical defaults). Never shape visual or structural output with long "don't do X" lists, and never weaken a clean recipe with vague escape clauses (*"unless really important"*).
  - **Omitted fields / conditional branches** -> Explicit **`REQUIRED` template slots**; bind every branch to **observable workspace predicates** (*"if `X` exists in the repo, read `Y`"*) instead of prose rules with exceptions.
  - **Fragile sequences / hard quality gates** -> Offload to **deterministic scripts, output schemas, and end-to-end independent `verify` loops** rather than ALL-CAPS `MUST`/`NEVER`.

## 5. Trajectory-Driven Optimization, Pruning Redlines, and Lifecycle

- **Trajectory-driven, never blind rewrites**: Before optimizing an existing skill or workflow, inspect real execution trajectories (session logs, handoffs, failure traces, and rework) to isolate actual stalls or detours. If no concrete friction evidence exists, ask the user for real failure examples rather than rewriting from scratch.
- **Pruning redlines**: Trim only confirmed bloat or conflicting steps. **Never strip empirically calibrated hardware/numeric thresholds, sampling or encoding parameters, path/schema contracts, compliance redlines, or incident-derived rules as "micro-management."**
- **Knowledge promotion and capability-patch retirement**: Record raw failures in a persistent project knowledge layer before promoting recurring root causes into skill `Gotchas`. Separate temporary **capability patches** from durable **preference, taste, and SOP assets**—after each major base-model upgrade, re-test bare baselines and retire patches the newer model already handles natively.

## 6. Engineering-Tier Verification Loop and Retrospective Boundary

- **Static hygiene stack** (0 errors, 0 stray backups in scan dirs):
  - Run the included read-only auditor (`python3 scripts/audit_config.py --repo <repo> --strict`) and OpenAI's `quick_validate.py <skill_dir>` (when installed with Codex);
  - Run cross-client static linters when available: `agnix -t codex <path>` and `agnix -t antigravity <path>` (schema and hardcoded personal-path checks) plus `skill-validator check <skill_dir>` (pass `--allow-dirs=agents,templates,tests --exclude-token-paths=agents,templates,tests` if the skill ships Codex `agents/` or test/template scaffolds; require exit code != `1`);
  - Confirm zero escaping relative or personal-home Markdown links in `SKILL.md` (`../`, `/Users/`, `/home/`, `~`).
- **Trigger-boundary evaluation**: Check `10–20` realistic prompts—mixing implicit natural positives with hard near-miss negatives that share keywords with sibling skills—to confirm zero missed triggers and zero cross-skill hijacks.
- **Separate cross-model regression**: Skill gains rarely transfer automatically across model families. After material edits to core skills, validate representative tasks separately on **OpenAI Codex (`GPT-6.3 Astra`)** and **Google Antigravity (`Gemini 4 Neon / Carbon`)** across six dimensions (trigger clarity, internal consistency, technical specificity, workflow integrity, explicit I/O, and failure awareness). Prefer `--dry-run` or offline fixtures; get explicit approval before paid APIs, heavy compute, or external writes.
- **Retrospective boundary**: At the end of complex tasks, propose minimal rule or skill updates only for recurring friction and retire obsolete entries. Never modify global configs, unmentioned skills, model selection, or reasoning effort without confirmation.
