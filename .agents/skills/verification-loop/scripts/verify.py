#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""
Stream Coding — Master Verification Runner
===========================================

Priority-ordered validation runner for the verification-loop skill.
Orchestrates build, lint, type-check, test, security, and architecture scans.
Stops on first CRITICAL failure.

Usage:
    python verify.py <project_path>                    # Auto-detect and run
    python verify.py <project_path> --priority P0      # Security only
    python verify.py <project_path> --priority P0,P1,P3      # Security + Build + Lint
    python verify.py <project_path> --priority P6             # Stub detection only
    python verify.py <project_path> --priority P7             # Architecture only
    python verify.py <project_path> --json             # JSON output
    python verify.py <project_path> --stop-on-fail     # Stop on first failure
    python verify.py --help

Priority Order:
    P0: Security Scan (secrets, dangerous patterns)     — CRITICAL
    P1: Build Verification (compile/build)              — CRITICAL
    P2: Type Check (static analysis)                    — HIGH
    P3: Lint Check (code style/quality)                 — HIGH
    P4: Test Suite (unit + integration)                 — HIGH
    P5: Debug Artifacts (console.log, print, TODO)      — MEDIUM
    P6: Stub Detection (empty returns, placeholders)    — MEDIUM
    P7: Architecture (structural quality via Sentrux)   — HIGH
    P8: Spec Conformance (exports, routes, files)       — HIGH
    P9: Test Quality (assertion density + delegation)    — HIGH
    P10: TDD Sequence (.tdd_lock enforcement)            — HIGH

Exit Codes:
    0 — All checks passed
    1 — One or more checks failed
    2 — Invalid arguments or project path

Output: JSON to stdout when --json is used, human-readable otherwise.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# =============================================================================
#  CONFIGURATION
# =============================================================================

SKIP_DIRS = frozenset({
    "node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv",
    ".next", ".terraform", "vendor", "target", ".agents", ".agent",
    "coverage", ".nyc_output", ".pytest_cache", ".mypy_cache",
})

CODE_EXTENSIONS = frozenset({
    ".go", ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".java",
    ".kt", ".kts", ".swift", ".php", ".cpp", ".cc", ".c", ".h",
    ".tf", ".hcl",
})

SECRET_PATTERNS: List[Tuple[str, str, str]] = [
    # Cloud credentials
    (r"AKIA[0-9A-Z]{16}", "AWS Access Key", "critical"),
    (r"-----BEGIN\s+(RSA|PRIVATE|EC|OPENSSH)\s+KEY-----", "Private Key", "critical"),
    (r"(mongodb|postgres|mysql|redis):\/\/[^\s\"']+", "Database URI", "critical"),

    # API keys and tokens
    (r"(?:api[_-]?key|apikey)\s*[=:]\s*[\"'][^\"']{10,}[\"']", "API Key", "high"),
    (r"(?:secret|password|passwd)\s*[=:]\s*[\"'][^\"']{4,}[\"']", "Hardcoded Secret", "high"),
    (r"bearer\s+[a-zA-Z0-9\-_.]{20,}", "Bearer Token", "high"),
    (r"ghp_[a-zA-Z0-9]{36}", "GitHub PAT", "critical"),
    (r"gho_[a-zA-Z0-9]{36}", "GitHub OAuth Token", "critical"),
    (r"sk-[a-zA-Z0-9]{32,}", "OpenAI/Stripe Key", "critical"),

    # SSH / JWT
    (r"ssh-rsa\s+[A-Za-z0-9+/]{100,}", "SSH Public Key (embedded)", "medium"),
    (r"eyJ[A-Za-z0-9-_]+\.eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+", "JWT Token", "high"),
]

DANGEROUS_CODE_PATTERNS: List[Tuple[str, str, str, str]] = [
    # Injection risks
    (r"\beval\s*\(", "eval()", "critical", "Code injection"),
    (r"\bexec\s*\(", "exec()", "high", "Code injection"),
    (r"child_process\.exec\s*\(", "child_process.exec", "high", "Command injection"),
    (r"subprocess\.call\s*\([^)]*shell\s*=\s*True", "subprocess shell=True", "high", "Command injection"),

    # XSS
    (r"dangerouslySetInnerHTML", "dangerouslySetInnerHTML", "high", "XSS"),
    (r"\.innerHTML\s*=", "innerHTML assignment", "medium", "XSS"),

    # SQL injection
    (r"""[\"'][^\"']*\+\s*\w+\s*\+\s*[\"'].*(?:SELECT|INSERT|UPDATE|DELETE)""",
     "SQL string concat", "critical", "SQL injection"),
    (r'f"[^"]*(?:SELECT|INSERT|UPDATE|DELETE)[^"]*\{', "SQL f-string", "critical", "SQL injection"),

    # Unsafe config
    (r"verify\s*=\s*False", "SSL verify disabled", "high", "MITM"),
    (r"pickle\.loads?\s*\(", "pickle usage", "high", "Deserialization"),
    (r"yaml\.load\s*\([^)]*\)(?!\s*,\s*Loader)", "Unsafe YAML load", "high", "Deserialization"),
]

DEBUG_PATTERNS: List[Tuple[str, str]] = [
    (r"\bconsole\.log\s*\(", "console.log"),
    (r"\bprint\s*\((?!.*#\s*noqa)", "print()"),
    (r"\bfmt\.Print(?:ln|f)?\s*\((?!.*//\s*noqa)", "fmt.Print"),
    (r"\bSystem\.out\.print", "System.out.print"),
    (r"\b(?:TODO|FIXME|HACK|XXX)\b(?!\s*[\(#]?\s*[A-Z]+-\d+)", "TODO/FIXME without ticket"),
]

