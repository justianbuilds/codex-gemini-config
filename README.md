<div align="center">

# codex-gemini-config

**Battle-tested global configuration (`AGENTS.md`, `GEMINI.md`, on-demand `rules/*.md`) and a 1-second read-only hygiene auditor tuned specifically for OpenAI `GPT-6.3 Astra` (Codex) and Google `Gemini 4 Neon` & `Gemini 4 Carbon` (Antigravity).**

*Grounded in both official model prompting & customization guides — fix silent 24 KB truncation, eliminate cross-client skill collisions, and curb agent reward-hacking before burning fresh quotas.*

<p>
  <strong>Built by Ian (<a href="https://x.com/justianbuilds">@justianbuilds</a>)</strong> ·
  Live GPT-6.3 Astra &amp; Gemini 4 build logs and frontier stress tests drop first on <a href="https://x.com/justianbuilds"><strong>X (@justianbuilds) ↗</strong></a>
</p>

[![Follow @justianbuilds on X](https://img.shields.io/badge/X-@justianbuilds-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/justianbuilds)
[![Release](https://img.shields.io/badge/Release-v0.2.0-8B5CF6?style=for-the-badge)](https://github.com/justianbuilds/codex-gemini-config/releases)
[![Models](https://img.shields.io/badge/Tuned_For-GPT--6.3_Astra_%7C_Gemini_4_Neon_%2F_Carbon-111827?style=for-the-badge)](#quick-setup)
[![Zero Deps](https://img.shields.io/badge/Auditor-Python_Stdlib_Only-2AB878?style=for-the-badge)](#1-second-read-only-config-audit)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)

</div>

---

> [!NOTE]
> **Live agent workflows & sharing credit:** Follow **[@justianbuilds](https://x.com/justianbuilds)** on X for live `GPT-6.3 Astra`, `Gemini 4 Neon / Carbon`, and single-GPU 3DGS build logs. If you share or adapt this setup on X, tagging **[@justianbuilds](https://x.com/justianbuilds)** helps me jump in on config questions.

## Why This Repo Exists

When OpenAI Codex and Google Antigravity quotas reset, most power users immediately throw massive multi-hour coding jobs at their agents without realizing their own global config is silently working against them.

When I audited my dual **GPT-6.3 Astra (Codex) + Gemini 4 Neon / Carbon (Antigravity)** setup against both official prompting and customization guides after running nonstop multi-stage 3D and coding workflows, three silent bugs jumped right out:

| Silent Bug | What Actually Happened | Clean Fix |
| :--- | :--- | :--- |
| **1. Silent 24,000-byte truncation** | My main `AGENTS.md` grew to **`25,763 B`**, silently crossing Antigravity's **`24,000 B`** per-file ceiling — chopping off the bottom **`~1.76 KB`** of safety & cleanup rules on every single turn with zero warning. | Slimmed core invariants to **`< 16 KB`** and moved domain-specific rules into on-demand `rules/*.md` (`trigger: model_decision`). |
| **2. Global `skills/` bloat & shadowing** | **`19` implicit global skills** piled up across `~/.agents/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/` — duplicate non-symlink copies drifted apart and project-specific skills hijacked unrelated repos. | Pruned global skills from **`19 -> 5` pure infrastructure skills**, moved project workflows into `<repo>/.agents/skills/`, moved pure script libraries into `tools/`, and used symlinks from one source of truth. |
| **3. Agent sycophancy & reward hacking** | Without explicit verification gates, frontier coding agents happily reported `"clean output"` on broken renders, weakened failing tests, or silently substituted deliverables when blocked. | Baked **6 universal engineering guardrails** into a single lean `AGENTS.md` shared across Codex & Gemini, plus conditional rules for visual/media & skill authoring. |

---

## Clean 4-Layer Cross-Agent Architecture

<p align="center">
  <img src="assets/architecture.jpg" alt="4-Layer Global Config Architecture for GPT-6.3 Astra (Codex) and Gemini 4 Neon / Carbon (Antigravity)" width="100%" />
</p>

---

## 1-Second Read-Only Config Audit

Before copying any templates, scan your existing machine with the included **zero-dependency, 100% read-only** Python auditor (`scripts/audit_config.py`). It never reads auth/credential files and never modifies disk state:

```bash
git clone https://github.com/justianbuilds/codex-gemini-config.git
cd codex-gemini-config

# Audit your actual ~/.codex, ~/.gemini, and ~/.agents setup (read-only)
python3 scripts/audit_config.py

# Also include a specific repository's AGENTS.md and .agents/ folder
python3 scripts/audit_config.py --repo /path/to/your/project

# Preview what the auditor catches on a simulated bloated setup (touches zero user files)
python3 scripts/audit_config.py --demo

# Strict mode for CI / pre-commit checks (exits 1 on any ERROR)
python3 scripts/audit_config.py --repo . --strict
```

What `audit_config.py` catches automatically:
- Any `AGENTS.md`, `GEMINI.md`, `rules/*.md`, or `SKILL.md` exceeding (`ERROR`) or approaching (`>= 20,000 B`, `WARN`) the **24,000-byte** Antigravity ceiling and 20,000-char compaction headroom;
- Duplicate non-symlink skill folders drifting across `~/.agents/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/`;
- Broken symlinks and excess global skill counts (`> 8` unique global skills);
- Stray `.bak` backup copies accidentally left inside scan directories;
- Frontmatter and cross-host skill issues: invalid `trigger` keys, invalid/mismatched `name` format (`<= 64` chars), forbidden `<` / `>` brackets in `description`, oversized descriptions (`> 500` warn / `> 1,024` error), `SKILL.md` files exceeding `500` lines, escaping Markdown links (`../`, `/Users/`, `/home/`, `~`), and hardcoded personal home paths.

For full engineering-tier skill linting, pair `audit_config.py` with OpenAI's `quick_validate.py` and open-source cross-client linters such as [`agnix`](https://github.com/agent-sh/agnix) (`agnix -t codex` / `-t antigravity`) and [`skill-validator`](https://github.com/agent-ecosystem/skill-validator).

---

## Quick Setup

### 1. Install the Universal Global Rules

```bash
# OpenAI Codex global instructions
mkdir -p ~/.codex
cp templates/AGENTS.md ~/.codex/AGENTS.md

# Google Gemini / Antigravity global instructions + on-demand conditional rules
mkdir -p ~/.gemini/config/rules
cp templates/AGENTS.md ~/.gemini/GEMINI.md
cp templates/gemini/rules/*.md ~/.gemini/config/rules/
```

*(If you already have personal rules in `~/.codex/AGENTS.md` or `~/.gemini/GEMINI.md`, back them up outside `~/.codex/` / `~/.gemini/config/rules/` first and merge the sections you want.)*

### 2. Optional Codex `config.toml` Budget Tweak

Merge the relevant setting from [`templates/codex/config.snippet.toml`](templates/codex/config.snippet.toml) into `~/.codex/config.toml`:

```toml
# Raise combined project doc budget (keep each individual file < 24,000 B for Antigravity compatibility)
project_doc_max_bytes = 98304
```

### 3. Share Cross-Repo Skills via Symlinks (Zero Drift)

Keep physical cross-repo infrastructure skills in **one** directory (`~/.agents/skills/`) and symlink them where needed:

```bash
mkdir -p ~/.agents/skills ~/.gemini/config/skills
# Example: expose a shared infrastructure skill without duplicating files
ln -sfn ~/.agents/skills/my-infra-skill ~/.gemini/config/skills/my-infra-skill
```

Keep project-specific skills inside `<repo>/.agents/skills/`, and keep pure helper script libraries in `<repo>/tools/` so agents never trigger them as skills by mistake.

---

## Engineering-Tier Skill Authoring Highlights

Both [`templates/AGENTS.md`](templates/AGENTS.md) (Section 4) and [`templates/gemini/rules/skill-and-workflow-authoring.md`](templates/gemini/rules/skill-and-workflow-authoring.md) bake in empirically grounded rules for writing skills that actually trigger and hold up across both **GPT-6.3 Astra** and **Gemini 4 Neon / Carbon**:

- **Routing-grade `name` & `description`**: Keep `name` self-explanatory even when Codex omits descriptions by default, and keep `description` to **core capability + user intent + explicit negative boundaries for easily confused sibling skills** (`<= 500` chars target). Never summarize workflow steps inside `description` (models shortcut the summary and skip reading `SKILL.md`).
- **Short hub, flat spokes**: Keep `SKILL.md` under `350` lines (`< 500` lines / `< 20,000` chars hard cap), open with an **intent-based routing table** instead of a 12-step waterfall, and keep `references/` strictly one level flat with *"Open when..."* pointers.
- **Failure-matched phrasing**: Use **anti-patterns & `Gotchas`** for discipline or environment traps; use **clean positive recipes + anti-default calibration** (never long negation lists or vague *"unless necessary"* escape clauses) for output/visual shaping; offload fragile sequences to deterministic scripts, schemas, and `verify` loops rather than ALL-CAPS `MUST`/`NEVER`.
- **Dual-model validation**: Because skill performance rarely transfers cleanly across model families, validate core skill changes with a `10–20` query trigger-boundary test plus separate **GPT-6.3 Astra** and **Gemini 4 Neon / Carbon** regression checks.

---

## What's Inside

```text
codex-gemini-config/
├── assets/
│   └── architecture.jpg                                # 4-layer cross-agent config architecture diagram
├── templates/
│   ├── AGENTS.md                                       # Lean (~9.5 KB) universal rules for GPT-6.3 Astra & Gemini 4 Neon / Carbon
│   ├── codex/
│   │   └── config.snippet.toml                         # Minimal project_doc_max_bytes & skill toggle snippet
│   └── gemini/rules/
│       ├── skill-and-workflow-authoring.md             # On-demand rule (trigger: model_decision) for engineering-tier skill/rule authoring
│       └── visual-and-media-verification.md            # On-demand rule (trigger: model_decision) for UI/3D/video frame QA
├── scripts/
│   └── audit_config.py                                 # Zero-dependency read-only 24KB / shadowing / portability / YAML auditor
└── LICENSE                                             # MIT
```

---

## FAQ

### Why does 24,000 bytes matter if Codex supports larger `project_doc_max_bytes`?
If you use **both** OpenAI Codex and Google Antigravity on the same repos, Antigravity enforces a strict **24,000-byte per-file ceiling** on instruction/rule/skill markdown files. A 26 KB `AGENTS.md` looks fine in Codex while silently losing its final 2 KB in Antigravity on every single turn. Staying under 20–24 KB per file keeps both clients 100% aligned.

### Why keep global skills under 5–8?
Every implicitly enabled global skill competes for routing attention and customization token budget on every prompt. Moving project workflows into `<repo>/.agents/skills/` and pure script libraries into `tools/` eliminates cross-project hijack and keeps context clean.

### What stops GPT-6.3 Astra and Gemini 4 Neon / Carbon from faking completion or deleting tests?
Section 3 of [`templates/AGENTS.md`](templates/AGENTS.md) pairs explicit anti-cheat constraints (never weaken assertions, never silently substitute deliverables, never claim UI/3D/media passes from build logs alone) with independent judgment rules so the model challenges bad premises and reports real blockers cleanly.

---

Built by **Ian** ([@justianbuilds](https://x.com/justianbuilds)) · Released under the [MIT License](LICENSE).
