#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""
Stream Coding — Spec Conformance Checker
==========================================

Detects drift between specification documents and code by comparing
exported symbols, function signatures, API routes, and module structure
against what the spec describes.

This is a heuristic tool — it flags POTENTIAL divergence for human review.
It cannot prove conformance, only surface likely mismatches.

Usage:
    python spec_conformance.py <project_path>                           # Auto-detect
    python spec_conformance.py <project_path> --spec docs/spec.md       # Explicit spec
    python spec_conformance.py <project_path> --check exports           # Exports only
    python spec_conformance.py <project_path> --check routes            # Routes only
    python spec_conformance.py <project_path> --check files             # File presence only
    python spec_conformance.py <project_path> --check coverage          # Spec→task coverage
    python spec_conformance.py <project_path> --json                    # JSON output
    python spec_conformance.py --help

Check Types:
    all       — Run all conformance checks (default)
    exports   — Verify exported symbols mentioned in spec exist in code
    routes    — Verify API routes mentioned in spec exist in code
    files     — Verify files/modules referenced in spec exist on disk
    coverage  — Verify spec requirements (FR-###) are covered by tasks

Exit Codes:
    0 — No divergence detected
    1 — Divergence detected (potential drift)
    2 — Invalid arguments or no spec found

Output: JSON to stdout when --json is used, human-readable otherwise.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


# =============================================================================
#  CONFIGURATION
# =============================================================================

SKIP_DIRS = frozenset({
    "node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv",
    ".next", ".terraform", "vendor", "target", ".agents", ".agent",
    "coverage", ".nyc_output",
})

CODE_EXTENSIONS = frozenset({
    ".go", ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".java",
    ".kt", ".kts", ".swift", ".php", ".svelte",
})

SPEC_EXTENSIONS = frozenset({".md", ".mdx"})
SPEC_DIRS = ["docs", "spec", "specs", "documentation"]


# =============================================================================
#  SPEC DISCOVERY
# =============================================================================

def find_spec_files(project_path: Path, explicit_spec: Optional[str] = None) -> List[Path]:
    """Find specification documents in the project."""
    if explicit_spec:
        spec_path = project_path / explicit_spec
        if spec_path.exists():
            return [spec_path]
        return []

    specs: List[Path] = []

    # Check known spec directories
    for spec_dir in SPEC_DIRS:
        d = project_path / spec_dir
        if d.is_dir():
            for f in d.rglob("*.md"):
                if f.name.startswith("."):
                    continue
                specs.append(f)

    # Check root-level spec-like files
    spec_names = {"SPEC.md", "SPECIFICATION.md", "DESIGN.md", "ARCHITECTURE.md", "API.md"}
    for f in project_path.iterdir():
        if f.name in spec_names or f.name.upper() in spec_names:
            specs.append(f)

    return specs


def read_spec_content(spec_files: List[Path]) -> str:
    """Read and concatenate all spec file contents."""
    parts = []
    for f in spec_files:
        try:
            parts.append(f.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
    return "\n\n".join(parts)


# =============================================================================
#  EXTRACTION: What the spec says should exist
# =============================================================================

# Common PascalCase words that appear in spec prose but are NOT code symbols.
# This list is intentionally broad to reduce false positives.
SPEC_PROSE_EXCLUSIONS = frozenset({
    # English words
    "The", "This", "That", "When", "Where", "What", "How", "Why", "Which",
    "Each", "Every", "Some", "None", "True", "False", "Yes", "No", "Not",
    "All", "Any", "Both", "Other", "Same", "Such", "Only", "Also", "Even",
    "Before", "After", "Between", "During", "Until", "While", "Since",
    "Must", "Should", "Could", "Would", "Will", "Shall", "May", "Can",
    "Required", "Optional", "Default", "Custom", "Example", "Details",
    "Active", "Inactive", "Enabled", "Disabled", "Pending", "Completed",
    "Created", "Updated", "Deleted", "Modified", "Archived", "Cancelled",
    "Input", "Output", "Return", "Returns", "Param", "Parameter",
    "Summary", "Description", "Notes", "Status", "Action", "Result",
    "Primary", "Secondary", "Success", "Failure", "Warning", "Info",
    "Admin", "User", "Owner", "Manager", "Member", "Guest", "Visitor",
    "Table", "Column", "Row", "Field", "Value", "Key", "Index",
    "Name", "Title", "Label", "Text", "Message", "Content", "Data",
    "Start", "End", "Open", "Close", "Show", "Hide", "Toggle",
    "Light", "Dark", "Surface", "Background", "Foreground", "Accent",
    "Small", "Medium", "Large", "Full", "Empty", "Partial",
    "Morning", "Afternoon", "Evening", "Daily", "Weekly", "Monthly",
    "Mobile", "Desktop", "Tablet",
    # Tech acronyms / abbreviations
    "API", "URL", "HTTP", "JSON", "SQL", "HTML", "CSS", "SDK", "JWT",
    "REST", "CRUD", "UUID", "RBAC", "CORS", "CSRF", "SAML", "SSO",
    "OAuth", "OIDC", "SMTP", "IMAP", "DNS", "TLS", "SSL",
    "TODO", "FIXME", "NOTE", "IMPORTANT", "WARNING", "CAUTION", "TIP",
    "ERROR", "FAIL", "PASS", "SKIP", "OK", "N",
    # Common spec table headers
    "Type", "Endpoint", "Method", "Response", "Request", "Header",
    "Body", "Query", "Path", "Scope", "Permission", "Role",
    "Component", "Module", "Service", "Handler", "Middleware",
    "Route", "Page", "View", "Screen", "Layout", "Widget",
    "Test", "Mock", "Stub", "Fixture", "Setup", "Teardown",
    "Adapter", "Provider", "Factory", "Builder", "Strategy",
    "Red", "Green", "Blue", "Yellow", "Amber", "Orange", "Purple",
    "Alert", "Badge", "Card", "Chip", "Dialog", "Drawer", "Fab",
    "Grid", "List", "Menu", "Modal", "Panel", "Tab", "Tabs",
    "Toolbar", "Tooltip", "Snackbar", "Banner",
    # Technology names that appear in spec prose (L038)
    "Rego",
})


def extract_spec_exports(spec_content: str) -> Set[str]:
    """Extract function/type/class names mentioned in spec as expected exports."""
    exports: Set[str] = set()

    # Patterns that suggest a symbol is being specified
    patterns = [
        # func/function/def/class/type/interface/struct followed by name
        r"(?:func|function|def|class|type|interface|struct|enum)\s+([A-Z][a-zA-Z0-9_]*)",
        # Backtick-quoted identifiers in markdown (high confidence)
        r"`([A-Z][a-zA-Z0-9_]*(?:\.[A-Z][a-zA-Z0-9_]*)?)`",
        # Table cells — require backticks to avoid matching English words
        r"\|\s*`([A-Z][a-zA-Z0-9_]+)`\s*\|",
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, spec_content):
            name = match.group(1)
            if name in SPEC_PROSE_EXCLUSIONS:
                continue
            # Skip SCREAMING_CASE identifiers — env vars, not code symbols (L034)
            if re.match(r'^[A-Z][A-Z0-9_]+$', name):
                continue
            exports.add(name)

    return exports


# Regex to detect file extensions — these are file paths, not API routes (L1)
_FILE_EXT_RE = re.compile(r'\.\w{1,4}$')


def extract_spec_routes(spec_content: str) -> Set[str]:
    """Extract API routes mentioned in spec."""
    routes: Set[str] = set()

    # HTTP method + path patterns
    patterns = [
        r"(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(/[a-zA-Z0-9/_\-{}\.:]+)",
        r"`(?:GET|POST|PUT|PATCH|DELETE)\s+(/[a-zA-Z0-9/_\-{}\.:]+)`",
        r"(?:endpoint|route).*?(/[a-zA-Z0-9/_\-{}\.:]+)",
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, spec_content, re.IGNORECASE):
            route = match.group(1).rstrip(".:,")
            if len(route) <= 1:  # Skip bare "/"
                continue
            # L1: Skip file references (contain file extensions like .md, .go, .py)
            if _FILE_EXT_RE.search(route):
                continue
            # L1: Skip single-segment PascalCase (code snippets, not routes)
            if re.match(r'^/[A-Z][a-z]', route) and '/' not in route[1:]:
                continue
            routes.add(route)

    return routes


def extract_spec_files(spec_content: str, project_path: Path) -> Set[str]:
    """Extract file paths mentioned in spec."""
    files: Set[str] = set()

    # File path patterns in backticks or after keywords
    patterns = [
        r"`([a-zA-Z0-9_\-./]+\.[a-z]{1,7})`",  # `path/to/file.ext` (L034: {1,7} for .svelte/.graphql)
        r"(?:file|module|source).*?([a-zA-Z0-9_\-./]+\.[a-z]{1,7})",
    ]

    # Domain TLDs to exclude — not file references (L034)
    domain_tlds = frozenset({".com", ".org", ".io", ".dev", ".app", ".tech", ".net", ".co"})

    for pattern in patterns:
        for match in re.finditer(pattern, spec_content):
            fpath = match.group(1)
            # Basic sanity: must have at least one letter and a dot
            if not re.match(r"^[a-zA-Z].*\.[a-z]+$", fpath):
                continue
            # Skip domain names (L034)
            if any(fpath.endswith(tld) for tld in domain_tlds):
                continue
            # Skip bare filenames from other projects (no path separator,
            # doesn't exist in this project) (L034)
            if "/" not in fpath and not (project_path / fpath).exists():
                continue
            files.add(fpath)

    return files


# =============================================================================
#  EXTRACTION: Spec requirements and tasks for coverage checking
# =============================================================================

# Stopwords for keyword matching — high-frequency words that carry no signal.
# Validated by ablation test: 2x2 matrix, 8 FR fixtures, 5 known gaps.
# Bilingual EN/FR: specs may be written in either language.
COVERAGE_STOPWORDS = frozenset({
    # English
    'must', 'should', 'shall', 'system', 'users', 'user', 'support',
    'implement', 'with', 'the', 'and', 'for', 'all', 'via', 'from',
    'add', 'set', 'create', 'update', 'delete', 'handle', 'project',
    'configure', 'initialize', 'comprehensive', 'provide', 'ensure',
    'include', 'allow', 'enable', 'each', 'when', 'that', 'this',
    'have', 'been', 'will', 'also', 'based', 'using', 'into',
    # French
    'doit', 'doivent', 'devra', 'devront', 'avec', 'dans', 'pour',
    'tous', 'tout', 'toute', 'toutes', 'être', 'avoir', 'fait',
    'cette', 'sont', 'sera', 'seront', 'peut', 'peuvent', 'aussi',
    'lors', 'entre', 'depuis', 'selon', 'chaque', 'même', 'autre',
    'permettre', 'assurer', 'inclure', 'fournir', 'gérer', 'créer',
    'mettre', 'jour', 'suivant', 'suivante', 'données', 'système',
    'utilisateur', 'utilisateurs', 'projet', 'configurer',
})


def extract_requirements(spec_content: str) -> Dict[str, str]:
    """Extract FR-### / REQ-### requirements with their descriptions."""
    reqs: Dict[str, str] = {}
    pattern = r'[-*]\s*\*{0,2}((?:FR|REQ|NFR)-\d+)\*{0,2}\s*:?\s*(.+?)$'
    for m in re.finditer(pattern, spec_content, re.MULTILINE):
        reqs[m.group(1)] = m.group(2).strip()
    return reqs


def extract_task_descriptions(task_content: str) -> List[str]:
    """Extract task descriptions from a task.md / checklist file."""
    pattern = r'[-*]\s*\[[ x/]\]\s*(.+?)$'
    return [
        m.group(1).strip()
        for m in re.finditer(pattern, task_content, re.MULTILINE | re.IGNORECASE)
    ]


def find_task_files(project_path: Path) -> List[Path]:
    """Find task.md files in the project or Antigravity brain dir."""
    candidates = [
        project_path / "task.md",
        project_path / "docs" / "task.md",
        project_path / "TASK.md",
    ]
    # Also check Antigravity brain dirs (glob for any conversation)
    brain_base = Path.home() / ".gemini" / "antigravity" / "brain"
    if brain_base.is_dir():
        for conv_dir in brain_base.iterdir():
            task_file = conv_dir / "task.md"
            if task_file.exists():
                candidates.append(task_file)

    return [f for f in candidates if f.exists()]


# =============================================================================
#  EXTRACTION: What the code actually has
# =============================================================================

def extract_code_exports(project_path: Path) -> Set[str]:
    """Extract exported symbols from code files."""
    exports: Set[str] = set()

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in CODE_EXTENSIONS:
                continue

            filepath = Path(root) / fname
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            # Language-specific export patterns
            if ext == ".go":
                # Go: exported = starts with uppercase, including receiver methods (L034)
                # Matches both `func FuncName(...)` and `func (s *Server) MethodName(...)`
                for m in re.finditer(r"(?:func|type|var|const)\s+(?:\([^)]+\)\s+)?([A-Z][a-zA-Z0-9_]*)", content):
                    exports.add(m.group(1))
                # Also match exported vars/consts in block declarations: var (\n MyVar ... \n)
                # Matches lines starting with whitespace followed by a PascalCase word and a type or assignment
                for m in re.finditer(r"^\s+([A-Z][a-zA-Z0-9_]*)\s+(?:[a-zA-Z0-9_*\[\]\.]+|=[^=])", content, re.MULTILINE):
                    exports.add(m.group(1))
            elif ext in {".ts", ".tsx", ".js", ".jsx"}:
                # TypeScript/JavaScript: export keyword
                for m in re.finditer(r"export\s+(?:default\s+)?(?:function|class|const|let|var|type|interface|enum)\s+([a-zA-Z_][a-zA-Z0-9_]*)", content):
                    exports.add(m.group(1))
            elif ext == ".py":
                # Python: top-level functions and classes
                for m in re.finditer(r"^(?:def|class)\s+([a-zA-Z_][a-zA-Z0-9_]*)", content, re.MULTILINE):
                    exports.add(m.group(1))
            elif ext == ".rs":
                # Rust: pub items
                for m in re.finditer(r"pub\s+(?:fn|struct|enum|trait|type|const)\s+([a-zA-Z_][a-zA-Z0-9_]*)", content):
                    exports.add(m.group(1))
            elif ext == ".java":
                # Java: public classes and methods
                for m in re.finditer(r"public\s+(?:static\s+)?(?:class|interface|enum|[\w<>]+)\s+([A-Z][a-zA-Z0-9_]*)", content):
                    exports.add(m.group(1))

    return exports


def extract_code_routes(project_path: Path) -> Set[str]:
    """Extract API routes from code files.

    Handles sub-router prefixes (chi Route/Mount/Group, Express Router, etc.)
    by extracting group prefixes per file and generating prefix+route combinations.
    """
    routes: Set[str] = set()

    route_patterns = [
        # Express.js / Koa / Hono / NestJS (lowercase methods)
        r'\.(?:get|post|put|patch|delete|all|use)\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
        # Go: Gin (UPPERCASE methods)
        r'\.(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|Any)\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
        # Go: Chi / Echo / Fiber (Title case methods — leaf routes only)
        r'\.(?:Get|Post|Put|Patch|Delete|Head|Options)\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
        # Go: stdlib net/http
        r'(?:http|mux)\.(?:Handle|HandleFunc)\s*\(\s*["\x27](?:[A-Z]+\s+)?(/[^"\x27]*)["\x27]',
        # Go: switch r.URL.Path { case "/healthz": } — idiomatic stdlib routing (AP-LE-2)
        r'case\s+["\x27](/[^"\x27]+)["\x27]\s*:',
        # Python (Flask, FastAPI, Django)
        r'@(?:app|router|api)\.(?:get|post|put|patch|delete|route)\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
        # Ruby on Rails
        r"""(?:get|post|put|patch|delete)\s+['"](/[^'"]*)['"]\s*(?:,|=>|$)""",
        # PHP Laravel
        r"""Route::(?:get|post|put|patch|delete|any|match)\s*\(\s*['"](/[^'"]*)['"]\s*,""",
        # Generic path registration
        r'(?:route|path|endpoint)\s*[=:]\s*["\x27](/[a-zA-Z0-9/_\-{}\.:*]+)["\x27]',
    ]

    # Patterns for sub-router group prefixes (chi Route/Mount/Group, Express Router)
    group_prefix_patterns = [
        # Go chi: r.Route("/admin", func(r chi.Router) { ... })
        r'\.(?:Route|Mount|Group)\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
        # Express: app.use("/api/v1", router)
        r'\.use\s*\(\s*["\x27](/[^"\x27]*)["\x27]',
    ]

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            ext = Path(fname).suffix.lower()
            if ext not in CODE_EXTENSIONS:
                continue

            filepath = Path(root) / fname
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            # Extract leaf routes from this file
            file_routes: Set[str] = set()
            for pattern in route_patterns:
                for m in re.finditer(pattern, content):
                    file_routes.add(m.group(1))

            # Extract group prefixes from this file
            file_prefixes: Set[str] = set()
            for pattern in group_prefix_patterns:
                for m in re.finditer(pattern, content):
                    prefix = m.group(1).rstrip("/")
                    if prefix and prefix != "/":
                        file_prefixes.add(prefix)

            # Add leaf routes as-is
            routes.update(file_routes)

            # Also add prefixed variants (prefix + route) for each combination
            # This handles chi's r.Route("/admin", func(r chi.Router) {
            #   r.Get("/dashboard",...) }) -> generates /admin/dashboard
            for prefix in file_prefixes:
                for route in file_routes:
                    combined = prefix + route
                    routes.add(combined)

    return routes


# =============================================================================
#  CONFORMANCE CHECKS
# =============================================================================

def check_exports(spec_exports: Set[str], code_exports: Set[str]) -> Dict[str, Any]:
    """Check if exports mentioned in spec exist in code."""
    missing = spec_exports - code_exports
    extra = code_exports - spec_exports

    # L4: Resolve dotted names — Type.Method is satisfied if both Type and Method
    # exist as separate code exports (spec says AuditWriter.WriteAsync, code has both)
    resolved = set()
    for sym in missing:
        if '.' in sym:
            parts = sym.split('.')
            if all(p in code_exports for p in parts):
                resolved.add(sym)
    missing -= resolved

    # Filter: only report missing spec exports (extra exports are OK — code can have more)
    findings = [{"symbol": s, "status": "missing_in_code"} for s in sorted(missing)]

    return {
        "check": "exports",
        "spec_count": len(spec_exports),
        "code_count": len(code_exports),
        "missing_in_code": len(missing),
        "divergence": len(missing) > 0,
        "findings": findings[:30],
    }


def check_routes(spec_routes: Set[str], code_routes: Set[str]) -> Dict[str, Any]:
    """Check if routes mentioned in spec exist in code."""
    # Normalize routes for comparison:
    # - Strip trailing slashes, lowercase
    # - Normalize param styles: :id → {id}, <id> → {id} (cross-framework compat)
    # - L3: Collapse all param names to canonical {_} placeholder
    def normalize(r: str) -> str:
        r = r.rstrip("/").lower()
        # Express/Rails :param → {param}
        r = re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", r"{\1}", r)
        # Flask <param> → {param}
        r = re.sub(r"<([a-zA-Z_][a-zA-Z0-9_]*)>", r"{\1}", r)
        # L3: Normalize param names — {id}, {agent_id}, {agentId} all → {_}
        r = re.sub(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}", "{_}", r)
        return r

    spec_norm = {normalize(r): r for r in spec_routes}
    code_norm = {normalize(r): r for r in code_routes}

    missing = set(spec_norm.keys()) - set(code_norm.keys())

    # L2: Suffix match — shorthand spec routes like /agents satisfied by /api/v1/agents
    code_norm_keys = set(code_norm.keys())
    still_missing = set()
    for spec_r in missing:
        if any(code_r.endswith(spec_r) for code_r in code_norm_keys):
            continue  # Satisfied by a prefixed code route
        still_missing.add(spec_r)
    missing = still_missing

    findings = [{"route": spec_norm[r], "status": "missing_in_code"} for r in sorted(missing)]

    return {
        "check": "routes",
        "spec_count": len(spec_routes),
        "code_count": len(code_routes),
        "missing_in_code": len(missing),
        "divergence": len(missing) > 0,
        "findings": findings[:50],  # L034: raised from 20 to prevent silent data loss
    }


def check_files(spec_files: Set[str], project_path: Path) -> Dict[str, Any]:
    """Check if files mentioned in spec exist on disk.

    L034 fix #4: If exact path fails, fall back to basename search in the
    project tree. Spec refs like 'google/directory.go' should match
    'internal/google/directory.go'.
    """
    findings = []
    for f in sorted(spec_files):
        exists = (project_path / f).exists()
        if not exists:
            # L034: Recursive fallback — search by basename in project tree
            basename = Path(f).name
            found_anywhere = False
            for root, dirs, fnames in os.walk(project_path):
                dirs[:] = [d for d in dirs if d not in {
                    ".git", "node_modules", "vendor", "__pycache__",
                    ".next", "dist", "build", ".svelte-kit",
                }]
                if basename in fnames:
                    found_anywhere = True
                    break
            if not found_anywhere:
                findings.append({"file": f, "status": "missing"})

    return {
        "check": "files",
        "spec_count": len(spec_files),
        "missing": len(findings),
        "divergence": len(findings) > 0,
        "findings": findings[:30],  # L034: raised from 20 to 30
    }


def check_coverage(requirements: Dict[str, str],
                   task_descriptions: List[str]) -> Dict[str, Any]:
    """Check if spec requirements (FR-###) are covered by task items.

    Uses keyword overlap heuristic: extract 4+ char words from each
    requirement, match against task descriptions. 2+ keyword overlap = match.
    1 keyword = weak match (reported as 'weak' but counted as covered).

    Validated by ablation test: Candidate A, 5/5 true positives, 1 FP.
    """
    if not requirements:
        return {
            "check": "coverage",
            "status": "N/A",
            "note": "No FR-### / REQ-### requirements found in spec",
            "divergence": False,
        }
    if not task_descriptions:
        return {
            "check": "coverage",
            "status": "N/A",
            "note": "No task items found (no task.md with checkboxes)",
            "divergence": False,
        }

    uncovered = []
    weak_matches = []
    covered = []

    for req_id, req_desc in sorted(requirements.items()):
        # Extract keywords: 4+ char words, lowercased, stopwords removed
        keywords = set(re.findall(r'\b[a-z]{4,}\b', req_desc.lower()))
        keywords -= COVERAGE_STOPWORDS

        if not keywords:
            # Requirement has no matchable keywords — skip
            covered.append(req_id)
            continue

        best_overlap = 0
        best_task = ""
        for t in task_descriptions:
            t_words = set(re.findall(r'\b[a-z]{4,}\b', t.lower()))
            t_words -= COVERAGE_STOPWORDS
            overlap = keywords & t_words
            if len(overlap) > best_overlap:
                best_overlap = len(overlap)
                best_task = t

        if best_overlap >= 2:
            covered.append(req_id)
        elif best_overlap == 1:
            # Weak match — count as covered but flag for review
            covered.append(req_id)
            weak_matches.append({
                "requirement": req_id,
                "description": req_desc[:100],
                "best_task": best_task[:80],
                "overlap": best_overlap,
                "keywords": sorted(keywords)[:5],
            })
        else:
            uncovered.append({
                "requirement": req_id,
                "description": req_desc[:100],
                "keywords": sorted(keywords)[:5],
            })

    total = len(requirements)
    covered_count = len(covered)
    coverage_pct = (covered_count / total * 100) if total > 0 else 100

    # Status thresholds: PASS ≥100%, PARTIAL ≥50%, FAIL <50%
    if coverage_pct >= 100:
        status = "PASS"
    elif coverage_pct >= 50:
        status = "PARTIAL"
    else:
        status = "FAIL"

    return {
        "check": "coverage",
        "total_requirements": total,
        "covered": covered_count,
        "uncovered_count": len(uncovered),
        "weak_match_count": len(weak_matches),
        "coverage_pct": f"{coverage_pct:.0f}%",
        "status": status,
        "divergence": len(uncovered) > 0,
        "uncovered": uncovered[:20],
        "weak_matches": weak_matches[:10],
    }


# =============================================================================
#  MAIN
# =============================================================================

def run_conformance(project_path: Path, spec_path: Optional[str] = None,
                    check_type: str = "all") -> Dict[str, Any]:
    """Run spec conformance checks."""
    # Find specs
    spec_files = find_spec_files(project_path, spec_path)
    if not spec_files:
        return {
            "project": str(project_path),
            "status": "NO_SPEC",
            "message": "No specification files found. Checked: docs/, spec/, SPEC.md, DESIGN.md, etc.",
            "checks": {},
        }

    spec_content = read_spec_content(spec_files)
    if len(spec_content.strip()) < 100:
        return {
            "project": str(project_path),
            "status": "EMPTY_SPEC",
            "message": "Specification files found but contain insufficient content",
            "spec_files": [str(f.relative_to(project_path)) for f in spec_files],
            "checks": {},
        }

    report: Dict[str, Any] = {
        "project": str(project_path),
        "spec_files": [str(f.relative_to(project_path)) for f in spec_files],
        "checks": {},
        "divergence_detected": False,
    }

    # Run requested checks
    if check_type in ("all", "exports"):
        spec_exports = extract_spec_exports(spec_content)
        code_exports = extract_code_exports(project_path)
        result = check_exports(spec_exports, code_exports)
        report["checks"]["exports"] = result
        if result["divergence"]:
            report["divergence_detected"] = True

    if check_type in ("all", "routes"):
        spec_routes = extract_spec_routes(spec_content)
        code_routes = extract_code_routes(project_path)
        result = check_routes(spec_routes, code_routes)
        report["checks"]["routes"] = result
        if result["divergence"]:
            report["divergence_detected"] = True

    if check_type in ("all", "files"):
        spec_files_refs = extract_spec_files(spec_content, project_path)
        result = check_files(spec_files_refs, project_path)
        report["checks"]["files"] = result
        if result["divergence"]:
            report["divergence_detected"] = True

    if check_type in ("all", "coverage"):
        requirements = extract_requirements(spec_content)
        if requirements:
            # Find task files
            task_files = find_task_files(project_path)
            task_content = ""
            task_sources = []
            for tf in task_files:
                try:
                    task_content += "\n" + tf.read_text(encoding="utf-8", errors="ignore")
                    task_sources.append(str(tf))
                except OSError:
                    continue

            task_descriptions = extract_task_descriptions(task_content)
            result = check_coverage(requirements, task_descriptions)
            result["task_sources"] = task_sources
            report["checks"]["coverage"] = result
            if result["divergence"]:
                report["divergence_detected"] = True

    report["status"] = "DIVERGENCE" if report["divergence_detected"] else "CONFORMS"

    return report


def format_human(report: Dict[str, Any]) -> str:
    """Format report as human-readable text."""
    lines = [
        "",
        "=" * 60,
        "SPEC CONFORMANCE REPORT".center(60),
        "=" * 60,
        "",
        f"Project: {report['project']}",
        f"Status:  {report['status']}",
    ]

    if "spec_files" in report:
        lines.append(f"Specs:   {', '.join(report['spec_files'])}")

    if "message" in report:
        lines.append(f"Note:    {report['message']}")

    lines.append("")

    for check_name, check_result in report.get("checks", {}).items():
        diverges = check_result.get("divergence", False)
        icon = "❌" if diverges else "✅"
        lines.append(f"{icon} {check_name.upper()}")

        if check_name == "exports":
            lines.append(f"    Spec mentions: {check_result['spec_count']} symbols")
            lines.append(f"    Code exports:  {check_result['code_count']} symbols")
            lines.append(f"    Missing:       {check_result['missing_in_code']}")
        elif check_name == "routes":
            lines.append(f"    Spec routes:   {check_result['spec_count']}")
            lines.append(f"    Code routes:   {check_result['code_count']}")
            lines.append(f"    Missing:       {check_result['missing_in_code']}")
        elif check_name == "files":
            lines.append(f"    Spec refs:     {check_result['spec_count']}")
            lines.append(f"    Missing:       {check_result['missing']}")

        for finding in check_result.get("findings", [])[:10]:
            if "symbol" in finding:
                lines.append(f"    ⚠️  {finding['symbol']} — {finding['status']}")
            elif "route" in finding:
                lines.append(f"    ⚠️  {finding['route']} — {finding['status']}")
            elif "file" in finding:
                lines.append(f"    ⚠️  {finding['file']} — {finding['status']}")

        lines.append("")

    # Coverage check has its own output format
    coverage = report.get("checks", {}).get("coverage", {})
    if coverage:
        cov_status = coverage.get("status", "N/A")
        icon = "✅" if cov_status == "PASS" else ("⚠️" if cov_status == "PARTIAL" else "❌")
        lines.append(f"{icon} COVERAGE (spec→task)")

        if cov_status == "N/A":
            lines.append(f"    {coverage.get('note', 'No data')}")
        else:
            lines.append(f"    Requirements: {coverage.get('total_requirements', 0)}")
            lines.append(f"    Covered:      {coverage.get('covered', 0)}")
            lines.append(f"    Uncovered:    {coverage.get('uncovered_count', 0)}")
            lines.append(f"    Weak matches: {coverage.get('weak_match_count', 0)}")
            lines.append(f"    Coverage:     {coverage.get('coverage_pct', '?')}")

            if coverage.get("task_sources"):
                lines.append(f"    Task sources: {', '.join(coverage['task_sources'])}")

            for u in coverage.get("uncovered", [])[:10]:
                lines.append(f"    ❌ {u['requirement']}: {u['description'][:60]}")
                lines.append(f"       keywords: {u.get('keywords', [])}")

            for w in coverage.get("weak_matches", [])[:5]:
                lines.append(f"    ⚠️  {w['requirement']}: weak match → {w['best_task'][:50]}")

        lines.append("")

    lines.extend(["=" * 60, ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stream Coding — Spec Conformance Checker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Check types:
  all       Run all conformance checks (default)
  exports   Verify exported symbols from spec exist in code
  routes    Verify API routes from spec exist in code
  files     Verify files referenced in spec exist on disk

Examples:
  python spec_conformance.py .                              # Auto-detect specs
  python spec_conformance.py . --spec docs/api-spec.md      # Explicit spec
  python spec_conformance.py . --check routes --json        # Routes only, JSON
""",
    )
    parser.add_argument("project", help="Project path to validate")
    parser.add_argument("--spec", default=None, help="Explicit path to spec file (relative to project)")
    parser.add_argument(
        "--check",
        choices=["all", "exports", "routes", "files", "coverage"],
        default="all",
        help="Type of conformance check (default: all)",
    )
    parser.add_argument("--json", action="store_true", dest="json_output", help="Output as JSON")

    args = parser.parse_args()

    project_path = Path(args.project).resolve()
    if not project_path.is_dir():
        msg = f"Error: Not a directory: {project_path}"
        if args.json_output:
            print(json.dumps({"error": msg}))
        else:
            print(msg, file=sys.stderr)
        return 2

    report = run_conformance(project_path, args.spec, args.check)

    if args.json_output:
        print(json.dumps(report, indent=2))
    else:
        print(format_human(report))

    # Exit code
    if report["status"] == "DIVERGENCE":
        return 1
    if report["status"] in ("NO_SPEC", "EMPTY_SPEC"):
        return 0  # Not a failure — just nothing to check
    return 0


if __name__ == "__main__":
    sys.exit(main())