STUB_PATTERNS: List[Tuple[str, str, str]] = [
    # Empty/static returns (any language) — restricted to high-confidence patterns.
    # `return []` excluded from line-level matching (L043): too many FPs on guard clauses
    # (TS/JS input validation) and Go nil-to-empty normalization. Caught by
    # function-body-only detection for Go below.
    (r"\breturn\s*\{\s*\}", "Returns empty object", "medium"),
    # L042: return "" excluded from Go files at scan time (see check_p6_stubs)
    # Same as L040: only flag when it's the ONLY statement in a function body.
    (r'\breturn\s*""', "Returns empty string", "medium"),

    # Go nil returns — only flag when it's the ONLY statement in a function body
    # (true stub: func Foo() error { return nil }). L040: bare `return nil` is the
    # idiomatic Go success return for `func() error` — 17/17 FP on AgentShield.
    # Excluded from Go files at scan time (see check_p6_stubs).

    # Placeholder values
    (r"""["']placeholder""", "Placeholder string value", "medium"),
    (r"""["']not[- ](?:yet[- ])?implemented""", "Not-implemented string", "medium"),
    (r"""["']coming[- ]soon""", "Coming-soon string", "medium"),

    # Explicit stub markers (comments)
    (r"//\s*STUB\b", "Explicit STUB comment", "medium"),
    (r"#\s*STUB\b", "Explicit STUB comment (Python/Ruby)", "medium"),
    (r"//\s*(?:Will|TODO:?)\s+implement", "Deferred implementation comment", "medium"),
    (r"#\s*(?:Will|TODO:?)\s+implement", "Deferred implementation comment (Python)", "medium"),

    # High-confidence stub markers (function/variable names)
    (r"\bstub[A-Z_]\w*\s*[\(={]", "Stub in function/variable name", "high"),
    (r"\bplaceholder[A-Z_]\w*\s*[\(={]", "Placeholder in function/variable name", "high"),

    # Stub comments on adjacent lines (// Stub, // placeholder, // not implemented)
    (r"//\s*(?:Stub|stub|placeholder|not\s+implemented|noop|no-op)\b", "Stub/placeholder comment", "medium"),
    (r"#\s*(?:Stub|stub|placeholder|not\s+implemented|noop|no-op)\b", "Stub/placeholder comment (Python)", "medium"),

    # Language-specific unambiguous stubs
    (r"raise\s+NotImplementedError", "Raises NotImplementedError (Python)", "medium"),
    (r"return\s*<div>\w+</div>", "React stub component", "medium"),
    (r"Response\.json\s*\(\s*\[\s*\]\s*\)", "API returns empty JSON array", "medium"),
    (r"w\.Header\(\).*w\.Write\(\[\]byte\(`?\[\]`?\)\)", "Go handler returns empty", "medium"),
    (r"""panic\s*\(\s*["']not\s+implemented""", "Go panic not-implemented", "medium"),

    # HTTP status stubs (common AI pattern — handlers that return 501)
    (r"(?:WriteHeader|w\.WriteHeader)\s*\(\s*(?:http\.)?Status(?:NotImplemented|501)\s*\)", "501 Not Implemented handler", "high"),
]


# =============================================================================
#  BUILD SYSTEM DETECTION
# =============================================================================

BUILD_SYSTEMS: List[Dict[str, Any]] = [
    {
        "name": "Go",
        "indicator": "go.mod",
        "build_cmd": ["go", "build", "./..."],
        "type_cmd": ["go", "vet", "./..."],
        "lint_cmd": ["golangci-lint", "run", "--timeout", "2m"],
        "test_cmd": ["go", "test", "./...", "-count=1", "-timeout", "2m"],
    },
    {
        "name": "Node.js (npm)",
        "indicator": "package.json",
        "build_cmd_script": "build",
        "type_cmd_script": "typecheck",
        "type_cmd_fallback": ["npx", "tsc", "--noEmit"],
        "lint_cmd_script": "lint",
        "test_cmd_script": "test",
    },
    {
        "name": "Python",
        "indicator": "pyproject.toml",
        "type_cmd": ["mypy", "."],
        "type_cmd_fallback": ["pyright", "."],
        "lint_cmd": ["ruff", "check", "."],
        "test_cmd": ["pytest", "--tb=short", "-q"],
    },
    {
        "name": "Python (requirements)",
        "indicator": "requirements.txt",
        "type_cmd": ["mypy", "."],
        "lint_cmd": ["ruff", "check", "."],
        "test_cmd": ["pytest", "--tb=short", "-q"],
    },
    {
        "name": "Rust",
        "indicator": "Cargo.toml",
        "build_cmd": ["cargo", "build"],
        "type_cmd": ["cargo", "check"],
        "lint_cmd": ["cargo", "clippy"],
        "test_cmd": ["cargo", "test"],
    },
    {
        "name": "Terraform",
        "indicator": "*.tf",
        "build_cmd": ["terraform", "validate"],
        "lint_cmd": ["tflint", "--recursive"],
    },
    {
        "name": "Java (Maven)",
        "indicator": "pom.xml",
        "build_cmd": ["mvn", "compile", "-q"],
        "test_cmd": ["mvn", "test", "-q"],
    },
    {
        "name": "Java (Gradle)",
        "indicator": "build.gradle",
        "build_cmd": ["./gradlew", "compileJava"],
        "test_cmd": ["./gradlew", "test"],
    },
]


