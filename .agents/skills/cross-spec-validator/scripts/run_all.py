#!/usr/bin/env python3
"""
run_all.py — Cross-Spec Validator orchestrator.

Discovers specs, loads config, runs all 6 checks, produces consolidated report.

Usage:
    python3 run_all.py [--config .agents/cross-spec.config.yml]
    python3 run_all.py --spec-root docs/specs/
    python3 run_all.py --help

Output:
    - JSON report to stdout
    - Markdown report to .agents/cross_spec_report.md
"""

import sys
import os
import json
import argparse
from pathlib import Path
from datetime import datetime

# Add parent to path for check imports
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from checks import (
    check_singleton_consistency,
    check_constant_naming,
    check_bitfield_consistency,
    check_event_reentrancy,
    check_coverage_matrix,
    check_dependency_acyclicity,
)
from config_loader import load_config, bootstrap_config, detect_language


def discover_specs(spec_root: str, master_spec: str) -> dict:
    """Find all spec files and classify them."""
    root = Path(spec_root)
    if not root.exists():
        return {"master": None, "modules": [], "error": f"Spec root not found: {spec_root}"}

    master_path = Path(master_spec) if master_spec else None
    if master_path and not master_path.exists():
        # Try relative to spec_root
        master_path = root / master_path.name
        if not master_path.exists():
            master_path = None

    all_md = sorted(root.rglob("*.md"))
    # Filter hidden directories
    all_md = [f for f in all_md if not any(p.startswith('.') for p in f.parts)]

    modules = []
    master = None
    for f in all_md:
        if master_path and f.resolve() == master_path.resolve():
            master = str(f)
        else:
            modules.append(str(f))

    # If no master was found by path, try heuristic
    if not master:
        for f in all_md:
            name = f.name.lower()
            if name.startswith("00_") or "master" in name:
                master = str(f)
                modules = [m for m in modules if m != str(f)]
                break

    return {"master": master, "modules": modules}


