#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""
Stream Coding — TDD Gate Check
================================

Structural enforcement for the TDD Gate. Checks that test files exist
for a given module/path BEFORE implementation code is written.

This is a 1-line command that produces PASS/FAIL output.
The model runs this before writing any implementation code.

Usage:
    python tdd_check.py <project_path>                    # Check all source files
    python tdd_check.py <project_path> --module src/auth  # Check specific module
    python tdd_check.py <project_path> --lock              # Check + create lock file
    python tdd_check.py <project_path> --json             # JSON output

Lock Mode (--lock):
    When --lock is passed AND the check passes, creates a .tdd_lock file
    containing SHA256 hashes of all test files + timestamp. This lock is
    verified by verify.py P10_TDDSequence to ensure:
    1. The TDD Gate was actually run (lock file exists)
    2. Test files weren't modified after implementation started
    If the agent skips tdd_check.py, verify.py will FAIL at P10.

Exit Codes:
    0 — Test files found for all source modules (PASS)
    1 — Missing test files detected (FAIL)
    2 — Invalid arguments or project path
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# =============================================================================
#  CONFIGURATION
# =============================================================================

SKIP_DIRS = frozenset({
    "node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv",
    ".next", ".terraform", "vendor", "target", ".agents", ".agent",
    "coverage", ".nyc_output", ".pytest_cache", ".mypy_cache",
})

# Test file naming conventions by ecosystem
TEST_PATTERNS = {
    # JavaScript/TypeScript
    ".ts": ["{name}.test.ts", "{name}.spec.ts", "{name}_test.ts"],
    ".tsx": ["{name}.test.tsx", "{name}.spec.tsx"],
    ".js": ["{name}.test.js", "{name}.spec.js", "{name}_test.js"],
    ".jsx": ["{name}.test.jsx", "{name}.spec.jsx"],
    # Go
    ".go": ["{name}_test.go"],
    # Python
    ".py": ["test_{name}.py", "{name}_test.py"],
    # Rust
    ".rs": [],  # Rust uses inline #[cfg(test)] — handled separately
    # Java/Kotlin
    ".java": ["{name}Test.java", "{name}Tests.java"],
    ".kt": ["{name}Test.kt", "{name}Tests.kt"],
    # Swift
    ".swift": ["{name}Tests.swift"],
    # PHP
    ".php": ["{name}Test.php"],
}

# Test directories (where test files commonly live)
TEST_DIRS = frozenset({
    "test", "tests", "__tests__", "spec", "specs",
    "test_", "_test", "testing",
})

# Files that are exempt from needing tests
EXEMPT_PATTERNS = frozenset({
    "index", "main", "app", "server", "mod", "lib",
    "config", "constants", "types", "interfaces",
    "schema", "migration", "seed",
})

SOURCE_EXTENSIONS = frozenset({
    ".ts", ".tsx", ".js", ".jsx", ".go", ".py", ".rs",
    ".java", ".kt", ".swift", ".php",
})


# =============================================================================
#  DETECTION
# =============================================================================

def is_test_file(filepath: Path) -> bool:
    """Check if a file is itself a test file."""
    name = filepath.stem.lower()
    parent = filepath.parent.name.lower()

    # In a test directory
    if parent in TEST_DIRS:
        return True

    # Matches test naming convention
    if any(x in name for x in ("test", "spec", "_test")):
        return True

    return False


def is_exempt(filepath: Path) -> bool:
    """Check if a file is exempt from needing tests."""
    stem = filepath.stem.lower()

    # Config, types, constants don't need tests
    for pattern in EXEMPT_PATTERNS:
        if stem == pattern or stem.startswith(pattern + ".") or stem.endswith("." + pattern):
            return True

    # Very small files (type definitions, re-exports) — skip
    try:
        content = filepath.read_text(encoding="utf-8", errors="ignore")
        lines = [l for l in content.splitlines() if l.strip() and not l.strip().startswith(("//", "#", "/*", "*", "*/", "\"\"\"", "'''"))]
        if len(lines) <= 5:
            return True
    except OSError:
        pass

    return False