def detect_build_system(project_path: Path) -> Optional[Dict[str, Any]]:
    """Auto-detect the project's build system."""
    for bs in BUILD_SYSTEMS:
        indicator = bs["indicator"]
        if "*" in indicator:
            # Glob match
            if list(project_path.glob(indicator)):
                return bs
        elif (project_path / indicator).exists():
            return bs
    return None


def get_npm_script_cmd(project_path: Path, script_name: str) -> Optional[List[str]]:
    """Check if an npm script exists and return the command."""
    pkg_path = project_path / "package.json"
    if not pkg_path.exists():
        return None
    try:
        with open(pkg_path, "r") as f:
            pkg = json.load(f)
        if script_name in pkg.get("scripts", {}):
            return ["npm", "run", script_name, "--", "--if-present"]
        return None
    except (json.JSONDecodeError, OSError):
        return None


# =============================================================================
#  CHECK RUNNERS
# =============================================================================

def run_cmd(cmd: List[str], cwd: str, timeout: int = 120) -> Dict[str, Any]:
    """Run a command and return structured result."""
    start = time.monotonic()
    # Extend PATH with common Go and local binary directories.
    home = Path.home()
    extra_paths = [str(home / "go" / "bin"), str(home / ".local" / "bin")]
    env = {**os.environ, "PAGER": "cat", "FORCE_COLOR": "0", "NO_COLOR": "1"}
    env["PATH"] = os.pathsep.join(extra_paths + [env.get("PATH", "")])
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        duration = round(time.monotonic() - start, 1)
        return {
            "passed": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout[-2000:] if result.stdout else "",
            "stderr": result.stderr[-2000:] if result.stderr else "",
            "duration_s": duration,
            "command": " ".join(cmd),
        }
    except FileNotFoundError:
        return {
            "passed": None,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Command not found: {cmd[0]}",
            "duration_s": 0,
            "command": " ".join(cmd),
            "skipped": True,
        }
    except subprocess.TimeoutExpired:
        duration = round(time.monotonic() - start, 1)
        return {
            "passed": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Timeout after {timeout}s",
            "duration_s": duration,
            "command": " ".join(cmd),
        }


def check_p0_security(project_path: Path) -> Dict[str, Any]:
    """P0: Security scan — secrets and dangerous patterns."""
    findings: List[Dict[str, str]] = []
    scanned = 0

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in CODE_EXTENSIONS and fname not in {".env", ".env.local", ".env.development"}:
                continue
            filepath = Path(root) / fname
            scanned += 1
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            relpath = str(filepath.relative_to(project_path))

            # Secrets
            for pattern, name, severity in SECRET_PATTERNS:
                for match in re.finditer(pattern, content, re.IGNORECASE):
                    line_num = content[:match.start()].count("\n") + 1
                    findings.append({
                        "file": relpath,
                        "line": str(line_num),
                        "type": "secret",
                        "name": name,
                        "severity": severity,
                    })

            # Dangerous code patterns
            for line_num, line in enumerate(content.splitlines(), 1):
                for pattern, name, severity, category in DANGEROUS_CODE_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        # L039: Skip eval()/exec() on .go files when it's a method call
                        # Go's OPA r.Eval(ctx) and DB pool.Exec(ctx) are typed SDK methods,
                        # not code injection. Method calls have a `.` receiver prefix.
                        if name in ("eval()", "exec()") and ext == ".go" and re.search(r'\.\w*(?:Eval|Exec)\s*\(', line):
                            continue
                        findings.append({
                            "file": relpath,
                            "line": str(line_num),
                            "type": "dangerous_pattern",
                            "name": name,
                            "severity": severity,
                            "category": category,
                            "snippet": line.strip()[:100],
                        })

    critical = sum(1 for f in findings if f["severity"] == "critical")
    high = sum(1 for f in findings if f["severity"] == "high")

    return {
        "check": "P0_Security",
        "priority": "P0",
        "passed": critical == 0,
        "scanned_files": scanned,
        "findings_count": len(findings),
        "critical": critical,
        "high": high,
        "findings": findings[:30],  # Cap output
    }


def check_p1_build(project_path: Path, bs: Optional[Dict]) -> Dict[str, Any]:
    """P1: Build verification."""
    if not bs:
        return {"check": "P1_Build", "priority": "P1", "passed": None, "skipped": True,
                "reason": "No build system detected"}

    cmd = None
    if "build_cmd" in bs:
        cmd = bs["build_cmd"]
    elif "build_cmd_script" in bs:
        cmd = get_npm_script_cmd(project_path, bs["build_cmd_script"])

    if not cmd:
        return {"check": "P1_Build", "priority": "P1", "passed": None, "skipped": True,
                "reason": f"No build command for {bs['name']}"}

    result = run_cmd(cmd, str(project_path), timeout=180)
    return {"check": "P1_Build", "priority": "P1", "build_system": bs["name"], **result}


def check_p2_types(project_path: Path, bs: Optional[Dict]) -> Dict[str, Any]:
    """P2: Type checking."""
    if not bs:
        return {"check": "P2_Types", "priority": "P2", "passed": None, "skipped": True,
                "reason": "No build system detected"}

    cmd = None
    if "type_cmd" in bs:
        cmd = bs["type_cmd"]
    elif "type_cmd_script" in bs:
        cmd = get_npm_script_cmd(project_path, bs["type_cmd_script"])
        if not cmd and "type_cmd_fallback" in bs:
            cmd = bs["type_cmd_fallback"]
    elif "type_cmd_fallback" in bs:
        cmd = bs["type_cmd_fallback"]

    if not cmd:
        return {"check": "P2_Types", "priority": "P2", "passed": None, "skipped": True,
                "reason": f"No type check command for {bs['name']}"}

    result = run_cmd(cmd, str(project_path), timeout=120)
    # Try fallback if primary failed due to missing command
    if result.get("skipped") and "type_cmd_fallback" in bs:
        result = run_cmd(bs["type_cmd_fallback"], str(project_path), timeout=120)

    return {"check": "P2_Types", "priority": "P2", "build_system": bs["name"], **result}


