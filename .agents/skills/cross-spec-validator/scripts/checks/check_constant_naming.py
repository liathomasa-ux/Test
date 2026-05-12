#!/usr/bin/env python3
"""
Check 2 — Constant Naming Consistency

Detects constants referenced in code that are never declared, and naming
variants that suggest typos (Levenshtein similarity > 0.7).
"""

import re
import os
from collections import defaultdict


def _levenshtein_ratio(s1: str, s2: str) -> float:
    """Compute Levenshtein similarity ratio between two strings."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0

    # Simple Levenshtein distance
    matrix = [[0] * (len2 + 1) for _ in range(len1 + 1)]
    for i in range(len1 + 1):
        matrix[i][0] = i
    for j in range(len2 + 1):
        matrix[0][j] = j

    for i in range(1, len1 + 1):
        for j in range(1, len2 + 1):
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            matrix[i][j] = min(
                matrix[i - 1][j] + 1,
                matrix[i][j - 1] + 1,
                matrix[i - 1][j - 1] + cost,
            )

    distance = matrix[len1][len2]
    max_len = max(len1, len2)
    return 1.0 - (distance / max_len)


def _extract_code_blocks(content: str) -> list[str]:
    """Extract fenced code block contents."""
    return [m.group(1) for m in re.finditer(r'```[^\n]*\n(.*?)```', content, re.DOTALL)]


def _extract_table_constants(content: str) -> dict[str, str]:
    """Extract constant names from markdown tables.

    Returns: {CONSTANT_NAME: spec_section_context}
    """
    constants = {}
    lines = content.split('\n')
    current_section = ""

    for i, line in enumerate(lines):
        # Track section headings
        heading_match = re.match(r'^(#{1,4})\s+(.+)$', line)
        if heading_match:
            current_section = heading_match.group(2).strip()
            continue

        # Look for table rows containing ALL_CAPS identifiers
        if line.strip().startswith('|'):
            cells = [c.strip().strip('`') for c in line.split('|')]
            for cell in cells:
                # Match ALL_CAPS identifiers in table cells
                for m in re.finditer(r'\b([A-Z][A-Z_0-9]{2,})\b', cell):
                    name = m.group(1)
                    if not _is_noise_constant(name):
                        constants[name] = current_section

    return constants


# ---- False positive filters ----

# Prefixes of engine/framework built-in constants (not project constants)
_ENGINE_PREFIXES = (
    # Godot
    "KEY_", "ERR_", "EASE_", "PROPERTY_HINT_", "PROPERTY_USAGE_",
    "METHOD_FLAG_", "TYPE_", "MOUSE_BUTTON_", "JOY_BUTTON_", "JOY_AXIS_",
    "HORIZONTAL_ALIGNMENT_", "VERTICAL_ALIGNMENT_",
    "INLINE_ALIGNMENT_", "CORNER_", "SIDE_",
    # C/C++
    "GL_", "VK_", "WM_", "DXGI_", "D3D",
    # Python
    "PY_", "METH_",
    # Java
    "GL_", "SQL_", "HTTP_",
)

# Common enum member names (PascalCase or UPPER without underscores)
# These are NOT project constants, they're enum values
_ENUM_MEMBERS = {
    "KEYBOARD", "PLAYSTATION", "XBOX", "GENERIC_GAMEPAD", "GENERIC",
    "MOBILE", "DESKTOP", "TABLET",
    "NORTH", "SOUTH", "EAST", "WEST",
    "LEFT", "RIGHT", "CENTER",
    "ACTIVE", "INACTIVE", "PENDING", "COMPLETED", "CANCELLED",
    "IDLE", "RUNNING", "STOPPED", "PAUSED",
    "LIGHT", "MEDIUM", "HEAVY",
    "COMMON", "UNCOMMON", "RARE", "LEGENDARY", "EPIC",
}

_SKIP_CONSTANTS = {
    # Language keywords
    "TRUE", "FALSE", "NULL", "NONE", "AND", "NOT", "OR",
    "IF", "ELSE", "FOR", "WHILE", "INT", "FLOAT", "BOOL",
    "STRING", "VOID", "RETURN", "CLASS", "ENUM", "STRUCT",
    "CONST", "VAR", "LET", "FUNC", "DEF", "PUB", "FN",
    "SELF", "THIS", "SUPER", "NEW", "TYPE", "EXPORT",
    "IMPORT", "FROM", "STATIC", "FINAL", "ABSTRACT",
    "PASS", "FAIL", "ERR", "GET", "SET",
    "TODO", "FIXME", "NOTE", "XXX", "HACK", "TBD",
    # Common short identifiers
    "ALL", "ANY", "KEY", "END", "RUN", "ADD", "HAS",
    "PUT", "POP", "USE", "TRY", "MAP", "LOG",
    # Godot/game engine common
    "READY", "PROCESS", "ENTER", "EXIT", "BODY",
    "AREA", "SIGNAL", "NODE", "SCENE",
    # Common format/protocol words
    "UTF", "RGB", "HSL", "HSV", "API", "TCP", "UDP",
    "HTTP", "HTTPS", "HTML", "CSS", "DOM", "URL",
    "JSON", "XML", "YAML", "SQL", "CLI", "GUI",
    # Controller/input identifiers
    "ABXY", "DPAD", "WASD",
    # Logging/markup
    "WARN", "INFO", "DEBUG", "TRACE",
    # Table header noise
    "CONSTANT", "NAME", "VALUE", "DEFAULT",
    "DESCRIPTION", "STATUS", "REQUIRED",
}


def _is_noise_constant(name: str) -> bool:
    """Return True if name is a known false positive, not a real project constant."""
    # Direct skip list
    if name in _SKIP_CONSTANTS:
        return True
    # Enum members
    if name in _ENUM_MEMBERS:
        return True
    # Short single-word ALL_CAPS without underscore (≤7 chars) → English word
    if '_' not in name and len(name) <= 7:
        return True
    # Very short (≤2 chars)
    if len(name) <= 2:
        return True
    # Engine built-in prefixes
    for prefix in _ENGINE_PREFIXES:
        if name.startswith(prefix):
            return True
    return False


def _is_bracketed_marker(name: str, block: str) -> bool:
    """Check if the ALL_CAPS name appears inside [BRACKETS] in the source text.

    Catches file tree markers: [SPECIFIED], [MODIFIED], [TO CREATE], [ENHANCED], etc.
    """
    # Search for [NAME] or [NAME ...] pattern in the block
    patterns = [
        rf'\[{re.escape(name)}\]',
        rf'\[{re.escape(name)}\s',
    ]
    for pattern in patterns:
        if re.search(pattern, block):
            return True
    return False


def _is_i18n_key(name: str, block: str) -> bool:
    """Check if the ALL_CAPS name is used as an i18n translation key.

    Catches: tr("MEMORY_CORE_ONE"), tr(key), where key is UPPER_SNAKE.
    Also catches i18n key naming convention: PREFIX_SUFFIX where prefix is a
    known i18n domain (UI_, MENU_, EXPLOIT_, ENEMY_, ITEM_, PICKUP_, PROMPT_).
    """
    i18n_patterns = [
        rf'tr\(\s*"[^"]*{re.escape(name)}[^"]*"\s*\)',  # tr("...NAME...")
        rf'tr\(\s*{re.escape(name)}\s*\)',                # tr(NAME)
    ]
    for pattern in i18n_patterns:
        if re.search(pattern, block):
            return True

    # i18n key naming convention: known prefix domains
    i18n_prefixes = (
        "UI_", "MENU_", "EXPLOIT_", "ENEMY_", "ITEM_", "PICKUP_",
        "PROMPT_", "DIALOG_", "MEMORY_", "ACHIEVEMENT_", "TOOLTIP_",
        "LABEL_", "BUTTON_", "TITLE_", "MSG_", "ERR_MSG_", "HINT_",
    )
    for prefix in i18n_prefixes:
        if name.startswith(prefix):
            return True

    return False


def _is_comment_only(name: str, block: str) -> bool:
    """Check if an ALL_CAPS name ONLY appears on comment lines in this code block.

    A reference on a non-comment line is a real constant usage.
    Handles:
    - Full-line comments: # comment, // comment, /* comment
    - Inline comments: code  # CRITICAL note  (name appears after #)
    - Spec annotation markers: ⚠️, ❌, ✅
    - Tree diagram lines: │ ├── description
    """
    for line in block.split('\n'):
        if name not in line:
            continue
        stripped = line.strip()

        # Full-line comments
        is_full_comment = (
            stripped.startswith('#') or
            stripped.startswith('//') or
            stripped.startswith('/*') or
            stripped.startswith('*') or
            stripped.startswith('⚠️') or
            stripped.startswith('❌') or
            stripped.startswith('✅')
        )
        if is_full_comment:
            continue  # This occurrence is in a comment, check next

        # Inline comment: name appears after # or // in the line
        comment_markers = ['#', '//']
        in_inline_comment = False
        for marker in comment_markers:
            marker_pos = line.find(marker)
            name_pos = line.find(name)
            if marker_pos >= 0 and name_pos > marker_pos:
                in_inline_comment = True
                break
        if in_inline_comment:
            continue  # This occurrence is in an inline comment

        # Tree diagram lines (│, ├, └, ─) — these are documentation, not code
        if re.match(r'^[\s│├└─┤┬┼]+', stripped):
            continue

        # Found on a non-comment, non-diagram line → real reference
        return False
    return True  # Only found in comments/diagrams


def run(spec_contents: dict, config: dict, master_spec: str) -> dict:
    """Run constant naming consistency check."""
    constant_ref_pattern = config.get("patterns", {}).get(
        "constant_ref", r'\b[A-Z][A-Z_0-9]{2,}\b'
    )
    constant_decl_pattern = config.get("patterns", {}).get(
        "constant_decl", r'(?:const|final|static\s+final|#define|let|var)\s+([A-Z][A-Z_0-9]{2,})\s*[=:]'
    )

    # Find canonical constants source
    canonical_path = config.get("canonical", {}).get("constants", "")

    # Collect all declarations (canonical source + all specs)
    all_declarations = {}

    for sp, content in spec_contents.items():
        spec_name = os.path.basename(sp)
        is_canonical = (
            (canonical_path and (canonical_path in sp or
             os.path.basename(sp) == os.path.basename(canonical_path))) or
            (not canonical_path and master_spec and sp == master_spec)
        )

        # From tables
        table_consts = _extract_table_constants(content)
        for name, section in table_consts.items():
            if name not in all_declarations or is_canonical:
                all_declarations[name] = {
                    "source": spec_name,
                    "context": section,
                    "canonical": is_canonical,
                }

        # From code blocks (declarations)
        for block in _extract_code_blocks(content):
            for m in re.finditer(constant_decl_pattern, block):
                name = m.group(1)
                if name not in all_declarations or is_canonical:
                    all_declarations[name] = {
                        "source": spec_name,
                        "context": "code declaration",
                        "canonical": is_canonical,
                    }

    # Collect all references from code blocks
    all_references = defaultdict(set)

    for sp, content in spec_contents.items():
        spec_name = os.path.basename(sp)
        for block in _extract_code_blocks(content):
            for m in re.finditer(constant_ref_pattern, block):
                name = m.group(0)
                # Skip known noise
                if _is_noise_constant(name):
                    continue
                # Skip bracketed markers [SPECIFIED], [MODIFIED] etc.
                if _is_bracketed_marker(name, block):
                    continue
                # Skip i18n translation keys
                if _is_i18n_key(name, block):
                    continue
                # Skip ALL_CAPS words that ONLY appear on comment lines in this block
                if _is_comment_only(name, block):
                    continue
                # Skip template variables {{NAME}}
                if re.search(rf'\{{\{{{re.escape(name)}\}}\}}', block):
                    continue
                all_references[name].add(spec_name)

    if not all_references:
        return {
            "status": "PASS",
            "issue_count": 0,
            "issues": [],
            "details": "No constant references found in code blocks.",
        }

    issues = []
    declared_names = set(all_declarations.keys())

    for ref_name, used_in_specs in sorted(all_references.items()):
        if ref_name in declared_names:
            continue

        # Check for near-matches (potential typos)
        best_match = None
        best_ratio = 0.0
        for decl_name in declared_names:
            ratio = _levenshtein_ratio(ref_name, decl_name)
            if ratio > best_ratio:
                best_ratio = ratio
                best_match = decl_name

        if best_match and best_ratio > 0.7:
            issues.append({
                "summary": f"Possible typo: `{ref_name}` used but `{best_match}` declared (similarity: {best_ratio:.0%}).",
                "constant_name": ref_name,
                "similar_to": best_match,
                "similarity": round(best_ratio, 2),
                "locations": sorted(used_in_specs),
                "declared_in": all_declarations[best_match]["source"],
                "severity": "WARN",
                "suggested_fix": f"Rename `{ref_name}` to `{best_match}` or declare `{ref_name}` explicitly.",
            })
        else:
            issues.append({
                "summary": f"Undeclared constant `{ref_name}` used in {len(used_in_specs)} spec(s).",
                "constant_name": ref_name,
                "locations": sorted(used_in_specs),
                "severity": "FAIL",
                "suggested_fix": f"Declare `{ref_name}` in the canonical constants source or remove the reference.",
            })

    has_fails = any(i["severity"] == "FAIL" for i in issues)
    has_warns = any(i["severity"] == "WARN" for i in issues)

    if has_fails:
        status = "FAIL"
    elif has_warns:
        status = "WARN"
    else:
        status = "PASS"

    return {
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
        "details": (f"Checked {len(all_references)} constant references against "
                    f"{len(all_declarations)} declarations across {len(spec_contents)} specs."),
    }
