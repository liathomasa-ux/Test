#!/usr/bin/env python3
"""
Candidate C: Spec-Test Traceability Check

Parses spec Test Case Specifications (UT-XXX, IT-XXX) and checks if
those IDs appear in actual test files. Catches: agent writes "tests" that
don't correspond to any spec test case.

Usage:
    python candidate_c_traceability.py <project_path>
    python candidate_c_traceability.py <project_path> --spec <spec_file>
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

SKIP_DIRS = frozenset({
    "node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv",
    ".next", ".terraform", "vendor", "target",
    "coverage", ".nyc_output", ".pytest_cache", ".mypy_cache",
})

# Pattern to find test case IDs in specs: UT-001, IT-012, E2E-003, etc.
SPEC_TEST_ID_PATTERN = re.compile(r'\b((?:UT|IT|E2E|ST|PT|SEC)-\d{3,})\b')

# Directories and file patterns for test files
TEST_INDICATORS = {"test", "spec", "_test.", ".test.", ".spec."}
TEST_EXTENSIONS = {".go", ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".java", ".kt"}


def find_spec_files(project_path: Path) -> List[Path]:
    """Find spec/docs markdown files."""
    spec_dirs = [
        project_path / "docs" / "specs",
        project_path / "docs",
        project_path / ".agents",
    ]
    specs = []
    for d in spec_dirs:
        if d.is_dir():
            for f in d.rglob("*.md"):
                # Skip non-spec files
                if any(skip in str(f) for skip in ["CODEMAPS", "changelog", "README"]):
                    continue
                specs.append(f)
    return specs


def extract_spec_test_ids(spec_files: List[Path]) -> Dict[str, List[str]]:
    """Extract test case IDs from spec files. Returns {ID: [spec_files]}."""
    ids: Dict[str, List[str]] = {}
    for spec in spec_files:
        try:
            content = spec.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        # Only look in Test Case Specifications sections
        in_test_section = False
        for line in content.splitlines():
            if re.search(r'(?:test\s+case|test\s+specifications|test\s+matrix)', line, re.IGNORECASE):
                in_test_section = True
            elif line.startswith("## ") and in_test_section:
                # New top-level section — stop
                if not re.search(r'test', line, re.IGNORECASE):
                    in_test_section = False

            for match in SPEC_TEST_ID_PATTERN.finditer(line):
                test_id = match.group(1)
                if test_id not in ids:
                    ids[test_id] = []
                ids[test_id].append(str(spec.name))

    return ids


def find_test_ids_in_code(project_path: Path) -> Dict[str, List[str]]:
    """Find test case IDs referenced in test files. Returns {ID: [test_files]}."""
    ids: Dict[str, List[str]] = {}

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in TEST_EXTENSIONS:
                continue
            if not any(ind in fname.lower() for ind in TEST_INDICATORS):
                continue

            filepath = Path(root) / fname
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            relpath = str(filepath.relative_to(project_path))
            for match in SPEC_TEST_ID_PATTERN.finditer(content):
                test_id = match.group(1)
                if test_id not in ids:
                    ids[test_id] = []
                ids[test_id].append(relpath)

    return ids


def analyze(project_path: Path, spec_file: str = None) -> Dict:
    """Cross-reference spec test IDs with code test IDs."""
    if spec_file:
        spec_files = [project_path / spec_file]
    else:
        spec_files = find_spec_files(project_path)

    if not spec_files:
        return {"status": "NO_SPECS", "message": "No spec files found"}

    spec_ids = extract_spec_test_ids(spec_files)
    code_ids = find_test_ids_in_code(project_path)

    if not spec_ids:
        return {
            "status": "NO_TEST_IDS",
            "message": "No test case IDs (UT-XXX, IT-XXX) found in specs",
            "spec_files": [str(s.name) for s in spec_files],
        }

    # Cross-reference
    implemented = {}
    missing = {}
    extra = {}

    for test_id, spec_sources in spec_ids.items():
        if test_id in code_ids:
            implemented[test_id] = {
                "spec": spec_sources,
                "code": code_ids[test_id],
            }
        else:
            missing[test_id] = {
                "spec": spec_sources,
            }

    for test_id, code_sources in code_ids.items():
        if test_id not in spec_ids:
            extra[test_id] = {
                "code": code_sources,
            }

    total = len(spec_ids)
    coverage = round(len(implemented) / total * 100) if total > 0 else 0

    return {
        "status": "CHECKED",
        "spec_files": [str(s.name) for s in spec_files],
        "total_spec_tests": total,
        "implemented": len(implemented),
        "missing": len(missing),
        "extra_in_code": len(extra),
        "coverage_pct": coverage,
        "missing_tests": missing,
        "extra_tests": extra,
        "implemented_tests": {k: v for k, v in list(implemented.items())[:10]},
        "passed": len(missing) == 0,
    }


def format_report(result: Dict) -> str:
    lines = [
        "",
        "=" * 60,
        "SPEC-TEST TRACEABILITY CHECK".center(60),
        "=" * 60,
        "",
    ]

    if result.get("status") in ("NO_SPECS", "NO_TEST_IDS"):
        lines.append(f"⏭️  {result['message']}")
        return "\n".join(lines)

    lines.append(f"Spec files: {', '.join(result['spec_files'])}")
    lines.append(f"Total spec test IDs: {result['total_spec_tests']}")
    lines.append(f"Implemented in code: {result['implemented']}")
    lines.append(f"Missing from code:   {result['missing']}")
    lines.append(f"Extra (no spec):     {result['extra_in_code']}")
    lines.append(f"Coverage:            {result['coverage_pct']}%")
    lines.append("")

    if result["missing_tests"]:
        lines.append("❌ Missing test implementations:")
        for test_id, info in result["missing_tests"].items():
            lines.append(f"  • {test_id} (spec: {', '.join(info['spec'])})")
        lines.append("")

    if result["extra_tests"]:
        lines.append("ℹ️  Extra tests (not in spec):")
        for test_id, info in list(result["extra_tests"].items())[:10]:
            lines.append(f"  • {test_id} (code: {', '.join(info['code'])})")
        lines.append("")

    if result.get("implemented_tests"):
        lines.append("✅ Implemented tests (sample):")
        for test_id, info in list(result["implemented_tests"].items())[:5]:
            lines.append(f"  • {test_id} → {', '.join(info['code'])}")
        lines.append("")

    if result["passed"]:
        lines.append("✅ TRACEABILITY: PASS — all spec test IDs implemented")
    else:
        lines.append(f"❌ TRACEABILITY: FAIL — {result['missing']} spec test(s) not implemented")

    lines.append("=" * 60)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Spec-Test Traceability Check")
    parser.add_argument("project", help="Project path")
    parser.add_argument("--spec", default=None, help="Specific spec file (relative to project)")
    parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args()

    project_path = Path(args.project).resolve()
    result = analyze(project_path, args.spec)

    if args.json_output:
        print(json.dumps(result, indent=2))
    else:
        print(format_report(result))

    if result.get("passed") is False:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