def extract_project_title(master_path: str) -> str:
    """Extract project title from Master Spec."""
    if not master_path:
        return "Unknown Project"
    try:
        with open(master_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith("# "):
                    return line[2:].strip()
        return Path(master_path).stem
    except Exception:
        return "Unknown Project"


def generate_markdown_report(results: dict) -> str:
    """Generate the consolidated markdown report."""
    lines = []
    lines.append("# Cross-Spec Validation Report\n")
    lines.append(f"**Project:** {results['project_title']}")
    lines.append(f"**Language:** {results['language']}")
    lines.append(f"**Specs validated:** {results['module_count']} modules" +
                 (" + 1 Master" if results['has_master'] else ""))
    lines.append(f"**Date:** {results['date']}\n")

    # Summary table
    lines.append("## Summary\n")
    lines.append("| Check | Status | Issues |")
    lines.append("|---|---|---|")

    status_icons = {"PASS": "✅ PASS", "FAIL": "❌ FAIL", "WARN": "⚠️ WARN", "SKIP": "⏭️ SKIP"}
    check_names = {
        "singleton_consistency": "1. Singleton consistency",
        "constant_naming": "2. Constant naming",
        "bitfield_consistency": "3. Bitfield consistency",
        "event_reentrancy": "4. Event reentrancy",
        "coverage_matrix": "5. Coverage matrix",
        "dependency_acyclicity": "6. Dependency acyclicity",
    }

    total_issues = 0
    total_critical = 0
    for key, name in check_names.items():
        check = results["checks"].get(key, {})
        status = check.get("status", "SKIP")
        issue_count = check.get("issue_count", 0)
        total_issues += issue_count
        if status == "FAIL":
            total_critical += issue_count
        lines.append(f"| {name} | {status_icons.get(status, status)} | {issue_count} |")

    lines.append(f"\n**Total: {total_issues} issues, {total_critical} critical**\n")

    # Detailed Issues
    lines.append("## Detailed Issues\n")
    for key, name in check_names.items():
        check = results["checks"].get(key, {})
        status = check.get("status", "SKIP")
        issues = check.get("issues", [])
        skip_reason = check.get("skip_reason", "")

        if status == "SKIP":
            lines.append(f"### ⏭️ {name} — SKIPPED\n")
            lines.append(f"Reason: {skip_reason}\n")
        elif status == "PASS":
            lines.append(f"### ✅ {name} — PASS\n")
            if check.get("details"):
                lines.append(f"{check['details']}\n")
        else:
            icon = "❌" if status == "FAIL" else "⚠️"
            lines.append(f"### {icon} {name} ({len(issues)} issues)\n")
            for i, issue in enumerate(issues, 1):
                issue_id = f"{key.split('_')[0][0].upper()}{i}"
                lines.append(f"**Issue {issue_id}** — {issue.get('summary', 'No summary')}")
                if issue.get("locations"):
                    lines.append(f"- Used in: {', '.join(issue['locations'])}")
                if issue.get("expected"):
                    lines.append(f"- Expected: {issue['expected']}")
                if issue.get("actual"):
                    lines.append(f"- Actual: {issue['actual']}")
                if issue.get("suggested_fix"):
                    lines.append(f"- Suggested fix: {issue['suggested_fix']}")
                lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Cross-Spec Validator — validates coherence across multiple specs.",
    )
    parser.add_argument("--config", default=".agents/cross-spec.config.yml",
                        help="Path to config file (default: .agents/cross-spec.config.yml)")
    parser.add_argument("--spec-root", help="Override spec root directory")
    parser.add_argument("--master-spec", help="Override master spec path")
    parser.add_argument("--report-path", default=".agents/cross_spec_report.md",
                        help="Output path for markdown report")
    parser.add_argument("--json-only", action="store_true",
                        help="Output JSON only, no markdown report file")
    args = parser.parse_args()

    # Load or bootstrap config
    config_path = Path(args.config)
    if config_path.exists():
        config = load_config(str(config_path))
    else:
        lang = detect_language(".")
        config = bootstrap_config(lang)
        # Write config for future runs
        config_path.parent.mkdir(parents=True, exist_ok=True)
        import yaml
        try:
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)
            print(f"[cross-spec-validator] Bootstrapped config at {config_path}", file=sys.stderr)
        except ImportError:
            # yaml not available, write as JSON comment
            print(f"[cross-spec-validator] PyYAML not installed, config not saved. "
                  f"Using defaults for language={lang}.", file=sys.stderr)

    # Apply CLI overrides
    spec_root = args.spec_root or config.get("spec_root", "docs/specs/")
    master_spec = args.master_spec or config.get("master_spec", "docs/specs/00_MASTER.md")

    # Discover specs
    specs = discover_specs(spec_root, master_spec)
    if specs.get("error"):
        print(json.dumps({"error": specs["error"]}))
        sys.exit(1)

    all_specs = []
    if specs["master"]:
        all_specs.append(specs["master"])
    all_specs.extend(specs["modules"])

    if len(all_specs) < 3:
        msg = (f"Only {len(all_specs)} spec(s) found. Cross-spec validation requires ≥3 specs. "
               f"Use standard spec-gate instead.")
        print(json.dumps({"status": "SKIP", "message": msg}))
        sys.exit(0)

    # Read all spec contents
    spec_contents = {}
    for sp in all_specs:
        try:
            with open(sp, 'r', encoding='utf-8') as f:
                spec_contents[sp] = f.read()
        except Exception as e:
            print(f"[cross-spec-validator] Warning: cannot read {sp}: {e}", file=sys.stderr)

    project_title = extract_project_title(specs["master"])

    # Run all 6 checks
    checks = {}

    checks["singleton_consistency"] = check_singleton_consistency.run(
        spec_contents, config, specs["master"]
    )
    checks["constant_naming"] = check_constant_naming.run(
        spec_contents, config, specs["master"]
    )
    checks["bitfield_consistency"] = check_bitfield_consistency.run(
        spec_contents, config, specs["master"]
    )
    checks["event_reentrancy"] = check_event_reentrancy.run(
        spec_contents, config, specs["master"]
    )
    checks["coverage_matrix"] = check_coverage_matrix.run(
        spec_contents, config, specs["master"]
    )
    checks["dependency_acyclicity"] = check_dependency_acyclicity.run(
        spec_contents, config, specs["master"]
    )

    # Determine overall status
    statuses = [c.get("status", "SKIP") for c in checks.values()]
    if "FAIL" in statuses:
        overall = "FAIL"
    elif "WARN" in statuses:
        overall = "WARN"
    else:
        overall = "PASS"

    lang = config.get("language", "auto")
    if lang == "auto":
        lang = detect_language(".")

    results = {
        "status": overall,
        "project_title": project_title,
        "language": lang,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "has_master": specs["master"] is not None,
        "module_count": len(specs["modules"]),
        "specs_validated": all_specs,
        "checks": checks,
    }

    # Output JSON
    print(json.dumps(results, indent=2))

    # Write markdown report
    if not args.json_only:
        md_report = generate_markdown_report(results)
        report_path = Path(args.report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(md_report)
        print(f"\n[cross-spec-validator] Report written to {report_path}", file=sys.stderr)

    # Exit code: 0 = PASS, 1 = FAIL, 2 = WARN
    if overall == "FAIL":
        sys.exit(1)
    elif overall == "WARN":
        sys.exit(2)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
