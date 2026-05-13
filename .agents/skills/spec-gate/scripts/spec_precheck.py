#!/usr/bin/env python3
"""
spec_precheck — Deterministic structural verification for /spec-gate.

Runs BEFORE the LLM scoring pass to provide a reproducible baseline.
The JSON output feeds into the LLM's Spec Gate evaluation.

Checks (no LLM judgment required):
- Document type labels present
- Assumptions table exists with minimum row count (L005)
- Anti-pattern table exists with minimum row count
- Test case tables exist with IDs (TC-xxx, IT-xxx, UT-xxx)
- Error handling matrix exists with required column groups
- Deep links format (path + anchor)
- Pipeline seam coverage: multi-step pipelines have integration tests
- DDL parity: spec field mapping columns match migration SQL
- Cross-file value extraction for consistency check
- Design token extraction with semantic matching (hex colors, CSS variables)
- Schema field extraction for interface contract checking
- Consumer-provider function reference matching
- Stream Coding convention detection signal

Usage:
    python spec_precheck.py file1.md file2.md ...
    python spec_precheck.py --dir ./docs/specs/
    python spec_precheck.py --dir ./docs/specs/ --migrations ./migrations/

Output: JSON pre-report for LLM consumption.

Adapted from specverify by Francesco Marinoni Moretto (MIT License)
https://github.com/frmoretto/specverify
"""

import sys
import re
import json
import os
from pathlib import Path
from collections import defaultdict


def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def check_document_type(content, filename):
    """Check if document declares its type (Strategic/Implementation/Reference)."""
    patterns = [
        r'(?i)document\s*type\s*:\s*(strategic|implementation|reference)',
        r'(?i)\((?:strategic|implementation|reference)\)\s*$',
        r'(?i)##\s*document\s*type\s*:\s*(strategic|implementation|reference)',
        r'(?i)>\s*\*{0,2}type:?\*{0,2}\s*(strategic|implementation|reference)',
    ]
    for p in patterns:
        m = re.search(p, content, re.MULTILINE)
        if m:
            return {"status": "PASS", "type": m.group(1) if m.lastindex else "found"}
    return {"status": "FAIL",
            "message": f"No document type label in {filename}",
            "fix_hint": "Add a line near the top: '> Document Type: Implementation' (or Strategic/Reference)."}