def check_p3_lint(project_path: Path, bs: Optional[Dict]) -> Dict[str, Any]:
    """P3: Lint check."""
    if not bs:
        return {"check": "P3_Lint", "priority": "P3", "passed": None, "skipped": True,
                "reason": "No build system detected"}

    cmd = None
    if "lint_cmd" in bs:
        cmd = bs["lint_cmd"]
    elif "lint_cmd_script" in bs:
        cmd = get_npm_script_cmd(project_path, bs["lint_cmd_script"])

    if not cmd:
        return {"check": "P3_Lint", "priority": "P3", "passed": None, "skipped": True,
                "reason": f"No lint command for {bs['name']}"}

    result = run_cmd(cmd, str(project_path), timeout=120)
    return {"check": "P3_Lint", "priority": "P3", "build_system": bs["name"], **result}


def check_p4_tests(project_path: Path, bs: Optional[Dict]) -> Dict[str, Any]:
    """P4: Test suite."""
    if not bs:
        return {"check": "P4_Tests", "priority": "P4", "passed": None, "skipped": True,
                "reason": "No build system detected"}

    cmd = None
    if "test_cmd" in bs:
        cmd = bs["test_cmd"]
    elif "test_cmd_script" in bs:
        cmd = get_npm_script_cmd(project_path, bs["test_cmd_script"])

    if not cmd:
        return {"check": "P4_Tests", "priority": "P4", "passed": None, "skipped": True,
                "reason": f"No test command for {bs['name']}"}

    result = run_cmd(cmd, str(project_path), timeout=300)
    return {"check": "P4_Tests", "priority": "P4", "build_system": bs["name"], **result}


def check_p5_debug_artifacts(project_path: Path) -> Dict[str, Any]:
    """P5: Debug artifacts scan — console.log, print, TODO without ticket."""
    findings: List[Dict[str, str]] = []
    scanned = 0

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in CODE_EXTENSIONS:
                continue
            # Skip test files for debug artifact scanning
            if "test" in fname.lower() or "spec" in fname.lower():
                continue
            filepath = Path(root) / fname
            scanned += 1
            try:
                lines = filepath.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue

            relpath = str(filepath.relative_to(project_path))
            for line_num, line in enumerate(lines, 1):
                for pattern, name in DEBUG_PATTERNS:
                    if re.search(pattern, line):
                        findings.append({
                            "file": relpath,
                            "line": str(line_num),
                            "type": "debug_artifact",
                            "name": name,
                            "severity": "medium",
                            "snippet": line.strip()[:100],
                        })

    return {
        "check": "P5_DebugArtifacts",
        "priority": "P5",
        "passed": len(findings) == 0,
        "scanned_files": scanned,
        "findings_count": len(findings),
        "findings": findings[:30],
    }


def check_p6_stubs(project_path: Path) -> Dict[str, Any]:
    """P6: Stub detection — empty returns, placeholder values, deferred implementations.

    Catches the common AI failure mode where generated files compile, type-check,
    and lint clean but contain no real logic — just stubs that return empty data.
    Identified via ablation test against GSD's 4-level artifact verification.
    """
    findings: List[Dict[str, str]] = []
    scanned = 0

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in CODE_EXTENSIONS:
                continue
            # Skip test files — stubs in tests are mocks, not bugs
            if "test" in fname.lower() or "spec" in fname.lower() or "mock" in fname.lower():
                continue
            # Skip fixture/example files
            if "fixture" in fname.lower() or "example" in fname.lower():
                continue
            filepath = Path(root) / fname
            scanned += 1
            try:
                lines = filepath.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue

            relpath = str(filepath.relative_to(project_path))
            for line_num, line in enumerate(lines, 1):
                for pattern, name, severity in STUB_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        # L042: Skip `return ""` on .go files — idiomatic zero-value return.
                        # Only true stubs are caught by the Go-specific detector below.
                        if ext == ".go" and name == "Returns empty string":
                            continue
                        findings.append({
                            "file": relpath,
                            "line": str(line_num),
                            "type": "stub",
                            "name": name,
                            "severity": severity,
                            "snippet": line.strip()[:100],
                        })

            # L040/L042: Go-specific true stub detection
            # Only flag `return nil` or `return ""` when it's the ONLY statement in a
            # function body. Normal `return nil` / `return ""` in Go is idiomatic.
            if ext == ".go":
                content_str = "\n".join(lines)
                # Match func declarations where body is only `return nil` or `return ""`
                go_stub_pattern = re.compile(
                    r'func\s+(?:\([^)]*\)\s*)?\w+\s*\([^)]*\)\s*(?:\([^)]*\)|error|[\w.]+)?\s*\{\s*\n\s*return\s+(?:nil|"")\s*\n\s*\}',
                    re.MULTILINE,
                )
                for m in go_stub_pattern.finditer(content_str):
                    stub_line = content_str[:m.start()].count("\n") + 1
                    findings.append({
                        "file": relpath,
                        "line": str(stub_line),
                        "type": "stub",
                        "name": "Go func body is only `return nil/\"\"` — true stub",
                        "severity": "high",
                        "snippet": m.group(0).strip()[:100],
                    })

    return {
        "check": "P6_StubDetection",
        "priority": "P6",
        "passed": len(findings) == 0,
        "scanned_files": scanned,
        "findings_count": len(findings),
        "findings": findings[:30],
    }