def has_inline_tests(filepath: Path) -> bool:
    """Check for inline test modules (Rust, Go table tests in same file)."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="ignore")
        # Rust: #[cfg(test)]
        if filepath.suffix == ".rs" and "#[cfg(test)]" in content:
            return True
        return False
    except OSError:
        return False


def find_test_file(source_file: Path, project_path: Path) -> Optional[Path]:
    """Find the corresponding test file for a source file."""
    ext = source_file.suffix
    stem = source_file.stem

    if ext not in TEST_PATTERNS:
        return None

    patterns = TEST_PATTERNS[ext]
    if not patterns:
        # Rust — check for inline tests
        if has_inline_tests(source_file):
            return source_file  # The file IS its own test
        return None

    # Search in same directory
    for pattern in patterns:
        test_name = pattern.format(name=stem)
        candidate = source_file.parent / test_name
        if candidate.exists():
            return candidate

    # Search in sibling test directories
    for test_dir in TEST_DIRS:
        # Same level: src/auth/ → src/auth/__tests__/
        candidate_dir = source_file.parent / test_dir
        if candidate_dir.is_dir():
            for pattern in patterns:
                test_name = pattern.format(name=stem)
                candidate = candidate_dir / test_name
                if candidate.exists():
                    return candidate

        # Parent level: src/auth/handler.ts → tests/auth/handler.test.ts
        # Walk up to find a test directory at project level
        rel = source_file.relative_to(project_path)
        test_root = project_path / test_dir
        if test_root.is_dir():
            # Mirror the source path structure
            for pattern in patterns:
                test_name = pattern.format(name=stem)
                # Try with same subdirectory structure
                candidate = test_root / rel.parent / test_name
                if candidate.exists():
                    return candidate
                # Try flat (test file directly in test dir)
                candidate = test_root / test_name
                if candidate.exists():
                    return candidate

    return None


def scan_module(project_path: Path, module_path: Optional[str] = None) -> Dict:
    """Scan for source files and check test coverage."""
    scan_root = project_path / module_path if module_path else project_path

    if not scan_root.is_dir():
        return {
            "passed": None,
            "error": f"Module path not found: {scan_root}",
        }

    source_files: List[Path] = []
    test_files: List[Path] = []
    covered: List[Dict] = []
    uncovered: List[Dict] = []
    exempt: List[Dict] = []

    # Collect all source and test files
    for root, dirs, files in os.walk(scan_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            filepath = Path(root) / fname
            if filepath.suffix not in SOURCE_EXTENSIONS:
                continue

            if is_test_file(filepath):
                test_files.append(filepath)
            else:
                source_files.append(filepath)

    # Check each source file for corresponding tests
    for src in source_files:
        relpath = str(src.relative_to(project_path))

        if is_exempt(src):
            exempt.append({"file": relpath, "reason": "exempt (config/types/small)"})
            continue

        test = find_test_file(src, project_path)
        if test:
            covered.append({
                "file": relpath,
                "test": str(test.relative_to(project_path)),
            })
        else:
            uncovered.append({"file": relpath})

    total_checkable = len(covered) + len(uncovered)
    coverage_pct = round(len(covered) / total_checkable * 100) if total_checkable > 0 else 100

    return {
        "passed": len(uncovered) == 0,
        "source_files": len(source_files),
        "test_files": len(test_files),
        "exempt_files": len(exempt),
        "covered": len(covered),
        "uncovered": len(uncovered),
        "coverage_pct": coverage_pct,
        "uncovered_files": uncovered[:20],  # Cap output
        "covered_files": covered[:10],  # Sample
    }


# =============================================================================
#  TDD LOCK
# =============================================================================

LOCK_FILENAME = ".tdd_lock"


def hash_file(filepath: Path) -> str:
    """SHA256 hash of a file's content."""
    h = hashlib.sha256()
    try:
        h.update(filepath.read_bytes())
    except OSError:
        return "unreadable"
    return h.hexdigest()