def check_assumptions_table(content, filename):
    """Check for assumptions table with minimum 3 risk-rated entries (L005).

    Every implementation spec must include an '## Assumptions' section with
    a markdown table containing at least 3 rows. Each cross-system data
    mapping (email, ID, username) is an assumption until verified.
    """
    as_match = re.search(r'(?i)#+\s*\d*\.?\s*assumptions?\b', content)
    if not as_match:
        return {"status": "FAIL",
                "message": f"No assumptions section in {filename}",
                "count": 0,
                "fix_hint": "Add an '## Assumptions' section with a risk-rated table (minimum 3 rows). "
                            "Format: | # | Assumption | Risk | Validation |"}

    section_start = as_match.end()
    next_heading = re.search(r'\n#+\s', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    section = content[section_start:section_end]

    rows = [l for l in section.split('\n')
            if l.strip().startswith('|') and not re.match(r'^\s*\|[\s\-:|]+\|', l)]
    data_rows = max(0, len(rows) - 1)

    if data_rows >= 3:
        return {"status": "PASS", "count": data_rows}
    elif data_rows > 0:
        return {"status": "PARTIAL", "count": data_rows,
                "message": f"Only {data_rows}/3 minimum assumptions in {filename}",
                "fix_hint": f"Add {3 - data_rows} more assumption rows to reach the 3-entry minimum."}
    else:
        return {"status": "FAIL", "count": 0,
                "message": f"Assumptions section exists but no table rows in {filename}",
                "fix_hint": "Add a markdown table with columns: # | Assumption | Risk | Validation."}


def check_antipatterns(content, filename):
    """Check for anti-patterns table with minimum 5 entries."""
    ap_match = re.search(r'(?i)#+\s*\d*\.?\s*anti.?patterns?', content)
    if not ap_match:
        return {"status": "FAIL",
                "message": f"No anti-patterns section in {filename}",
                "count": 0,
                "fix_hint": "Add an '## Anti-patterns' section with a table (minimum 5 rows)."}

    section_start = ap_match.end()
    next_heading = re.search(r'\n#+\s', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    section = content[section_start:section_end]

    rows = [l for l in section.split('\n')
            if l.strip().startswith('|') and not re.match(r'^\s*\|[\s\-:|]+\|', l)]
    data_rows = max(0, len(rows) - 1)

    if data_rows >= 5:
        return {"status": "PASS", "count": data_rows}
    elif data_rows > 0:
        return {"status": "PARTIAL", "count": data_rows,
                "message": f"Only {data_rows}/5 minimum anti-patterns in {filename}",
                "fix_hint": f"Add {5 - data_rows} more anti-pattern rows to reach the 5-entry minimum."}
    else:
        return {"status": "FAIL", "count": 0,
                "message": f"Anti-patterns section exists but no table rows in {filename}",
                "fix_hint": "Add a markdown table with columns like: # | Anti-Pattern | Violation | Correct Behavior."}


def check_test_cases(content, filename):
    """Check for test case tables with TC-xxx or IT-xxx or UT-xxx IDs."""
    tc_ids = re.findall(r'(?:TC|IT|UT)-\d{3}', content)
    unit_tests = [t for t in tc_ids if t.startswith(('TC-', 'UT-'))]
    integration_tests = [t for t in tc_ids if t.startswith('IT-')]

    if not tc_ids:
        # Near-miss detection: check for non-standard ID formats
        near_miss_patterns = [
            r'(?:TC|IT|UT)-[A-Z]+-\d{1,4}',   # TC-PIPE-01, IT-SYS-001
            r'(?:TC|IT|UT)-\d{1,2}(?!\d)',       # TC-1, IT-01 (not enough digits)
        ]
        near_miss_ids = []
        for pattern in near_miss_patterns:
            near_miss_ids.extend(re.findall(pattern, content))

        if near_miss_ids:
            examples = ", ".join(sorted(set(near_miss_ids))[:5])
            return {"status": "NEAR_MISS", "unit": 0, "integration": 0,
                    "near_miss_ids": sorted(set(near_miss_ids)),
                    "message": f"Found {len(set(near_miss_ids))} test case ID(s) in non-standard format ({examples}) in {filename}. Expected: TC-001, IT-001, UT-001.",
                    "fix_hint": "Rename IDs to standard format: TC-001 (unit), IT-001 (integration), UT-001 (unit). Use 3-digit zero-padded numbers."}

        return {"status": "FAIL", "unit": 0, "integration": 0,
                "message": f"No test case IDs (TC-xxx/IT-xxx/UT-xxx) in {filename}",
                "fix_hint": "Add a test case table with IDs: TC-001..TC-005 (unit, min 5) and IT-001..IT-003 (integration, min 3)."}

    issues = []
    if len(unit_tests) < 5:
        issues.append(f"Only {len(unit_tests)}/5 minimum unit tests (TC-xxx/UT-xxx)")
    if len(integration_tests) < 3:
        issues.append(f"Only {len(integration_tests)}/3 minimum integration tests (IT-xxx)")

    status = "PASS" if not issues else "PARTIAL"
    result = {"status": status, "unit": len(unit_tests), "integration": len(integration_tests)}
    if issues:
        result["message"] = "; ".join(issues)
        hints = []
        if len(unit_tests) < 5:
            hints.append(f"Add {5 - len(unit_tests)} more TC-xxx or UT-xxx IDs")
        if len(integration_tests) < 3:
            hints.append(f"Add {3 - len(integration_tests)} more IT-xxx IDs")
        result["fix_hint"] = ". ".join(hints) + "."
    return result


def check_error_matrix(content, filename):
    """Check for error handling matrix with required columns."""
    eh_match = re.search(r'(?i)(#+)\s*\d*\.?\s*error\s*handl', content)
    if not eh_match:
        return {"status": "FAIL",
                "message": f"No error handling section in {filename}",
                "fix_hint": "Add an '## Error Handling' section with a table. Recommended columns: Error | Response | Fallback | Logging."}

    heading_level = len(eh_match.group(1))
    section_start = eh_match.end()
    next_heading = re.search(r'\n#{1,' + str(heading_level) + r'}\s+[^#]', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    section = content[section_start:section_end]

    # Synonym groups — one match per group counts as one column detected
    col_groups = [
        ['error', 'error type', 'error category', 'fault', 'failure'],
        ['response', 'behavior', 'action', 'handling'],
        ['fallback', 'recovery', 'mitigation', 'remediation'],
        ['detection', 'when', 'trigger', 'condition'],
        ['http code', 'status code'],
        ['logging', 'log', 'observability', 'monitoring'],
    ]

    found_groups = []
    found_cols = []
    for group in col_groups:
        for col in group:
            if re.search(r'(?i)\b' + re.escape(col) + r'\b', section):
                found_groups.append(group[0])   # canonical name
                found_cols.append(col)           # actual match
                break  # one match per group suffices

    if len(found_groups) >= 2:
        return {"status": "PASS", "columns_found": found_cols, "groups_matched": found_groups}
    elif found_groups:
        missing_suggestions = [g[0] for g in col_groups if g[0] not in found_groups][:3]
        return {"status": "PARTIAL", "columns_found": found_cols, "groups_matched": found_groups,
                "message": f"Only {len(found_groups)}/2 minimum column groups matched in {filename}",
                "fix_hint": f"Add columns matching these groups: {', '.join(missing_suggestions)}."}
    else:
        return {"status": "FAIL",
                "message": f"Error handling section exists but no recognized columns in {filename}",
                "fix_hint": "Add a table with columns: Error | Response | Fallback | Logging (or synonyms like Behavior, Recovery, Action)."}


def check_deep_links(content, filename):
    """Check for deep links with path + anchor format."""
    links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
    internal_links = [(text, url) for text, url in links
                      if not url.startswith(('http://', 'https://', 'mailto:'))]

    if not internal_links:
        return {"status": "FAIL", "total": 0, "with_anchor": 0,
                "message": f"No internal links in {filename}",
                "fix_hint": "Add cross-references using [text](./file.md#section-anchor) format."}

    with_anchor = [(t, u) for t, u in internal_links if '#' in u]

    if len(with_anchor) == len(internal_links):
        return {"status": "PASS", "total": len(internal_links), "with_anchor": len(with_anchor)}
    else:
        without = len(internal_links) - len(with_anchor)
        without_examples = [u for t, u in internal_links if '#' not in u][:5]
        return {"status": "PARTIAL", "total": len(internal_links), "with_anchor": len(with_anchor),
                "message": f"{without} links without section anchors in {filename}",
                "without_anchor_examples": without_examples,
                "fix_hint": "Add #section-anchor to links. For source code files, use #L1 as file-level anchor."}


def check_unresolved_clarifications(content, filename):
    """Check for unresolved [NEEDS CLARIFICATION] markers.

    At Spec Gate time (pre-BUILD), zero markers must remain — the spec is not
    actionable while any ambiguity is explicitly unresolved.

    Advisory: >3 markers during spec writing suggests over-marking (the LLM
    should triage to max 3 high-impact markers and resolve the rest as
    risk-rated defaults in the Assumptions section).

    Validated by 2x2 ablation test: cap + defaults directive are synergistic.
    Cap alone → vague stubs. Defaults alone → still 12 markers. Both → BUILD-ready.
    """
    pattern = r'\[NEEDS\s+CLARIFICATION\b[^\]]*\]'
    matches = list(re.finditer(pattern, content, re.IGNORECASE))

    if not matches:
        return {"status": "PASS", "count": 0}

    # Extract the reason from each marker
    markers = []
    for m in matches:
        raw = m.group(0)
        reason_match = re.search(r':\s*(.+?)(?:\]|$)', raw)
        reason = reason_match.group(1).strip() if reason_match else "no reason given"
        markers.append(reason)

    status = "FAIL"  # Any markers at Spec Gate = FAIL
    message = f"{len(matches)} unresolved [NEEDS CLARIFICATION] marker(s) in {filename}"

    advisory = None
    if len(matches) > 3:
        advisory = (
            f"Advisory: {len(matches)} markers exceeds the recommended maximum of 3. "
            "Triage to the 3 highest-impact ambiguities (scope > security > UX > technical) "
            "and resolve the rest as risk-rated defaults in the Assumptions section."
        )

    result = {
        "status": status,
        "count": len(matches),
        "markers": markers[:10],  # Cap output size
        "message": message,
        "fix_hint": (
            "Resolve all [NEEDS CLARIFICATION] markers before Spec Gate. "
            "For each: (a) make a decision and write the requirement concretely, "
            "(b) add a reasonable default to the Assumptions section with a risk rating, or "
            "(c) ask the user for a decision. Maximum 3 markers during spec writing; "
            "resolve the rest as defaults."
        ),
    }
    if advisory:
        result["advisory"] = advisory

    return result


def check_pipeline_seam_coverage(content, filename):
    """Detect multi-step pipelines and verify integration test coverage.

    Looks for numbered step sequences (Step 1/2/3, Pass 1/2) in implementation
    sections, then checks that the component/section has at least one IT-xxx
    test that could cover the pipeline.

    Returns: {status, pipelines_found, covered, uncovered, details}
    """
    # Detect pipelines: numbered steps, passes, or ordered lists describing multi-step processes
    pipeline_patterns = [
        # "Pass 1 ... Pass 2" (like two-pass sync)
        (r'(?i)\bpass\s+1\b.*?\bpass\s+2\b', 'pass_sequence'),
        # "Step 1 ... Step 2" or numbered headings
        (r'(?i)\bstep\s+1\b.*?\bstep\s+[23]\b', 'step_sequence'),
        # Numbered markdown lists with 3+ items describing actions
        (r'(?:^\s*\d+\.\s+.+\n){3,}', 'numbered_list'),
    ]

    pipelines = []
    lines = content.split('\n')

    for pattern, ptype in pipeline_patterns:
        for m in re.finditer(pattern, content, re.DOTALL):
            # Find the containing section heading
            start_pos = m.start()
            heading = "unknown"
            for hm in re.finditer(r'^(#{2,4})\s+(.+)$', content[:start_pos], re.MULTILINE):
                heading = hm.group(2).strip()
            # Find line number
            line_num = content[:start_pos].count('\n') + 1
            pipelines.append({
                "type": ptype,
                "section": heading,
                "line": line_num,
                "snippet": content[m.start():m.start()+80].replace('\n', ' ').strip()
            })

    if not pipelines:
        return {"status": "N/A", "message": "No multi-step pipelines detected",
                "pipelines_found": 0}

    # Deduplicate by section heading
    seen_sections = set()
    unique_pipelines = []
    for p in pipelines:
        if p["section"] not in seen_sections:
            seen_sections.add(p["section"])
            unique_pipelines.append(p)
    pipelines = unique_pipelines

    # Extract all IT-xxx test descriptions
    it_tests = []
    for m in re.finditer(r'(IT-\d{3})\s*\|\s*([^|]+)', content):
        it_tests.append({"id": m.group(1), "description": m.group(2).strip()})

    # Match: for each pipeline section, check if any IT references the same component
    covered = []
    uncovered = []
    for pipeline in pipelines:
        section_lower = pipeline["section"].lower()
        # Extract key terms from section heading
        section_terms = set(re.findall(r'[a-z]{3,}', section_lower))
        # Check if any IT test description shares terms with the pipeline section
        found_it = False
        for it in it_tests:
            it_terms = set(re.findall(r'[a-z]{3,}', it["description"].lower()))
            overlap = section_terms & it_terms
            if len(overlap) >= 1:
                covered.append({**pipeline, "matched_it": it["id"], "overlap": list(overlap)})
                found_it = True
                break
        if not found_it:
            uncovered.append(pipeline)

    if uncovered:
        return {
            "status": "PARTIAL",
            "pipelines_found": len(pipelines),
            "covered": len(covered),
            "uncovered_count": len(uncovered),
            "uncovered": [{"section": p["section"], "line": p["line"]} for p in uncovered],
            "message": f"{len(uncovered)} pipeline(s) without integration test coverage",
            "fix_hint": "Add IT-xxx tests that exercise the full entry→exit chain for each pipeline."
        }

    return {
        "status": "PASS",
        "pipelines_found": len(pipelines),
        "covered": len(covered),
        "uncovered_count": 0,
        "details": [{"section": p["section"], "matched_it": p["matched_it"]} for p in covered]
    }


def check_ddl_parity(content, filename, migration_dir=None):
    """Cross-reference spec field mapping columns against migration DDL.

    Extracts 'Field Mapping' tables from the spec and compares DB Column values
    against actual CREATE TABLE definitions in migration SQL files.

    Returns: {status, matches, jsonb_warnings, mismatches, details}
    """
    if not migration_dir:
        return {"status": "N/A", "message": "No --migrations directory provided"}

    migration_path = Path(migration_dir)
    if not migration_path.exists():
        return {"status": "N/A", "message": f"Migration directory not found: {migration_dir}"}

    # --- Extract DDL columns from SQL ---
    ddl_tables = {}
    for sql_file in sorted(migration_path.glob("*.sql")):
        sql_content = sql_file.read_text(encoding="utf-8")
        for m in re.finditer(
            r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*\((.*?)\);',
            sql_content, re.DOTALL | re.IGNORECASE
        ):
            table_name = m.group(1).lower()
            body = m.group(2)
            columns = []
            for line in body.split('\n'):
                line = line.strip().rstrip(',')
                if not line or re.match(r'(?i)\s*(CONSTRAINT|PRIMARY|UNIQUE|CHECK|FOREIGN|INDEX|CREATE)', line):
                    continue
                col_match = re.match(r'(\w+)\s+', line)
                if col_match:
                    col_name = col_match.group(1).lower()
                    if col_name not in ('constraint', 'primary', 'unique', 'check', 'foreign', 'index', 'create'):
                        columns.append(col_name)
            if columns:
                ddl_tables[table_name] = set(columns)

    if not ddl_tables:
        return {"status": "N/A", "message": "No CREATE TABLE statements found in migrations"}

    # --- Extract field mapping tables from spec ---
    field_mapping_pattern = re.compile(r'\*\*Field\s+Mapping.*?\*\*|#+\s*Field\s+Mapping', re.IGNORECASE)
    spec_lines = content.split('\n')
    mappings = []

    # Table name aliases for context inference
    table_aliases = {
        "room": "resources", "rooms": "resources",
        "calendar resource": "resources", "calendar resources": "resources",
        "building": "buildings", "user": "users", "floor": "floors", "zone": "zones",
    }

    i = 0
    while i < len(spec_lines):
        line = spec_lines[i]
        if not field_mapping_pattern.search(line):
            i += 1
            continue

        # Infer target table from heading context
        context = line.strip()
        # Look backwards for the nearest section heading to get component context
        parent_heading = ""
        for k in range(i - 1, max(i - 20, -1), -1):
            hm = re.match(r'^#{2,4}\s+(.+)$', spec_lines[k])
            if hm:
                parent_heading = hm.group(1).strip()
                break
        full_context = f"{parent_heading} {context}".lower()

        target_table = None
        for table_name in ddl_tables:
            if table_name in full_context:
                target_table = table_name
                break
        if not target_table:
            for alias, table in table_aliases.items():
                if alias in full_context and table in ddl_tables:
                    target_table = table
                    break

        # Find the table starting on next lines
        j = i + 1
        while j < len(spec_lines) and not spec_lines[j].strip():
            j += 1

        if j < len(spec_lines) and '|' in spec_lines[j]:
            header_cols = [c.strip() for c in spec_lines[j].split('|')]
            db_col_idx = None
            for idx, col in enumerate(header_cols):
                if re.search(r'(?i)db\s*column|database\s*column', col):
                    db_col_idx = idx
                    break

            if db_col_idx is not None and target_table:
                # Skip separator
                j += 1
                if j < len(spec_lines) and re.match(r'\s*\|[\s\-:|]+\|', spec_lines[j]):
                    j += 1

                ddl_columns = ddl_tables[target_table]

                while j < len(spec_lines) and spec_lines[j].strip().startswith('|'):
                    row_cols = [c.strip() for c in spec_lines[j].split('|')]
                    if db_col_idx < len(row_cols):
                        raw_col = row_cols[db_col_idx].strip()
                        # Extract column name: prefer backtick-wrapped
                        backtick_match = re.search(r'`([^`]+)`', raw_col)
                        if backtick_match:
                            db_col = backtick_match.group(1).strip()
                        else:
                            db_col = re.sub(r'\s*\(.*?\)\s*$', '', raw_col).strip('`').strip()

                        if db_col and not re.match(r'^[\s\-:|]+$', db_col):
                            mappings.append({
                                "db_column": db_col,
                                "target_table": target_table,
                                "line": j + 1
                            })
                    j += 1

        i = max(i + 1, j)

    if not mappings:
        return {"status": "N/A", "message": "No field mapping tables with 'DB Column' header found"}

    # --- Cross-reference ---
    matches = []
    jsonb_warnings = []
    mismatches = []
    skips = []

    for mapping in mappings:
        db_col = mapping["db_column"].lower()
        table = mapping["target_table"]
        ddl_cols = ddl_tables[table]

        # Skip descriptive/lookup references
        if re.search(r'lookup|via|→|used to|n/a|mapped to|set in', db_col, re.IGNORECASE):
            skips.append(mapping)
            continue

        base_col = db_col.split('.')[0] if '.' in db_col else db_col

        if base_col in ddl_cols:
            if '.' in db_col:
                jsonb_warnings.append({
                    "spec_column": mapping["db_column"],
                    "ddl_column": base_col,
                    "table": table,
                    "line": mapping["line"],
                    "message": f"JSONB subpath: spec says '{mapping['db_column']}', DDL column is '{base_col}' (jsonb). SQL must use jsonb syntax."
                })
            else:
                matches.append(mapping)
        elif db_col in ddl_cols:
            matches.append(mapping)
        else:
            close = [c for c in ddl_cols if db_col in c or c in db_col]
            mismatches.append({
                "spec_column": mapping["db_column"],
                "table": table,
                "line": mapping["line"],
                "close_matches": close,
                "message": f"Spec says '{mapping['db_column']}' but no column '{db_col}' in {table} DDL"
            })

    if mismatches:
        status = "FAIL"
    elif jsonb_warnings:
        status = "PARTIAL"
    else:
        status = "PASS"

    result = {
        "status": status,
        "matches": len(matches),
        "jsonb_warnings": len(jsonb_warnings),
        "mismatches": len(mismatches),
        "skips": len(skips),
    }
    if jsonb_warnings:
        result["jsonb_details"] = jsonb_warnings
        result["fix_hint"] = "JSONB subpath found: ensure SQL uses jsonb operators (->>, ->) not direct column reference."
    if mismatches:
        result["mismatch_details"] = mismatches
        result["fix_hint"] = "Spec field mapping column names don't match DDL. Update spec to use exact column names from CREATE TABLE."

    return result


def extract_values(content, filename):
    """Extract concrete values for cross-file consistency checking."""
    values = {}

    number_patterns = re.findall(
        r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(req/min|req/s|ms|seconds?|minutes?|mb|gb|kb|bytes?|hrs?|hours?)',
        content, re.IGNORECASE
    )
    for num, unit in number_patterns:
        key = f"{num} {unit.lower()}"
        if key not in values:
            values[key] = []
        values[key].append(filename)

    version_patterns = re.findall(
        r'(Node(?:\.js)?|Express|PostgreSQL|Postgres|Redis|TypeScript|Python)\s*(\d+(?:\.\d+)*)',
        content, re.IGNORECASE
    )
    for tech, ver in version_patterns:
        key = f"{tech.lower()}:{ver}"
        if key not in values:
            values[key] = []
        values[key].append(filename)

    prefix_patterns = re.findall(r'`([a-z_]{2,}(?:_[a-z]+)*_?)`', content)
    for prefix in prefix_patterns:
        if len(prefix) > 3:
            key = f"prefix:{prefix}"
            if key not in values:
                values[key] = []
            values[key].append(filename)

    return values


# ============ DESIGN TOKEN EXTRACTION ============
# Semantic normalization: various names → canonical role
_ROLE_NORMALIZATIONS = {
    "primary": "primary", "color-primary": "primary", "color_primary": "primary",
    "secondary": "secondary", "color-secondary": "secondary", "color_secondary": "secondary",
    "background": "background", "color-bg": "background", "color-background": "background",
    "color_bg": "background", "bg": "background",
    "text": "text", "color-text": "text", "color_text": "text",
    "accent": "accent", "color-accent": "accent", "cta": "accent",
    "cta_accent": "accent", "color-cta": "accent",
    "surface": "surface", "color-surface": "surface",
    "success": "success", "color-success": "success",
    "warning": "warning", "color-warning": "warning",
    "danger": "danger", "color-danger": "danger", "error": "danger",
}


def _normalize_role(raw_key):
    """Normalize a token key to a canonical role name."""
    cleaned = raw_key.lower().lstrip("-")
    if cleaned in _ROLE_NORMALIZATIONS:
        return _ROLE_NORMALIZATIONS[cleaned]
    for prefix in ("color-", "color_"):
        if cleaned.startswith(prefix):
            stripped = cleaned[len(prefix):]
            if stripped in _ROLE_NORMALIZATIONS:
                return _ROLE_NORMALIZATIONS[stripped]
    return cleaned


def extract_design_tokens(content, filename):
    """Extract hex colors paired with CSS variable names or semantic roles.

    Returns list of dicts: {canonical_role, raw_key, hex, file, source}.
    Uses semantic normalization to match across naming conventions
    (e.g. table role "Primary" matches CSS var "--color-primary").
    """
    tokens = []
    seen = set()

    # Pattern 1: Markdown table row with hex color
    # Matches: | Primary | `#4F46E5` | `--color-primary` |
    for role, hex_val in re.findall(
        r'^\s*\|\s*(\w[\w\s/]*?)\s*\|\s*`?(#[0-9A-Fa-f]{6})`?\s*\|',
        content, re.MULTILINE
    ):
        role_clean = role.strip().lower().replace("/", "_").replace(" ", "_")
        canonical = _normalize_role(role_clean)
        key = (canonical, hex_val.upper(), filename)
        if key not in seen:
            seen.add(key)
            tokens.append({
                "canonical_role": canonical, "raw_key": role.strip(),
                "hex": hex_val.upper(), "file": filename, "source": "table_role"
            })

    # Pattern 2: CSS variable declarations
    # Matches: --color-primary: #4F46E5;
    for var_name, hex_val in re.findall(
        r'(--[\w-]+)\s*:\s*`?(#[0-9A-Fa-f]{6})`?', content
    ):
        canonical = _normalize_role(var_name)
        key = (canonical, hex_val.upper(), filename)
        if key not in seen:
            seen.add(key)
            tokens.append({
                "canonical_role": canonical, "raw_key": var_name,
                "hex": hex_val.upper(), "file": filename, "source": "css_var"
            })

    # Pattern 3: CSS variable in table
    # Matches: `--color-primary` | `#4F46E5` |
    for var_name, hex_val in re.findall(
        r'`(--[\w-]+)`\s*\|\s*`?(#[0-9A-Fa-f]{6})`?', content
    ):
        canonical = _normalize_role(var_name)
        key = (canonical, hex_val.upper(), filename)
        if key not in seen:
            seen.add(key)
            tokens.append({
                "canonical_role": canonical, "raw_key": var_name,
                "hex": hex_val.upper(), "file": filename, "source": "table_css_var"
            })

    return tokens


def extract_schema_fields(content, filename):
    """Extract field names from schema/table definitions for A6 contract checking.

    Looks for markdown tables with a 'Campo'/'Field'/'Column'/'Key' header
    and extracts identifiers from the first column (backtick-wrapped or plain camelCase).
    Also extracts field names from typed object definitions (TypeScript-style).
    """
    fields = {}

    # Pattern 1: Markdown table rows with backtick-wrapped field names
    # Matches: | `fieldName` | type | ... |
    table_fields = re.findall(
        r'^\s*\|\s*`([a-zA-Z_]\w*)`\s*\|',
        content, re.MULTILINE
    )
    for f in table_fields:
        key = f"field:{f}"
        if key not in fields:
            fields[key] = []
        fields[key].append(filename)

    # Pattern 2: TypeScript-style property definitions in code blocks
    # Matches: fieldName: v.string(), fieldName?: type, "fieldName": type
    ts_fields = re.findall(
        r'^\s*["\']?([a-zA-Z_]\w*)["\']?\s*[?]?\s*:\s*(?:v\.\w+|string|number|boolean|array|object|any|Id<)',
        content, re.MULTILINE
    )
    for f in ts_fields:
        key = f"field:{f}"
        if key not in fields:
            fields[key] = []
        fields[key].append(filename)

    return fields


def extract_function_refs(content, filename):
    """Extract function/method names for A7 consumer-provider checking.

    Identifies:
    - Provider definitions: 'export const funcName = query/mutation/...'
    - Consumer references: 'api.module.funcName', 'ctx.runQuery(api.x.y)', imports
    """
    refs = {"providers": [], "consumers": []}

    # Provider: exported function definitions
    # Matches: export const funcName = query({, export function funcName(
    providers = re.findall(
        r'export\s+(?:const|function)\s+(\w+)\s*[=(]',
        content
    )
    for p in providers:
        refs["providers"].append({"name": p, "file": filename})

    # Provider: function names in spec tables (pipeline phase tables, endpoint lists)
    # Matches: `funcName()` or `funcName` in backticks followed by parenthetical description
    spec_funcs = re.findall(
        r'`(\w+(?:\.\w+)*)\(\)`',
        content
    )
    for f in spec_funcs:
        refs["providers"].append({"name": f, "file": filename, "type": "spec_reference"})

    # Consumer: api.module.function references
    # Matches: api.users.getCurrentUser, api.tasks.getTask
    api_refs = re.findall(
        r'api\.(\w+\.\w+)',
        content
    )
    for a in api_refs:
        refs["consumers"].append({"name": f"api.{a}", "file": filename})

    # Consumer: import statements referencing specific paths
    # Matches: import X from "path", import { X } from "path"
    imports = re.findall(
        r'import\s+(?:\{[^}]+\}|\w+)\s+from\s+["\']([^"\']+)["\']',
        content
    )
    for i in imports:
        refs["consumers"].append({"name": f"import:{i}", "file": filename, "type": "import"})

    # Consumer: endpoint paths calling functions
    # Matches: POST /api/endpoint-name → calls internal.module.func
    endpoint_calls = re.findall(
        r'(?:ctx\.runQuery|ctx\.runMutation)\s*\(\s*(?:api|internal)\.(\w+\.\w+)',
        content
    )
    for e in endpoint_calls:
        refs["consumers"].append({"name": f"api.{e}", "file": filename, "type": "runtime_call"})

    return refs


def detect_sc_conventions(file_report, content):
    """Detect whether a document follows Stream Coding conventions."""
    signals = []
    score = 0

    # Document type label (SC convention)
    if file_report.get("document_type", {}).get("status") == "PASS":
        signals.append("document_type_label")
        score += 1

    # Assumptions table present
    at = file_report.get("assumptions_table", {})
    if at.get("status") == "PASS":
        signals.append("assumptions_table")
        score += 1

    # Anti-pattern table present
    ap = file_report.get("antipatterns", {})
    if ap.get("status") == "PASS":
        signals.append("antipattern_table")
        score += 1

    # Test case IDs in standard format
    tc = file_report.get("test_cases", {})
    if tc.get("status") == "PASS":
        signals.append("standard_test_ids")
        score += 1
    elif tc.get("status") == "NEAR_MISS":
        signals.append("test_ids_nonstandard")
        score += 1  # still counts — they tried

    # Error matrix present
    eh = file_report.get("error_handling", {})
    if eh.get("status") in ("PASS", "PARTIAL"):
        signals.append("error_matrix")
        score += 1

    # Deep links with anchors
    dl = file_report.get("deep_links", {})
    if dl.get("status") == "PASS":
        signals.append("deep_links_with_anchors")
        score += 1

    # Explicit SC reference in content
    if re.search(r'(?i)stream\s*coding', content):
        signals.append("explicit_sc_reference")
        score += 2

    return {
        "signals": signals,
        "score": score,
        "sc_detected": score >= 3
    }


# ============ GAP ABLATION CHECKS (methodology review 2b) ============
# These 4 checks were added after ablation testing against real project learnings.
# Each was validated with 8/8 TP/FP tests and zero false positives.
# Source: L069, L072, L073, L075, L078, L080, L081, L083, L084


def check_tell_show_sources(content, filename):
    """Check assumption validation uses SHOW (live) sources, not just TELL (docs).

    TELL sources: "docs confirm", "spec states", "TF code", "config shows",
                  "blueprint says", "verified via state file"
    SHOW sources: "gcloud", "curl", "terraform plan", "API call",
                  "→" (command output), backtick-wrapped commands

    Validated by ablation: L078, L080, L081.
    """
    as_match = re.search(r'(?i)#+\s*\d*\.?\s*assumptions?\b', content)
    if not as_match:
        return {"status": "N/A", "message": "No assumptions section"}

    section_start = as_match.end()
    next_heading = re.search(r'\n#+\s', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    section = content[section_start:section_end]

    has_source_type_col = bool(re.search(r'(?i)\|\s*source\s*type\s*\|', section))

    rows = [l for l in section.split('\n')
            if l.strip().startswith('|') and not re.match(r'^\s*\|[\s\-:|]+\|', l)]

    if len(rows) <= 1:
        return {"status": "N/A", "message": "No assumption data rows"}

    tell_indicators = [
        r'(?:docs?|spec|blueprint|design doc|config|state file|document)\s+(?:confirm|state|say|show|indicate)',
        r'verified\s+(?:via|by|in)\s+(?:terraform state|spec|doc|config|blueprint)',
        r'existing\s+(?:spec|doc|network spec)',
        r'checked\s+the\s+(?:landing zone|blueprint|spec)',
    ]
    show_indicators = [
        r'gcloud\s+\w+',
        r'curl\s+',
        r'terraform\s+(?:plan|apply|output)',
        r'→\s+\w+',
        r'(?:API|CLI)\s+(?:call|output)',
        r'`[a-z]+\s+[a-z]',
        r'\$\s*[a-z]',
    ]

    tell_assumptions = []
    show_assumptions = []
    unclassified = []

    for row in rows[1:]:
        cells = [c.strip() for c in row.split('|')]
        validation_text = ' '.join(cells[3:]) if len(cells) > 3 else ''

        is_tell = any(re.search(p, validation_text, re.IGNORECASE) for p in tell_indicators)
        is_show = any(re.search(p, validation_text, re.IGNORECASE) for p in show_indicators)

        if is_show:
            show_assumptions.append(validation_text[:80])
        elif is_tell:
            tell_assumptions.append(validation_text[:80])
        else:
            unclassified.append(validation_text[:80])

    total = len(tell_assumptions) + len(show_assumptions) + len(unclassified)
    if total == 0:
        return {"status": "N/A", "message": "Could not classify assumptions"}

    tell_pct = len(tell_assumptions) / total * 100
    show_pct = len(show_assumptions) / total * 100

    if show_pct >= 50:
        status = "PASS"
        message = f"Majority SHOW sources ({show_pct:.0f}%)"
    elif tell_pct >= 80:
        status = "FAIL"
        message = f"All assumptions use TELL sources ({tell_pct:.0f}%). No live verification."
    elif tell_pct > 50:
        status = "PARTIAL"
        message = f"Mix of TELL ({tell_pct:.0f}%) and SHOW ({show_pct:.0f}%). High-risk assumptions need SHOW."
    else:
        status = "PARTIAL"
        message = f"TELL: {tell_pct:.0f}%, SHOW: {show_pct:.0f}%, Unclassified: {len(unclassified)}"

    result = {
        "status": status,
        "has_source_type_column": has_source_type_col,
        "tell_count": len(tell_assumptions),
        "show_count": len(show_assumptions),
        "unclassified_count": len(unclassified),
        "tell_pct": round(tell_pct, 1),
        "show_pct": round(show_pct, 1),
        "message": message,
    }
    if status != "PASS":
        result["fix_hint"] = (
            "Convert High-risk TELL assumptions to SHOW: run the actual command "
            "(gcloud, curl, terraform plan) and paste the output. "
            "TELL = what docs/code SAYS. SHOW = what the system DOES."
        )
    return result


def check_error_handling_vs_code_blocks(content, filename):
    """Detect contradictions between error handling table and code blocks.

    If the error handling table promises retry/backoff/circuit-breaker,
    checks that code blocks in the same spec contain matching logic.

    Validated by ablation: L069, L072, L073.
    """
    eh_match = re.search(r'(?i)(#+)\s*\d*\.?\s*error\s*handl', content)
    if not eh_match:
        return {"status": "N/A", "message": "No error handling section"}

    heading_level = len(eh_match.group(1))
    section_start = eh_match.end()
    next_heading = re.search(r'\n#{1,' + str(heading_level) + r'}\s+[^#]', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    eh_section = content[section_start:section_end]

    retry_in_table = bool(re.search(
        r'(?i)\bretry\b.*\b\d+[x×]\b|\b\d+[x×]\b.*\bretry\b|\bretry\s+\d+\b', eh_section))
    backoff_in_table = bool(re.search(r'(?i)\b(?:exponential\s+)?backoff\b', eh_section))
    circuit_in_table = bool(re.search(r'(?i)\bcircuit\s*breaker\b', eh_section))

    promises = []
    if retry_in_table:
        promises.append("retry")
    if backoff_in_table:
        promises.append("backoff")
    if circuit_in_table:
        promises.append("circuit_breaker")

    if not promises:
        return {"status": "N/A", "message": "No retry/backoff/circuit-breaker in error handling table"}

    code_blocks = re.findall(r'```(?:\w+)?\n(.*?)```', content, re.DOTALL)
    if not code_blocks:
        return {"status": "N/A", "message": "No code blocks to cross-reference"}

    all_code = '\n'.join(code_blocks)

    retry_in_code = bool(re.search(
        r'(?i)\bretry\b|\bfor\s+\w+\s+in\s+range\s*\(\s*\d|\bmax_retries\b|\btenacity\b|\b@retry\b', all_code))
    backoff_in_code = bool(re.search(
        r'(?i)\bbackoff\b|\bexponential\b|\bwait_exponential\b|\bsleep\s*\(\s*\d.*\*|time\.sleep|\bRetry-After\b',
        all_code))
    circuit_in_code = bool(re.search(r'(?i)\bcircuit\b|\bbreaker\b|\bcircuitbreaker\b', all_code))

    implementations = []
    if retry_in_code:
        implementations.append("retry")
    if backoff_in_code:
        implementations.append("backoff")
    if circuit_in_code:
        implementations.append("circuit_breaker")

    missing = [p for p in promises if p not in implementations]

    if not missing:
        return {
            "status": "PASS",
            "promises": promises,
            "implementations": implementations,
            "message": "Error handling table matches code blocks"
        }

    return {
        "status": "FAIL",
        "promises": promises,
        "implementations": implementations,
        "missing_in_code": missing,
        "message": f"Error handling table promises {missing} but code blocks don't implement them",
        "fix_hint": (
            f"CONTRADICTION: Error handling table says {', '.join(missing)} "
            f"but code blocks show no {', '.join(missing)} logic. "
            "Either update the code blocks to match, or correct the error handling table. "
            "The code block is what the agent will implement."
        )
    }


def check_code_block_sizes(content, filename):
    """Warn when code blocks exceed safe generation size.

    Code blocks > 100 lines risk hitting agent output token limits during
    code generation, causing repeated truncation and retry cycles.

    Validated by ablation: L083, L084.
    """
    code_blocks = list(re.finditer(r'```(\w+)?\n(.*?)```', content, re.DOTALL))

    if not code_blocks:
        return {"status": "N/A", "message": "No code blocks"}

    large_blocks = []
    for m in code_blocks:
        lang = m.group(1) or "unknown"
        code = m.group(2)
        lines = code.count('\n') + 1
        if lines > 100:
            line_num = content[:m.start()].count('\n') + 1
            large_blocks.append({
                "language": lang,
                "lines": lines,
                "start_line": line_num,
                "estimated_tokens": lines * 8
            })

    if not large_blocks:
        return {"status": "PASS", "total_blocks": len(code_blocks),
                "message": "All code blocks under 100 lines"}

    return {
        "status": "PARTIAL",
        "total_blocks": len(code_blocks),
        "large_blocks": large_blocks,
        "message": (f"{len(large_blocks)} code block(s) exceed 100 lines "
                    "— risk of token limit during generation"),
        "fix_hint": ("Split large code blocks into separate files in the spec. "
                     "Agent should generate each file individually.")
    }


def check_client_server_annotations(content, filename):
    """Check bundled-framework specs annotate [CLIENT]/[SERVER] boundaries.

    For Next.js/Nuxt/SvelteKit/Remix projects, file trees must annotate
    which files are client-only vs server-only to prevent bundler failures
    from importing server modules (pg, child_process, fs) in client code.

    Validated by ablation: L075.
    """
    frameworks = {
        'next.js': r'(?i)\bnext\.?js\b|\bnext\.config',
        'nuxt': r'(?i)\bnuxt\b|\bnuxt\.config',
        'sveltekit': r'(?i)\bsveltekit\b|\bsvelte\.config',
        'remix': r'(?i)\bremix\b',
    }
    detected_framework = None
    for fw, pattern in frameworks.items():
        if re.search(pattern, content):
            detected_framework = fw
            break

    if not detected_framework:
        return {"status": "N/A", "message": "No bundled framework detected"}

    has_annotations = bool(re.search(r'\[(?:CLIENT|SERVER|SSR|CSR)\]', content))

    server_modules = [
        'child_process', 'pg', 'mysql', 'mongodb', 'prisma', 'fs', 'crypto',
        'node:fs', 'node:crypto', 'node:child_process', 'better-sqlite3',
    ]

    server_module_mentions = []
    for mod in server_modules:
        if re.search(re.escape(mod), content):
            server_module_mentions.append(mod)

    if not has_annotations and server_module_mentions:
        return {
            "status": "FAIL",
            "framework": detected_framework,
            "has_annotations": False,
            "server_modules": server_module_mentions,
            "message": (
                f"{detected_framework} project uses server-only modules "
                f"({', '.join(server_module_mentions)}) but file tree has no "
                f"[CLIENT]/[SERVER] annotations. Bundler will fail if agent "
                f"imports these in client components."
            ),
            "fix_hint": (
                "Annotate each file in the tree with [CLIENT] or [SERVER]. "
                "Example: db.ts [SERVER] # Database queries"
            )
        }
    elif has_annotations:
        return {
            "status": "PASS",
            "framework": detected_framework,
            "has_annotations": True,
            "server_modules": server_module_mentions,
            "message": f"File tree has [CLIENT]/[SERVER] annotations for {detected_framework} project"
        }
    else:
        return {
            "status": "PASS",
            "framework": detected_framework,
            "has_annotations": False,
            "message": f"{detected_framework} project with no server-only module concerns detected"
        }


def run_precheck(files, migration_dir=None):
    """Run all deterministic checks on the file set."""
    report = {
        "files": [],
        "structural_checks": {},
        "cross_file": {"values": {}, "schema_fields": {}, "interface_contracts": {}, "design_tokens": {}, "ddl_parity": {}},
        "summary": {"pass": 0, "partial": 0, "fail": 0, "n_a": 0, "near_miss": 0}
    }

    all_values = defaultdict(list)
    all_schema_fields = defaultdict(list)
    all_function_refs = {"providers": [], "consumers": []}
    all_design_tokens = []
    doc_types = {}

    for filepath in files:
        filename = os.path.basename(filepath)
        content = read_file(filepath)
        report["files"].append(filename)

        file_report = {}

        # Document type
        dt = check_document_type(content, filename)
        file_report["document_type"] = dt
        if dt["status"] == "PASS":
            doc_types[filename] = dt.get("type", "unknown")

        is_impl = doc_types.get(filename, "").lower() == "implementation"

        # Assumptions table (only required in implementation docs — L005)
        at = check_assumptions_table(content, filename)
        file_report["assumptions_table"] = at
        if not is_impl and at["status"] == "FAIL":
            file_report["assumptions_table"] = {"status": "N/A", "note": "Non-implementation doc — assumptions table not required"}

        # Anti-patterns (only required in implementation docs)
        ap = check_antipatterns(content, filename)
        file_report["antipatterns"] = ap
        if not is_impl and ap["status"] == "FAIL":
            has_pointer = bool(re.search(r'(?i)anti.?pattern.*\[.*\]\(', content))
            if has_pointer:
                file_report["antipatterns"] = {"status": "PASS", "note": "Pointer to implementation doc"}

        # Test cases (only required in implementation docs)
        tc = check_test_cases(content, filename)
        file_report["test_cases"] = tc
        if not is_impl and tc["status"] in ("FAIL", "NEAR_MISS"):
            has_pointer = bool(re.search(r'(?i)test.*\[.*\]\(', content))
            if has_pointer:
                file_report["test_cases"] = {"status": "PASS", "note": "Pointer to implementation doc"}
            else:
                file_report["test_cases"] = {"status": "N/A", "note": "Non-implementation doc — test cases not required"}

        # Error handling matrix (only required in implementation docs)
        eh = check_error_matrix(content, filename)
        file_report["error_handling"] = eh
        if not is_impl and eh["status"] == "FAIL":
            has_pointer = bool(re.search(r'(?i)error.*handl.*\[.*\]\(', content))
            if has_pointer:
                file_report["error_handling"] = {"status": "PASS", "note": "Pointer to implementation doc"}
            else:
                file_report["error_handling"] = {"status": "N/A", "note": "Non-implementation doc — error matrix not required"}

        # Deep links
        dl = check_deep_links(content, filename)
        file_report["deep_links"] = dl

        # Unresolved clarification markers
        nc = check_unresolved_clarifications(content, filename)
        file_report["unresolved_clarifications"] = nc

        # Pipeline seam coverage
        psc = check_pipeline_seam_coverage(content, filename)
        file_report["pipeline_seam_coverage"] = psc

        # TELL vs SHOW assumption verification (L078, L080, L081)
        ts = check_tell_show_sources(content, filename)
        file_report["tell_show_sources"] = ts
        if not is_impl and ts["status"] == "FAIL":
            file_report["tell_show_sources"] = {"status": "N/A", "note": "Non-implementation doc — TELL/SHOW check not required"}

        # Error handling vs code block consistency (L069, L072, L073)
        ehc = check_error_handling_vs_code_blocks(content, filename)
        file_report["error_handling_consistency"] = ehc

        # Code block size warning (L083, L084)
        cbs = check_code_block_sizes(content, filename)
        file_report["code_block_sizes"] = cbs

        # CLIENT/SERVER annotations for bundled frameworks (L075)
        csa = check_client_server_annotations(content, filename)
        file_report["client_server_annotations"] = csa

        # SC convention detection
        sc = detect_sc_conventions(file_report, content)
        file_report["sc_detection"] = sc

        report["structural_checks"][filename] = file_report

        # Collect values for cross-file check
        vals = extract_values(content, filename)
        for k, v in vals.items():
            all_values[k].extend(v)

        # Collect schema fields for A6 interface contract check
        schema_fields = extract_schema_fields(content, filename)
        for k, v in schema_fields.items():
            all_schema_fields[k].extend(v)

        # Collect function references for A7 consumer-provider check
        func_refs = extract_function_refs(content, filename)
        all_function_refs["providers"].extend(func_refs["providers"])
        all_function_refs["consumers"].extend(func_refs["consumers"])

        # Collect design tokens for cross-file conflict check
        design_tokens = extract_design_tokens(content, filename)
        all_design_tokens.extend(design_tokens)

        # Count statuses
        for check_name, check_result in file_report.items():
            if check_name == "sc_detection":
                continue  # not a pass/fail check
            if isinstance(check_result, dict) and "status" in check_result:
                s = check_result["status"]
                if s == "PASS":
                    report["summary"]["pass"] += 1
                elif s == "PARTIAL":
                    report["summary"]["partial"] += 1
                elif s == "N/A":
                    report["summary"]["n_a"] += 1
                elif s == "NEAR_MISS":
                    report["summary"]["near_miss"] += 1
                else:
                    report["summary"]["fail"] += 1

    # Cross-file value report (only values appearing in 2+ files)
    for val, locations in all_values.items():
        if len(set(locations)) > 1:
            report["cross_file"]["values"][val] = list(set(locations))

    # A6: Schema field cross-reference (fields defined in 2+ files for consistency check)
    for field, locations in all_schema_fields.items():
        if len(set(locations)) > 1:
            report["cross_file"]["schema_fields"][field] = list(set(locations))
    # Also report total unique fields per file for LLM to assess coverage
    fields_per_file = defaultdict(set)
    for field, locations in all_schema_fields.items():
        for loc in locations:
            fields_per_file[loc].add(field.replace("field:", ""))
    report["cross_file"]["schema_field_counts"] = {
        fn: len(fields) for fn, fields in fields_per_file.items()
    }

    # A7: Consumer-provider analysis
    provider_names = set()
    for p in all_function_refs["providers"]:
        provider_names.add(p["name"])
        # Also add with api. prefix for matching
        provider_names.add(f"api.{p['name']}")

    orphan_consumers = []
    for c in all_function_refs["consumers"]:
        name = c["name"]
        # Strip api. prefix for matching against bare provider names
        bare_name = name.replace("api.", "").replace("internal.", "")
        # Check if any provider matches
        matched = (
            name in provider_names
            or bare_name in provider_names
            or any(bare_name.endswith(f".{p['name']}") for p in all_function_refs["providers"])
        )
        if not matched and c.get("type") != "import":
            orphan_consumers.append(c)

    report["cross_file"]["interface_contracts"] = {
        "total_providers": len(all_function_refs["providers"]),
        "total_consumers": len(all_function_refs["consumers"]),
        "orphan_consumers": orphan_consumers[:20],  # cap output size
        "orphan_count": len(orphan_consumers),
    }

    # Design token conflict detection (cross-domain source-of-truth)
    token_by_role = defaultdict(list)
    for token in all_design_tokens:
        token_by_role[token["canonical_role"]].append(token)

    token_conflicts = []
    for role, entries in sorted(token_by_role.items()):
        files_involved = set(e["file"] for e in entries)
        if len(files_involved) < 2:
            continue
        by_file = defaultdict(set)
        for e in entries:
            by_file[e["file"]].add(e["hex"])
        file_hexes = {f: sorted(hexes)[0] for f, hexes in by_file.items()}
        if len(set(file_hexes.values())) > 1:
            token_conflicts.append({
                "role": role,
                "entries": [
                    {"file": e["file"], "raw_key": e["raw_key"], "hex": e["hex"]}
                    for e in entries if e["file"] in files_involved
                ]
            })

    report["cross_file"]["design_tokens"] = {
        "total_tokens": len(all_design_tokens),
        "tokens_per_file": {
            fn: len([t for t in all_design_tokens if t["file"] == fn])
            for fn in set(t["file"] for t in all_design_tokens)
        },
        "conflicts": token_conflicts,
        "conflict_count": len(token_conflicts),
    }

    # DDL parity (cross-file: specs vs migrations)
    if migration_dir:
        all_ddl_findings = {}
        for filepath in files:
            fn = os.path.basename(filepath)
            content = read_file(filepath)
            ddl = check_ddl_parity(content, fn, migration_dir)
            if ddl["status"] != "N/A":
                all_ddl_findings[fn] = ddl
                # Count in summary
                s = ddl["status"]
                if s == "PASS":
                    report["summary"]["pass"] += 1
                elif s == "PARTIAL":
                    report["summary"]["partial"] += 1
                else:
                    report["summary"]["fail"] += 1
        report["cross_file"]["ddl_parity"] = all_ddl_findings

    # Aggregate SC detection across all files
    sc_detected_files = []
    total_sc_score = 0
    for fn, checks in report["structural_checks"].items():
        sc = checks.get("sc_detection", {})
        if sc.get("sc_detected"):
            sc_detected_files.append(fn)
        total_sc_score += sc.get("score", 0)

    sc_aligned = len(sc_detected_files) > 0 or total_sc_score >= 3
    report["sc_mode"] = {
        "sc_aligned": sc_aligned,
        "sc_file_count": len(sc_detected_files),
        "total_files": len(report["files"]),
        "total_sc_score": total_sc_score,
        "recommendation": (
            "Stream Coding conventions detected. Part B enforced as requirements."
            if sc_aligned else
            "No Stream Coding conventions detected. Ask user: want to upgrade specs to excellence level?"
        )
    }

    return report


def _find_design_system_dir(spec_dir):
    """Find the design-system/ directory relative to a spec directory.

    Walks up from the spec dir looking for a sibling or ancestor
    'design-system/' folder. Returns list of .md files found, or empty list.
    """
    spec_path = Path(spec_dir).resolve()
    # Walk up to 4 levels to find design-system/
    for parent in [spec_path] + list(spec_path.parents)[:4]:
        ds_dir = parent / "design-system"
        if ds_dir.is_dir():
            ds_files = sorted(ds_dir.rglob('*.md'))
            return [str(f) for f in ds_files if not any(p.startswith('.') for p in f.parts)]
    return []


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Deterministic structural verification for /spec-gate.",
        usage="%(prog)s [file1.md ...] [--dir DIR] [--migrations DIR]"
    )
    parser.add_argument('files', nargs='*', help='Markdown spec files to check')
    parser.add_argument('--dir', help='Directory to scan for .md files')
    parser.add_argument('--migrations', help='Path to migrations directory for DDL parity check')
    args = parser.parse_args()

    # Handle legacy positional-only invocation: python spec_precheck.py file1.md
    # and new --dir mode
    files = []
    migration_dir = args.migrations

    if args.dir:
        directory = args.dir
        files = sorted(Path(directory).rglob('*.md'))
        files = [str(f) for f in files if not any(p.startswith('.') for p in f.parts)]
        # Auto-scan design-system/ for cross-domain token checks
        ds_files = _find_design_system_dir(directory)
        if ds_files:
            existing = set(str(Path(f).resolve()) for f in files)
            for ds_file in ds_files:
                if str(Path(ds_file).resolve()) not in existing:
                    files.append(ds_file)
    elif args.files:
        files = args.files
    else:
        # Legacy: check sys.argv directly for backward compatibility
        if len(sys.argv) >= 2 and sys.argv[1] == '--dir':
            directory = sys.argv[2] if len(sys.argv) > 2 else '.'
            files = sorted(Path(directory).rglob('*.md'))
            files = [str(f) for f in files if not any(p.startswith('.') for p in f.parts)]
        elif len(sys.argv) >= 2:
            files = [a for a in sys.argv[1:] if not a.startswith('--')]
        else:
            parser.print_help()
            sys.exit(1)

    if not files:
        print("No markdown files found.")
        sys.exit(1)

    report = run_precheck(files, migration_dir=migration_dir)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