def check_p7_architecture(project_path: Path) -> Dict[str, Any]:
    """P7: Architectural quality gate — structural health via Sentrux.

    Opt-in: only runs when .sentrux/rules.toml exists in the project.
    Runs two sub-checks:
      1. `sentrux check` — enforces rules.toml constraints (layers, boundaries, thresholds)
      2. `sentrux gate`  — regression detection against saved baseline
    """
    rules_file = project_path / ".sentrux" / "rules.toml"
    if not rules_file.exists():
        return {
            "check": "P7_Architecture",
            "priority": "P7",
            "passed": None,
            "skipped": True,
            "reason": "No .sentrux/rules.toml found (run install.sh to set up)",
        }

    # Resolve sentrux binary — install.sh puts it in ~/.local/bin which
    # may not be in PATH for subprocess calls.
    sentrux_bin = "sentrux"
    local_bin = Path.home() / ".local" / "bin" / "sentrux"
    if local_bin.is_file():
        sentrux_bin = str(local_bin)

    # Sub-check 1: sentrux check (rules enforcement)
    check_result = run_cmd(
        [sentrux_bin, "check", str(project_path)],
        str(project_path),
        timeout=60,
    )

    if check_result.get("skipped"):
        return {
            "check": "P7_Architecture",
            "priority": "P7",
            "passed": None,
            "skipped": True,
            "reason": "sentrux binary not found (install via: install.sh)",
        }

    # Parse violations from output
    violations: List[Dict[str, str]] = []
    quality_signal = ""
    output = (check_result.get("stdout", "") + check_result.get("stderr", ""))

    for line in output.splitlines():
        line_stripped = line.strip()
        if line_stripped.startswith("Quality:"):
            quality_signal = line_stripped.split(":", 1)[1].strip()
        elif line_stripped.startswith("✗ [Error]") or line_stripped.startswith("✗ [Warning]"):
            severity = "error" if "[Error]" in line_stripped else "warning"
            # Extract rule and message after the severity tag
            parts = line_stripped.split("]", 1)
            message = parts[1].strip() if len(parts) > 1 else line_stripped
            violations.append({
                "type": "architectural_violation",
                "severity": severity,
                "message": message[:200],
            })

    # Sub-check 2: sentrux gate (regression detection) — only if baseline exists
    baseline_file = project_path / ".sentrux" / "baseline.json"
    gate_passed = True
    gate_info = ""

    if baseline_file.exists():
        # L064/AP-LE-3: Skip regression comparison if baseline was saved from
        # an empty repo (0 import edges). An empty-repo baseline has quality 1.0
        # because there's nothing to have problems with — first real code will
        # always "regress" to a normal score, which is a false positive.
        baseline_is_empty = False
        try:
            baseline_data = json.loads(baseline_file.read_text(encoding="utf-8"))
            if baseline_data.get("total_import_edges", -1) == 0:
                baseline_is_empty = True
        except (json.JSONDecodeError, OSError):
            pass

        if baseline_is_empty:
            gate_info = "Baseline from empty repo (0 edges) — skipped regression check. Re-baseline after BUILD."
        else:
            gate_result = run_cmd(
                [sentrux_bin, "gate", str(project_path)],
                str(project_path),
                timeout=60,
            )
            gate_output = (gate_result.get("stdout", "") + gate_result.get("stderr", ""))
            gate_passed = gate_result.get("passed", True)

            for line in gate_output.splitlines():
                if "Quality:" in line:
                    gate_info = line.strip()
                    break

            if not gate_passed:
                violations.append({
                    "type": "regression",
                    "severity": "error",
                    "message": f"Structural regression detected. {gate_info}",
                })

    rules_passed = check_result.get("passed", False)
    # Gate (no regression) is the blocking check. Rule violations are warnings:
    # the rules are aspirational targets, the gate prevents quality degradation.
    overall_passed = gate_passed

    return {
        "check": "P7_Architecture",
        "priority": "P7",
        "passed": overall_passed,
        "quality_signal": quality_signal,
        "rules_pass": rules_passed,
        "gate_pass": gate_passed,
        "violation_count": len(violations),
        "violations": violations[:20],
        "gate_info": gate_info,
        "duration_s": check_result.get("duration_s", 0),
    }


