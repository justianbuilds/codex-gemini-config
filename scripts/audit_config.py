#!/usr/bin/env python3
"""Read-only configuration & skill hygiene auditor for OpenAI Codex and Google Gemini / Antigravity.

Checks:
1. Per-file UTF-8 byte limits against Google Antigravity's 24,000-byte silent truncation ceiling
   and 20,000-char compaction safety headroom (AGENTS.md, GEMINI.md, rules/*.md, SKILL.md).
2. Cross-client global skill duplication, shadowing copies vs. symlinks, broken symlinks, and global skill bloat.
3. Stray backup files (.bak / .bak-* / ~ / .orig) left inside rules/ or skills/ scan directories.
4. Frontmatter validity in rules/*.md (trigger, description) and SKILL.md (open-standard name format,
   folder parity, description length <= 500/1,024 chars, forbidden '<' / '>' angle brackets).
5. Skill portability & hygiene: line ceiling (<= 500 lines), escaping Markdown links (../, /Users/, /home/, ~),
   and hardcoded personal home paths.

100% read-only. Never reads auth/credential files and never modifies disk state.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HARD_BYTE_LIMIT = 24_000
WARN_BYTE_LIMIT = 20_000
RECOMMENDED_MAX_GLOBAL_SKILLS = 8
SKILL_NAME_MAX_LEN = 64
SKILL_DESC_WARN_LEN = 500
SKILL_DESC_HARD_LEN = 1_024
SKILL_LINE_WARN_LIMIT = 500
VALID_TRIGGERS = {"model_decision", "glob", "always_on", "manual"}

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ESCAPING_LINK_RE = re.compile(r"\]\((?:\.\./|/Users/|/home/|~/|[A-Za-z]:\\Users\\)")
PERSONAL_HOME_RE = re.compile(r"(?:/Users|/home)/([A-Za-z0-9._-]+)/")
PLACEHOLDER_USERS = {"user", "username", "yourname", "you", "me", "alice", "bob", "example", "runner", "ci"}


@dataclass
class Finding:
    severity: str  # "ERROR" | "WARN" | "INFO"
    category: str
    path: str
    message: str


@dataclass
class AuditReport:
    checked_files: int = 0
    unique_global_skills: int = 0
    findings: List[Finding] = field(default_factory=list)

    def add(self, severity: str, category: str, path: str, message: str) -> None:
        self.findings.append(Finding(severity=severity, category=category, path=path, message=message))

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f.severity == "ERROR")

    @property
    def warnings(self) -> int:
        return sum(1 for f in self.findings if f.severity == "WARN")


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Parse minimal YAML frontmatter including single-line values and block scalars (>, >-, |, |-)."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, None
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "Unclosed YAML frontmatter delimiter '---'"

    meta: Dict[str, str] = {}
    idx = 1
    while idx < end_idx:
        raw_line = lines[idx]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", raw_line)
        if not m:
            idx += 1
            continue
        key = m.group(1)
        val = m.group(2).strip()
        if val in (">", ">-", ">+", "|", "|-", "|+"):
            block_lines: List[str] = []
            idx += 1
            while idx < end_idx:
                nxt = lines[idx]
                if nxt.startswith((" ", "\t")) or nxt.strip() == "":
                    block_lines.append(nxt.strip())
                    idx += 1
                else:
                    break
            joiner = "\n" if val.startswith("|") else " "
            meta[key] = joiner.join(part for part in block_lines if part).strip()
            continue
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        meta[key] = val
        idx += 1
    return meta, None


def strip_frontmatter(text: str) -> str:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return text
    lines = text.splitlines()
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return "\n".join(lines[idx + 1 :])
    return text


def display_path(p: Path, home: Path) -> str:
    try:
        rel = p.relative_to(home)
        return f"~/{rel.as_posix()}"
    except ValueError:
        return str(p)


def audit_markdown_file(path: Path, home: Path, report: AuditReport, kind: str) -> None:
    if not path.is_file():
        return
    report.checked_files += 1
    raw = path.read_bytes()
    size = len(raw)
    label = display_path(path, home)

    if size > HARD_BYTE_LIMIT:
        lost = size - HARD_BYTE_LIMIT
        report.add(
            "ERROR",
            "byte-limit",
            label,
            f"{size:,} bytes exceeds the {HARD_BYTE_LIMIT:,} B Antigravity limit (~{lost:,} B silently truncated per turn).",
        )
    elif size >= WARN_BYTE_LIMIT:
        headroom = HARD_BYTE_LIMIT - size
        extra = " and 20,000-char compaction ceiling" if kind == "skill" else ""
        report.add(
            "WARN",
            "byte-limit",
            label,
            f"{size:,} bytes is close to the {HARD_BYTE_LIMIT:,} B limit{extra} (only {headroom:,} B headroom left).",
        )

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        report.add("ERROR", "encoding", label, "File is not valid UTF-8.")
        return

    meta, fm_err = parse_frontmatter(text)
    if fm_err:
        report.add("ERROR", "frontmatter", label, fm_err)
        return

    if kind == "rule":
        if not meta:
            report.add("WARN", "frontmatter", label, "Conditional rule missing YAML frontmatter (expected trigger + description).")
        else:
            trig = meta.get("trigger", "")
            if trig and trig not in VALID_TRIGGERS:
                report.add(
                    "ERROR",
                    "frontmatter",
                    label,
                    f"Invalid trigger '{trig}' (expected one of: {', '.join(sorted(VALID_TRIGGERS))}).",
                )
            if not meta.get("description"):
                report.add("WARN", "frontmatter", label, "Rule frontmatter is missing 'description'.")
    elif kind == "skill":
        if not meta:
            report.add("WARN", "frontmatter", label, "SKILL.md missing YAML frontmatter (expected name + description).")
        else:
            skill_name = meta.get("name", "")
            if not skill_name:
                report.add("WARN", "frontmatter", label, "SKILL.md frontmatter is missing 'name'.")
            else:
                if len(skill_name) > SKILL_NAME_MAX_LEN or not SKILL_NAME_RE.match(skill_name):
                    report.add(
                        "ERROR",
                        "frontmatter",
                        label,
                        f"Invalid skill name '{skill_name}' (must be lowercase hyphenated, <= {SKILL_NAME_MAX_LEN} chars).",
                    )
                folder_name = path.parent.name
                if folder_name and skill_name != folder_name:
                    report.add(
                        "WARN",
                        "frontmatter",
                        label,
                        f"Skill name '{skill_name}' does not match parent directory '{folder_name}'.",
                    )

            desc = meta.get("description", "")
            if not desc:
                report.add("WARN", "frontmatter", label, "SKILL.md frontmatter is missing 'description'.")
            else:
                if "<" in desc or ">" in desc:
                    report.add(
                        "ERROR",
                        "frontmatter",
                        label,
                        "SKILL.md description contains '<' or '>' (rejected by OpenAI quick_validate.py and escaped by other hosts).",
                    )
                if len(desc) > SKILL_DESC_HARD_LEN:
                    report.add(
                        "ERROR",
                        "frontmatter",
                        label,
                        f"SKILL.md description is {len(desc):,} chars (exceeds {SKILL_DESC_HARD_LEN:,}-char open-standard ceiling).",
                    )
                elif len(desc) > SKILL_DESC_WARN_LEN:
                    report.add(
                        "WARN",
                        "frontmatter",
                        label,
                        f"SKILL.md description is {len(desc):,} chars (recommended <= {SKILL_DESC_WARN_LEN} chars; keep workflows out of description).",
                    )

        line_count = len(text.splitlines())
        if line_count > SKILL_LINE_WARN_LIMIT:
            report.add(
                "WARN",
                "skill-length",
                label,
                f"SKILL.md has {line_count} lines (recommended <= {SKILL_LINE_WARN_LIMIT} lines; move long specs into flat references/).",
            )

        body = strip_frontmatter(text)
        if ESCAPING_LINK_RE.search(body):
            report.add(
                "WARN",
                "portability",
                label,
                "SKILL.md contains escaping or home-rooted Markdown links (../, /Users/, /home/, ~); use intra-skill relative links or backtick citations.",
            )

    if kind in ("skill", "rule"):
        for m in PERSONAL_HOME_RE.finditer(text):
            user_seg = m.group(1).lower()
            if user_seg not in PLACEHOLDER_USERS:
                report.add(
                    "WARN",
                    "hardcoded-path",
                    label,
                    f"Hardcoded personal home path detected ('{m.group(0)}...'); prefer $HOME, ~, or repo-relative variables.",
                )
                break


def scan_backups(directory: Path, home: Path, report: AuditReport) -> None:
    if not directory.is_dir():
        return
    for entry in sorted(directory.iterdir()):
        name = entry.name
        if ".bak" in name or name.endswith("~") or name.endswith(".orig"):
            report.add(
                "WARN",
                "backup-hygiene",
                display_path(entry, home),
                "Backup copy inside a scan directory can be auto-loaded or confuse agents; move outside scan paths.",
            )


def audit_environment(home: Path, repo: Optional[Path]) -> AuditReport:
    report = AuditReport()

    # 1. Core global instruction files
    global_docs = [
        home / ".codex" / "AGENTS.md",
        home / ".gemini" / "GEMINI.md",
        home / ".gemini" / "AGENTS.md",
        home / ".gemini" / "config" / "AGENTS.md",
        home / ".claude" / "CLAUDE.md",
    ]
    for doc in global_docs:
        audit_markdown_file(doc, home, report, kind="global-doc")

    # 2. Global conditional rules directories
    rule_dirs = [
        home / ".gemini" / "config" / "rules",
        home / ".gemini" / "rules",
    ]
    for rdir in rule_dirs:
        if rdir.is_dir():
            scan_backups(rdir, home, report)
            for md in sorted(rdir.glob("*.md")):
                audit_markdown_file(md, home, report, kind="rule")

    # 3. Repo-level docs, rules & skills (if --repo provided)
    if repo:
        for name in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"):
            audit_markdown_file(repo / name, home, report, kind="repo-doc")
        repo_rules = repo / ".agents" / "rules"
        if repo_rules.is_dir():
            scan_backups(repo_rules, home, report)
            for md in sorted(repo_rules.glob("*.md")):
                audit_markdown_file(md, home, report, kind="rule")
        repo_skills = repo / ".agents" / "skills"
        if repo_skills.is_dir():
            scan_backups(repo_skills, home, report)
            for item in sorted(repo_skills.iterdir()):
                if item.is_dir() and not item.name.startswith("."):
                    audit_markdown_file(item / "SKILL.md", home, report, kind="skill")

    # 4. Global skills deduplication & bloat audit
    skill_roots = [
        home / ".agents" / "skills",
        home / ".codex" / "skills",
        home / ".gemini" / "config" / "skills",
        home / ".gemini" / "skills",
        home / ".gemini" / "antigravity-cli" / "skills",
    ]
    seen_by_name: Dict[str, List[Tuple[Path, Path, bool]]] = {}

    for sroot in skill_roots:
        if not sroot.is_dir():
            continue
        scan_backups(sroot, home, report)
        for item in sorted(sroot.iterdir()):
            if item.name.startswith("."):
                continue
            if not (item.is_dir() or item.is_symlink()):
                continue
            resolved = item.resolve()
            is_link = item.is_symlink()
            if not resolved.exists():
                report.add(
                    "ERROR",
                    "broken-symlink",
                    display_path(item, home),
                    f"Broken symlink pointing to missing target: {os.readlink(item)}",
                )
                continue
            seen_by_name.setdefault(item.name, []).append((item, resolved, is_link))
            skill_md = resolved / "SKILL.md"
            if skill_md.is_file() and not is_link:
                audit_markdown_file(skill_md, home, report, kind="skill")

    # Deduplicate by resolved physical target to count unique global user skills
    unique_targets = {resolved for entries in seen_by_name.values() for (_, resolved, _) in entries}
    report.unique_global_skills = len(unique_targets)

    for name, entries in sorted(seen_by_name.items()):
        physical_targets = {resolved for (_, resolved, _) in entries}
        if len(physical_targets) > 1:
            locs = ", ".join(display_path(p, home) for (p, _, _) in entries)
            report.add(
                "ERROR",
                "skill-shadowing",
                name,
                f"Independent duplicate copies found across clients ({locs}). Keep 1 canonical copy in ~/.agents/skills/{name} and symlink elsewhere.",
            )

    if report.unique_global_skills > RECOMMENDED_MAX_GLOBAL_SKILLS:
        report.add(
            "WARN",
            "global-skill-bloat",
            "~/.agents/skills",
            f"{report.unique_global_skills} unique global user skills detected (recommended <= {RECOMMENDED_MAX_GLOBAL_SKILLS}). Move project-specific skills to <repo>/.agents/skills/ and pure script libraries to tools/.",
        )

    return report


def run_demo() -> AuditReport:
    """Create a temporary simulated bloated workspace and audit it (touches zero real user files)."""
    with tempfile.TemporaryDirectory(prefix="codex-gemini-audit-demo-") as td:
        root = Path(td)
        (root / ".codex").mkdir(parents=True)
        (root / ".gemini" / "config" / "rules").mkdir(parents=True)
        (root / ".agents" / "skills").mkdir(parents=True)
        (root / ".gemini" / "config" / "skills").mkdir(parents=True)

        # Simulated 25,763-byte AGENTS.md (triggers silent 24KB truncation error)
        bloated = "# Bloated AGENTS.md\n" + ("Rule line padding for demo truncation check.\n" * 572)
        (root / ".codex" / "AGENTS.md").write_text(bloated, encoding="utf-8")

        # Simulated duplicate non-symlink global skill + 10 global skills + stray .bak + portability pitfalls
        for i in range(1, 11):
            d = root / ".agents" / "skills" / f"demo-skill-{i:02d}"
            d.mkdir(parents=True)
            if i == 2:
                (d / "SKILL.md").write_text(
                    "---\nname: demo-skill-02\ndescription: Runs <custom> steps for demo tasks.\n---\n"
                    "# Skill\nSee [shared](../other-skill/SKILL.md) for details.\n",
                    encoding="utf-8",
                )
            else:
                (d / "SKILL.md").write_text(
                    f"---\nname: demo-skill-{i:02d}\ndescription: Demo skill {i}.\n---\n# Skill\n",
                    encoding="utf-8",
                )
        dup = root / ".gemini" / "config" / "skills" / "demo-skill-01"
        dup.mkdir(parents=True)
        (dup / "SKILL.md").write_text(
            "---\nname: demo-skill-01\ndescription: Diverged copy.\n---\n# Diverged\n",
            encoding="utf-8",
        )
        (root / ".gemini" / "config" / "rules" / "old-rule.md.bak").write_text("stale backup", encoding="utf-8")
        return audit_environment(root.resolve(), repo=None)


def audit_templates_dir(repo_root: Path) -> AuditReport:
    report = AuditReport()
    tpl = repo_root / "templates"
    audit_markdown_file(tpl / "AGENTS.md", repo_root, report, kind="global-doc")
    for md in sorted((tpl / "gemini" / "rules").glob("*.md")):
        audit_markdown_file(md, repo_root, report, kind="rule")
    return report


def print_human(report: AuditReport, title: str) -> None:
    print(f"=== {title} ===")
    print(
        f"Checked files: {report.checked_files} | "
        f"Unique global skills: {report.unique_global_skills} | "
        f"Errors: {report.errors} | Warnings: {report.warnings}"
    )
    if not report.findings:
        print("[OK] All checked instruction files, rules, and skill directories are clean.")
        return
    print()
    for f in report.findings:
        print(f"[{f.severity:5s}] ({f.category}) {f.path}")
        print(f"        {f.message}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only hygiene auditor for OpenAI Codex & Google Gemini/Antigravity global configs."
    )
    parser.add_argument("--home", type=Path, default=Path.home(), help="Home directory to inspect (default: current user home)")
    parser.add_argument("--repo", type=Path, default=None, help="Optional repository path to also audit repo AGENTS.md / .agents/")
    parser.add_argument("--templates", action="store_true", help="Audit this repository's own templates/ directory")
    parser.add_argument("--demo", action="store_true", help="Run against a temporary simulated bloated config (touches no real files)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any ERROR findings exist")
    args = parser.parse_args()

    if args.demo:
        report = run_demo()
        title = "Demo Audit (Simulated Bloated Setup)"
    elif args.templates:
        repo_root = Path(__file__).resolve().parent.parent
        report = audit_templates_dir(repo_root)
        title = "Template Self-Audit (codex-gemini-config/templates)"
    else:
        report = audit_environment(args.home.expanduser().resolve(), args.repo.expanduser().resolve() if args.repo else None)
        title = "Codex & Gemini Global Config Audit"

    if args.json:
        payload = {
            "title": title,
            "checked_files": report.checked_files,
            "unique_global_skills": report.unique_global_skills,
            "errors": report.errors,
            "warnings": report.warnings,
            "findings": [asdict(f) for f in report.findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print_human(report, title)

    if args.strict and report.errors > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
