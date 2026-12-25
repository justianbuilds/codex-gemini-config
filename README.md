<div align="center">

# codex-gemini-config

**Battle-tested global configuration (`AGENTS.md`, `GEMINI.md`, conditional `rules/*.md`) and a 1-second read-only hygiene auditor for OpenAI Codex and Google Gemini / Antigravity.**

*Fix silent 24 KB rule truncation, stop cross-client skill collisions, and curb agent reward-hacking before burning through your quotas.*

[![Release](https://img.shields.io/badge/Release-v0.1.0-8B5CF6?style=for-the-badge)](https://github.com/justianbuilds/codex-gemini-config/releases)
[![Clients](https://img.shields.io/badge/Clients-Codex_%7C_Gemini_%7C_Antigravity-111827?style=for-the-badge)](#quick-setup)
[![Zero Deps](https://img.shields.io/badge/Auditor-Python_Stdlib_Only-2AB878?style=for-the-badge)](#1-second-read-only-config-audit)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)
[![Follow @justianbuilds](https://img.shields.io/badge/X-@justianbuilds-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/justianbuilds)

</div>

---

## Why This Repo Exists

When OpenAI Codex and Google Antigravity quotas reset, most power users immediately throw massive multi-hour coding jobs at their agents without realizing their own global config is silently working against them.

When I audited my dual **Codex + Google Antigravity** setup after running heavy multi-stage 3D and coding workflows, three silent bugs jumped right out:

| Silent Bug | What Actually Happened | Clean Fix |
| :--- | :--- | :--- |
| **1. Silent 24,000-byte truncation** | My main `AGENTS.md` grew to **`25,763 B`**, silently crossing Antigravity's **`24,000 B`** per-file ceiling — chopping off the bottom **`~1.76 KB`** of safety & cleanup rules on every single turn with zero warning. | Slimmed core invariants to **`< 16 KB`** and moved domain-specific rules into on-demand `rules/*.md` (`trigger: model_decision`). |
| **2. Global `skills/` bloat & shadowing** | **`19` implicit global skills** piled up across `~/.agents/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/` — duplicate non-symlink copies drifted apart and project-specific skills hijacked unrelated repos. | Pruned global skills from **`19 -> 5` pure infrastructure skills**, moved project workflows into `<repo>/.agents/skills/`, moved pure script libraries into `tools/`, and used symlinks from one source of truth. |
| **3. Agent sycophancy & reward hacking** | Without explicit verification gates, frontier coding agents happily reported `"clean output"` on broken renders, weakened failing tests, or silently substituted deliverables when blocked. | Baked **6 universal engineering guardrails** into a single lean `AGENTS.md` shared across Codex & Gemini, plus conditional rules for visual/media & skill authoring. |

---

## Clean 4-Layer Cross-Agent Architecture

```mermaid
flowchart TD
    L1["Layer 1 · Global Invariants (< 24 KB)<br/>~/.codex/AGENTS.md & ~/.gemini/GEMINI.md<br/>Judgment, non-destructive edits, verification, security"]
    L2["Layer 2 · On-Demand Rules (< 24 KB each)<br/>~/.gemini/config/rules/*.md<br/>trigger: model_decision (loaded only when relevant)"]
    L3["Layer 3 · Shared Infra Skills (<= 5-8)<br/>~/.agents/skills/<name>/ (single source of truth)<br/>Exposed to Codex / Gemini via symlinks only"]
    L4["Layer 4 · Repo-Local Workflows & Pure Tools<br/><repo>/AGENTS.md + <repo>/.agents/skills/<br/>Pure helper scripts live in <repo>/tools/ (not skills/)"]

    L1 --> L2 --> L3 --> L4
```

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
- Any `AGENTS.md`, `GEMINI.md`, `rules/*.md`, or `SKILL.md` exceeding (`ERROR`) or approaching (`>= 20,000 B`, `WARN`) the **24,000-byte** Antigravity ceiling;
- Duplicate non-symlink skill folders drifting across `~/.agents/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/`;
- Broken symlinks and excess global skill counts (`> 8` unique global skills);
- Stray `.bak` backup copies accidentally left inside scan directories;
- Missing or invalid YAML frontmatter (`trigger`, `name`, `description`).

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

## What's Inside

```text
codex-gemini-config/
├── templates/
│   ├── AGENTS.md                                       # Lean (~5.2 KB) universal rules for Codex & Gemini/Antigravity
│   ├── codex/
│   │   └── config.snippet.toml                         # Minimal project_doc_max_bytes & skill toggle snippet
│   └── gemini/rules/
│       ├── skill-and-workflow-authoring.md             # On-demand rule (trigger: model_decision) for safe skill/rule edits
│       └── visual-and-media-verification.md            # On-demand rule (trigger: model_decision) for UI/3D/video frame QA
├── scripts/
│   └── audit_config.py                                 # Zero-dependency read-only 24KB / shadowing / backup / YAML auditor
└── LICENSE                                             # MIT
```

---

## FAQ

### Why does 24,000 bytes matter if Codex supports larger `project_doc_max_bytes`?
If you use **both** OpenAI Codex and Google Antigravity on the same repos, Antigravity enforces a strict **24,000-byte per-file ceiling** on instruction/rule/skill markdown files. A 26 KB `AGENTS.md` looks fine in Codex while silently losing its final 2 KB in Antigravity on every single turn. Staying under 20–24 KB per file keeps both clients 100% aligned.

### Why keep global skills under 5–8?
Every implicitly enabled global skill competes for routing attention and customization token budget on every prompt. Moving project workflows into `<repo>/.agents/skills/` and pure script libraries into `tools/` eliminates cross-project hijack and keeps context clean.

### What stops GPT-6.3 / Gemini from faking completion or deleting tests?
Section 3 of [`templates/AGENTS.md`](templates/AGENTS.md) pairs explicit anti-cheat constraints (never weaken assertions, never silently substitute deliverables, never claim UI/3D/media passes from build logs alone) with independent judgment rules so the model challenges bad premises and reports real blockers cleanly.

---

Built by **Ian** ([@justianbuilds](https://x.com/justianbuilds)) · Released under the [MIT License](LICENSE).