def check_p8_spec_conformance(project_path: Path) -> Dict[str, Any]:
    """P8: Spec conformance — run spec_conformance.py to detect spec/code drift."""
    # Find spec_conformance.py relative to this script
    this_dir = Path(__file__).parent
    conformance_script = this_dir / "spec_conformance.py"

    if not conformance_script.exists():
        return {
            "check": "P8_SpecConformance",
            "priority": "P8",
            "passed": None,
            "skipped": True,
            "reason": f"spec_conformance.py not found at {conformance_script}",
        }

    # Check for project-level spec scope config: .specconformance
    # If the file exists and contains a relative path to a spec file,
    # scope conformance checking to just that file. This prevents false
    # positives in multi-spec projects where docs/ contains specs for
    # separate subprojects (e.g., a VS Code extension, a dashboard).
    spec_arg: List[str] = []
    spec_config = project_path / ".specconformance"
    if spec_config.is_file():
        try:
            spec_path = spec_config.read_text(encoding="utf-8").strip()
            if spec_path and (project_path / spec_path).exists():
                spec_arg = ["--spec", spec_path]
        except OSError:
            pass

    start = time.monotonic()
    try:
        result = subprocess.run(
            [sys.executable, str(conformance_script), str(project_path)]
            + spec_arg + ["--json"],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(project_path),
        )
    except subprocess.TimeoutExpired:
        return {
            "check": "P8_SpecConformance",
            "priority": "P8",
            "passed": False,
            "reason": "spec_conformance.py timed out after 60s",
            "duration_s": round(time.monotonic() - start, 1),
        }
    except Exception as e:
        return {
            "check": "P8_SpecConformance",
            "priority": "P8",
            "passed": False,
            "reason": f"Failed to run spec_conformance.py: {e}",
            "duration_s": round(time.monotonic() - start, 1),
        }

    duration = round(time.monotonic() - start, 1)

    # Parse JSON output
    try:
        report = json.loads(result.stdout)
    except (json.JSONDecodeError, ValueError):
        # No JSON output — probably no spec found
        if result.returncode == 0:
            return {
                "check": "P8_SpecConformance",
                "priority": "P8",
                "passed": None,
                "skipped": True,
                "reason": "No spec files found (nothing to check)",
                "duration_s": duration,
            }
        return {
            "check": "P8_SpecConformance",
            "priority": "P8",
            "passed": False,
            "reason": f"spec_conformance.py produced invalid output",
            "stderr": result.stderr[:500] if result.stderr else "",
            "duration_s": duration,
        }

    status = report.get("status", "UNKNOWN")
    if status in ("NO_SPEC", "EMPTY_SPEC"):
        return {
            "check": "P8_SpecConformance",
            "priority": "P8",
            "passed": None,
            "skipped": True,
            "reason": report.get("message", "No spec found"),
            "duration_s": duration,
        }

    # Collect divergence details
    checks = report.get("checks", {})
    divergences = []
    for check_name, check_data in checks.items():
        if check_data.get("divergence"):
            for finding in check_data.get("findings", [])[:10]:
                item = finding.get("symbol") or finding.get("route") or finding.get("file") or "unknown"
                divergences.append(f"{check_name}: {item}")

    return {
        "check": "P8_SpecConformance",
        "priority": "P8",
        "passed": status == "CONFORMS",
        "status": status,
        "divergence_count": len(divergences),
        "divergences": divergences[:20],
        "spec_files": report.get("spec_files", []),
        "duration_s": duration,
    }


def check_p9_test_quality(project_path: Path) -> Dict[str, Any]:
    """P9: Test quality — assertion density scoring + delegation detection.

    Two-layer defense against L005 (gate skip under task pressure):
    Layer 1 (delegation): Does the test file import production code?
    Layer 2 (density): Does it assert enough per test case?

    Tests that only check existence/registration (e.g., route is defined, function
    returns non-nil) are not behavioral tests. Tests that import nothing from
    production code are testing hardcoded inline data (confirmation-bias indicator).
    """
    # Assertion patterns by language
    assertion_patterns = [
        # Go — testify
        r'\b(?:assert|require)\.(?:Equal|NotEqual|Contains|NoError|Error|True|False|Nil|NotNil|Len|Greater|Less|Empty|NotEmpty|JSONEq)\b',
        # Go — stdlib testing (L041: t.Errorf/t.Fatalf are the primary assertion mechanism)
        r'\bt\.(?:Errorf?|Fatalf?|Fail|FailNow)\b',
        # Python
        r'\b(?:assert\s|self\.assert|assertEqual|assertTrue|assertFalse|assertRaises|assertIn|assertIsNotNone|pytest\.raises)\b',
        # TypeScript/JavaScript
        r'\bexpect\s*\(',
        # Rust
        r'\b(?:assert!|assert_eq!|assert_ne!|panic!)\b',
        # Java/Kotlin
        r'\b(?:assertEquals|assertNotNull|assertTrue|assertFalse|assertThrows|verify)\s*\(',
    ]

    # Test case definition patterns
    test_case_patterns = [
        r'(?:^|\s)(?:it|test|specify)\s*\(',   # JS/TS
        r'func\s+Test\w+\s*\(',                # Go
        r'def\s+test_\w+',                      # Python
        r'#\[test\]',                            # Rust
        r'@Test',                                # Java/Kotlin
    ]

    # Production import patterns (delegation detection)
    production_import_patterns = {
        ".ts":  [r"import\s+.*\s+from\s+['\"]\.\.?/", r"import\s+.*\s+from\s+['\"]@", r"\}\s*from\s+['\"]\.\.?/", r"\}\s*from\s+['\"]@"],
        ".tsx": [r"import\s+.*\s+from\s+['\"]\.\.?/", r"import\s+.*\s+from\s+['\"]@", r"\}\s*from\s+['\"]\.\.?/", r"\}\s*from\s+['\"]@"],
        ".js":  [r"import\s+.*\s+from\s+['\"]\.\.?/", r"require\s*\(\s*['\"]\.\.?/"],
        ".jsx": [r"import\s+.*\s+from\s+['\"]\.\.?/"],
        ".py":  [r"from\s+\.\s+import", r"from\s+\w+\s+import"],
        ".rs":  [r"use\s+(?:crate|super)::"],
        ".java": [r"import\s+(?!org\.junit|org\.mockito|javax\.)"],
        ".kt":  [r"import\s+(?!org\.junit|org\.mockito|kotlin\.test)"],
    }

    # Config file exclusion (L005 FP: vitest.config.ts matches "test" indicator)
    config_patterns = [r'\.config\.', r'vitest\.config', r'jest\.config', r'webpack\.config', r'tsconfig']

    test_extensions = {".go", ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".java", ".kt"}
    test_indicators = {"test", "spec", "_test.", ".test.", ".spec."}

    scanned = 0
    findings: List[Dict[str, str]] = []

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in test_extensions:
                continue
            if not any(ind in fname.lower() for ind in test_indicators):
                continue
            # Exclude config files that match test indicators
            if any(re.search(p, fname, re.IGNORECASE) for p in config_patterns):
                continue

            filepath = Path(root) / fname
            scanned += 1
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            relpath = str(filepath.relative_to(project_path))

            # --- Layer 1: Delegation check ---
            # Go same-package tests are auto-pass (implicit import)
            is_go_same_pkg = False
            if ext == ".go":
                parent = filepath.parent
                has_prod = any(
                    f.suffix == ".go" and "_test" not in f.stem
                    for f in parent.iterdir() if f.is_file()
                )
                is_go_same_pkg = has_prod

            if not is_go_same_pkg:
                import_pats = production_import_patterns.get(ext, [])
                has_prod_import = any(
                    re.search(p, line)
                    for p in import_pats
                    for line in content.splitlines()
                )
                if not has_prod_import:
                    # Count test cases to avoid flagging empty/setup files
                    tc = sum(len(re.findall(p, content, re.MULTILINE)) for p in test_case_patterns)
                    if tc > 0:
                        findings.append({
                            "file": relpath,
                            "type": "no_delegation",
                            "severity": "high",
                            "message": f"Test file imports nothing from production code — tests inline data only ({tc} test cases)",
                        })
                        continue  # Skip density check — already FAIL

            # --- Layer 2: Assertion density ---
            assertion_count = sum(
                len(re.findall(p, content, re.MULTILINE))
                for p in assertion_patterns
            )
            test_case_count = max(
                sum(len(re.findall(p, content, re.MULTILINE)) for p in test_case_patterns),
                1,  # Avoid div by zero
            )
            density = round(assertion_count / test_case_count, 2)

            if assertion_count == 0:
                findings.append({
                    "file": relpath,
                    "type": "no_assertions",
                    "severity": "high",
                    "message": "Test file contains no behavioral assertions",
                    "density": "0.0",
                })
            elif density < 1.0:
                findings.append({
                    "file": relpath,
                    "type": "low_density",
                    "severity": "high",
                    "message": f"Very low assertion density ({density}/test) — likely stub tests",
                    "density": str(density),
                })

    return {
        "check": "P9_TestQuality",
        "priority": "P9",
        "passed": len(findings) == 0,
        "scanned_test_files": scanned,
        "findings_count": len(findings),
        "findings": findings[:20],
    }