def create_lock(project_path: Path, test_files: List[Path], module: Optional[str]) -> Path:
    """Create or UPDATE a .tdd_lock file with hashes of test files.

    The lock captures the state of test files at TDD Gate time.
    verify.py P10 compares current test file hashes against this lock
    to detect post-implementation test modifications.

    ADDITIVE: If a .tdd_lock already exists, new test file hashes are
    MERGED into it. This supports multi-feature workflows:
      Feature A: write tests → --lock (creates lock with A's tests)
      Feature B: write tests → --lock (merges B's tests into existing lock)
      verify.py P10 checks ALL locked test files.
    """
    lock_path = project_path / LOCK_FILENAME

    # Load existing lock if present (additive merge)
    existing_files: dict = {}
    if lock_path.exists():
        try:
            existing_data = json.loads(lock_path.read_text(encoding="utf-8"))
            existing_files = existing_data.get("test_files", {})
        except (json.JSONDecodeError, OSError):
            pass  # Corrupted lock — start fresh

    # Merge new hashes into existing
    for tf in sorted(test_files):
        relpath = str(tf.relative_to(project_path))
        existing_files[relpath] = hash_file(tf)

    lock_data = {
        "gate": "TDD",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "module": module,
        "test_file_count": len(existing_files),
        "test_files": existing_files,
    }

    lock_path.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")
    return lock_path


def collect_test_files(project_path: Path, module_path: Optional[str] = None) -> List[Path]:
    """Collect all test files in the project/module."""
    scan_root = project_path / module_path if module_path else project_path
    test_files: List[Path] = []

    if not scan_root.is_dir():
        return test_files

    for root, dirs, files in os.walk(scan_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            filepath = Path(root) / fname
            if filepath.suffix not in SOURCE_EXTENSIONS:
                continue
            if is_test_file(filepath):
                test_files.append(filepath)

    return test_files


# =============================================================================
#  REPORT
# =============================================================================

def format_human_report(result: Dict, module: Optional[str]) -> str:
    """Format results as a human-readable report."""
    lines = [
        "",
        "=" * 50,
        "TDD GATE CHECK".center(50),
        "=" * 50,
        "",
    ]

    if result.get("error"):
        lines.append(f"❌ ERROR: {result['error']}")
        return "\n".join(lines)

    scope = f"Module: {module}" if module else "Scope: entire project"
    lines.append(scope)
    lines.append(f"Source files: {result['source_files']}")
    lines.append(f"Test files:   {result['test_files']}")
    lines.append(f"Exempt:       {result['exempt_files']}")
    lines.append(f"Coverage:     {result['covered']}/{result['covered'] + result['uncovered']} ({result['coverage_pct']}%)")
    lines.append("")

    if result["passed"]:
        lines.append("✅ TDD GATE: PASS — test files exist for all source modules")
    else:
        lines.append(f"❌ TDD GATE: FAIL — {result['uncovered']} source file(s) have no tests")
        lines.append("")
        lines.append("Missing test files for:")
        for f in result["uncovered_files"]:
            lines.append(f"  • {f['file']}")

    lines.append("")
    lines.append("=" * 50)
    return "\n".join(lines)


# =============================================================================
#  MAIN
# =============================================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stream Coding — TDD Gate Check",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Checks that test files exist for source modules before implementation.
Structural enforcement for the TDD Gate.

Examples:
    python tdd_check.py .                        # Check entire project
    python tdd_check.py . --module src/auth      # Check specific module
    python tdd_check.py . --lock                 # Check + create lock file
    python tdd_check.py . --json                 # JSON output
""",
    )
    parser.add_argument("project", help="Project path to validate")
    parser.add_argument("--module", default=None, help="Specific module path to check (relative to project)")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Output as JSON")
    parser.add_argument("--lock", action="store_true", help="Create .tdd_lock file on PASS (for verify.py P10)")

    args = parser.parse_args()

    project_path = Path(args.project).resolve()
    if not project_path.is_dir():
        msg = f"Error: Not a directory: {project_path}"
        if args.json_output:
            print(json.dumps({"error": msg}))
        else:
            print(msg, file=sys.stderr)
        return 2

    result = scan_module(project_path, args.module)

    # Create lock file if requested and check passed
    lock_created = False
    if args.lock and result.get("passed"):
        test_files = collect_test_files(project_path, args.module)
        lock_path = create_lock(project_path, test_files, args.module)
        lock_created = True
        if not args.json_output:
            print(f"\n🔒 TDD Lock created: {lock_path}")
            print(f"   {len(test_files)} test file(s) hashed")
            print(f"   verify.py P10 will enforce this lock")

    if args.json_output:
        report = {
            "gate": "TDD",
            "project": str(project_path),
            "module": args.module,
            **result,
            "verdict": "PASS" if result.get("passed") else "FAIL",
            "lock_created": lock_created,
        }
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(result, args.module))

    if result.get("passed") is False:
        return 1
    if result.get("passed") is None:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