def check_p10_tdd_sequence(project_path: Path) -> Dict[str, Any]:
    """P10: TDD Sequence Enforcement — verifies the TDD Gate was actually run.

    Checks for the .tdd_lock file created by `tdd_check.py --lock`.
    If the lock exists, verifies that test file hashes haven't changed
    since the lock was created (detecting post-implementation test modifications).

    This is the structural fix for L005 (Gate Skip Under Task Pressure):
    - No lock file → TDD Gate was never run → FAIL
    - Lock exists but hashes differ → tests modified after implementation → FAIL
    - Lock exists and hashes match → TDD sequence was followed → PASS
    """
    import hashlib

    lock_path = project_path / ".tdd_lock"

    if not lock_path.exists():
        return {
            "check": "P10_TDDSequence",
            "priority": "P10",
            "passed": False,
            "reason": "No .tdd_lock file found — TDD Gate was never run. Run: python tdd_check.py . --lock",
            "fix": "python .agents/skills/verification-loop/scripts/tdd_check.py . --lock",
        }

    try:
        lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return {
            "check": "P10_TDDSequence",
            "priority": "P10",
            "passed": False,
            "reason": f"Invalid .tdd_lock file: {e}",
        }

    locked_files = lock_data.get("test_files", {})
    if not locked_files:
        return {
            "check": "P10_TDDSequence",
            "priority": "P10",
            "passed": False,
            "reason": ".tdd_lock contains no test file hashes",
        }

    # Compare current hashes against locked hashes
    modified_files: List[Dict[str, str]] = []
    missing_files: List[str] = []

    for relpath, locked_hash in locked_files.items():
        filepath = project_path / relpath
        if not filepath.exists():
            missing_files.append(relpath)
            continue

        h = hashlib.sha256()
        try:
            h.update(filepath.read_bytes())
        except OSError:
            missing_files.append(relpath)
            continue

        current_hash = h.hexdigest()
        if current_hash != locked_hash:
            modified_files.append({
                "file": relpath,
                "type": "test_modified_after_lock",
                "severity": "high",
                "message": "Test file was modified after TDD lock — possible confirmation-bias rewrite",
            })

    passed = len(modified_files) == 0 and len(missing_files) == 0

    return {
        "check": "P10_TDDSequence",
        "priority": "P10",
        "passed": passed,
        "lock_timestamp": lock_data.get("timestamp", "unknown"),
        "locked_test_files": len(locked_files),
        "modified_count": len(modified_files),
        "missing_count": len(missing_files),
        "findings": modified_files[:20],
        "missing_files": missing_files[:10],
    }


# =============================================================================
#  REPORT
# =============================================================================

def format_human_report(results: List[Dict], total_duration: float) -> str:
    """Format results as a human-readable report."""
    lines = [
        "",
        "=" * 60,
        "VERIFICATION REPORT".center(60),
        "=" * 60,
        "",
    ]

    # Summary table
    passed = sum(1 for r in results if r.get("passed") is True)
    failed = sum(1 for r in results if r.get("passed") is False)
    skipped = sum(1 for r in results if r.get("passed") is None or r.get("skipped"))

    lines.append(f"Total Duration: {total_duration:.1f}s")
    lines.append(f"Checks: {len(results)} total, {passed} passed, {failed} failed, {skipped} skipped")
    lines.append("")

    # Per-check details
    for r in results:
        if r.get("skipped") or r.get("passed") is None:
            icon = "⏭️ "
            label = "SKIP"
        elif r["passed"]:
            icon = "✅"
            label = "PASS"
        else:
            icon = "❌"
            label = "FAIL"

        duration = f" ({r.get('duration_s', 0):.1f}s)" if "duration_s" in r else ""
        check_name = r.get("check", "Unknown")
        lines.append(f"  {icon} [{label}] {check_name}{duration}")

        # Show failure details
        if r.get("passed") is False:
            if r.get("findings_count"):
                lines.append(f"       Findings: {r['findings_count']} (critical: {r.get('critical', 0)}, high: {r.get('high', 0)})")
            if r.get("stderr"):
                for err_line in r["stderr"].strip().splitlines()[:5]:
                    lines.append(f"       {err_line}")
        elif r.get("skipped"):
            lines.append(f"       Reason: {r.get('reason', 'N/A')}")

    lines.append("")

    # Verdict
    if failed > 0:
        lines.append(f"❌ VERIFICATION FAILED — {failed} check(s) need attention")
    else:
        lines.append("✅ ALL CHECKS PASSED — Ready for PR")

    lines.append("=" * 60)
    lines.append("")

    return "\n".join(lines)


# =============================================================================
#  MAIN
# =============================================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stream Coding — Master Verification Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Priority levels:
  P0  Security scan (secrets, dangerous patterns)    — CRITICAL
  P1  Build verification                             — CRITICAL
  P2  Type check                                     — HIGH
  P3  Lint check                                     — HIGH
  P4  Test suite                                     — HIGH
  P5  Debug artifacts (console.log, TODO, print)     — MEDIUM
  P6  Stub detection (empty returns, placeholders)   — MEDIUM
  P7  Architecture (Sentrux structural quality gate) — HIGH
  P8  Spec conformance (exports, routes, files)      — HIGH
  P9  Test quality (assertion density + delegation) — HIGH
  P10 TDD sequence enforcement (.tdd_lock check)    — HIGH

Examples:
  python verify.py .                          # Run all checks
  python verify.py . --priority P0            # Security only
  python verify.py . --priority P0,P1,P3      # Security + Build + Lint
  python verify.py . --priority P7            # Architecture only
  python verify.py . --json                   # JSON output
  python verify.py . --stop-on-fail           # Stop on first CRITICAL failure
""",
    )
    parser.add_argument("project", help="Project path to validate")
    # All checks enabled by default. P6 (stubs) and P7 (architecture) are opt-in
    # in that they self-skip when prerequisites are missing (e.g. no .sentrux/rules.toml).
    parser.add_argument(
        "--priority", default="P0,P1,P2,P3,P4,P5,P6,P7,P8,P9,P10",
        help="Comma-separated priority levels to run (default: all)",
    )
    parser.add_argument("--json", action="store_true", dest="json_output", help="Output as JSON")
    parser.add_argument("--stop-on-fail", action="store_true", help="Stop on first CRITICAL failure (P0/P1)")

    args = parser.parse_args()

    project_path = Path(args.project).resolve()
    if not project_path.is_dir():
        msg = f"Error: Not a directory: {project_path}"
        if args.json_output:
            print(json.dumps({"error": msg}))
        else:
            print(msg, file=sys.stderr)
        return 2

    priorities = {p.strip().upper() for p in args.priority.split(",")}
    bs = detect_build_system(project_path)

    start = time.monotonic()
    results: List[Dict[str, Any]] = []

    checks = [
        ("P0", lambda: check_p0_security(project_path)),
        ("P1", lambda: check_p1_build(project_path, bs)),
        ("P2", lambda: check_p2_types(project_path, bs)),
        ("P3", lambda: check_p3_lint(project_path, bs)),
        ("P4", lambda: check_p4_tests(project_path, bs)),
        ("P5", lambda: check_p5_debug_artifacts(project_path)),
        ("P6", lambda: check_p6_stubs(project_path)),
        ("P7", lambda: check_p7_architecture(project_path)),
        ("P8", lambda: check_p8_spec_conformance(project_path)),
        ("P9", lambda: check_p9_test_quality(project_path)),
        ("P10", lambda: check_p10_tdd_sequence(project_path)),
    ]

    for priority, check_fn in checks:
        if priority not in priorities:
            continue

        result = check_fn()
        results.append(result)

        # Stop on CRITICAL failure if requested
        if args.stop_on_fail and priority in ("P0", "P1") and result.get("passed") is False:
            break

    total_duration = round(time.monotonic() - start, 1)

    # Output
    if args.json_output:
        report = {
            "project": str(project_path),
            "build_system": bs["name"] if bs else None,
            "total_duration_s": total_duration,
            "results": results,
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.get("passed") is True),
                "failed": sum(1 for r in results if r.get("passed") is False),
                "skipped": sum(1 for r in results if r.get("passed") is None or r.get("skipped")),
            },
            "verdict": "PASS" if all(r.get("passed") is not False for r in results) else "FAIL",
        }
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(results, total_duration))

    # Exit code
    if any(r.get("passed") is False for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
