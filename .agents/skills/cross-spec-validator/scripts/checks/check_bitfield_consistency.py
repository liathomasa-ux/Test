#!/usr/bin/env python3
"""
Check 3 — Bitfield/Enum Consistency

Detects numeric mapping tables (collision layers, status codes, permission bits)
documented with conflicting values across different specs.

Only validates tables whose column headers explicitly indicate a mapping purpose
(bit, layer, mask, code, id, index, value, level, type).
Balance tables, tuning tables, and game feel tables are excluded.
"""

import re
import os
from collections import defaultdict

# Column header keywords that indicate a meaningful numeric mapping table
# (must appear in at least one column header to qualify)
_MAPPING_HEADER_KEYWORDS = {
    "bit", "layer", "mask", "code", "index",
    "level", "tier", "type", "flag", "slot",
    "collision", "permission", "status", "error",
}

# Section title keywords that indicate a NON-mapping table (tuning/balance)
_TUNING_SECTION_KEYWORDS = {
    "balance", "tuning", "game feel", "timing", "performance",
    "budget", "paramètre", "parameter", "valeur", "value",
    "réglage", "config",
}


def _is_mapping_table(header_cells: list[str], section: str) -> bool:
    """Check if a table is a meaningful numeric mapping table.

    Returns True if:
    1. At least one column header contains a mapping keyword, AND
    2. The section title does NOT indicate a tuning/balance table.
    """
    # Check section exclusion first
    section_lower = section.lower()
    for keyword in _TUNING_SECTION_KEYWORDS:
        if keyword in section_lower:
            return False

    # Check column headers for mapping keywords
    for cell in header_cells:
        cell_lower = cell.lower().strip().strip('*').strip('`')
        for keyword in _MAPPING_HEADER_KEYWORDS:
            if keyword in cell_lower:
                return True

    return False


def _extract_numeric_mappings(content, spec_name):
    """Extract tables with integer-to-name mappings that qualify as bitfield/enum tables."""
    results = []
    lines = content.split('\n')
    current_section = spec_name

    i = 0
    while i < len(lines):
        line = lines[i]
        heading_match = re.match(r'^(#{1,4})\s+(.+)$', line)
        if heading_match:
            current_section = heading_match.group(2).strip()
            i += 1
            continue

        if not line.strip().startswith('|'):
            i += 1
            continue

        # This might be a table header row
        header_cells = [c.strip() for c in line.split('|') if c.strip()]
        if len(header_cells) < 2:
            i += 1
            continue

        header_line = i
        i += 1

        # Skip separator row
        if i < len(lines) and re.match(r'^\s*\|[\s\-:|]+\|', lines[i]):
            i += 1
        else:
            # No separator row → not a proper markdown table
            continue

        # Check if this table qualifies as a mapping table
        if not _is_mapping_table(header_cells, current_section):
            # Skip all remaining table rows
            while i < len(lines) and lines[i].strip().startswith('|'):
                i += 1
            continue

        # Read data rows
        mappings = {}
        int_col = None
        name_col = None

        while i < len(lines) and lines[i].strip().startswith('|'):
            row_cells = [c.strip().strip('`') for c in lines[i].split('|') if c.strip()]
            if len(row_cells) < 2:
                i += 1
                continue

            # Auto-detect column roles on first data row
            if int_col is None:
                for idx, cell in enumerate(row_cells):
                    if re.match(r'^\d+$', cell):
                        int_col = idx
                        break
                if int_col is not None:
                    name_col = 1 if int_col == 0 else 0
                else:
                    break  # no integer column, not a numeric mapping

            if int_col is not None and name_col is not None:
                if int_col < len(row_cells) and name_col < len(row_cells):
                    int_val = row_cells[int_col]
                    name_val = row_cells[name_col]
                    if re.match(r'^\d+$', int_val) and name_val:
                        mappings[int(int_val)] = name_val
            i += 1

        if len(mappings) >= 2:
            results.append({
                "namespace": current_section, "mappings": mappings,
                "spec": spec_name, "line": header_line + 1,
            })

    return results


def run(spec_contents, config, master_spec):
    critical_mappings = config.get("critical_mappings", [])
    all_mappings = []
    for sp, content in spec_contents.items():
        all_mappings.extend(_extract_numeric_mappings(content, os.path.basename(sp)))

    if not all_mappings:
        return {"status": "SKIP", "issue_count": 0, "issues": [],
                "skip_reason": "No numeric mapping tables (bitfields, enums, layer tables) detected."}

    namespace_groups = defaultdict(list)
    for m in all_mappings:
        namespace_groups[m["namespace"].lower().strip()].append(m)

    issues = []
    for ns_key, group in sorted(namespace_groups.items()):
        specs_involved = set(m["spec"] for m in group)
        if len(specs_involved) < 2:
            continue

        is_critical = any(cm.lower() in ns_key for cm in critical_mappings)
        value_map = defaultdict(dict)
        for mapping in group:
            for iv, name in mapping["mappings"].items():
                value_map[iv][mapping["spec"]] = name

        for iv, spec_names in sorted(value_map.items()):
            if len(set(spec_names.values())) > 1:
                severity = "FAIL" if is_critical else "WARN"
                detail = ", ".join(f"`{s}`: `{n}`" for s, n in sorted(spec_names.items()))
                issues.append({
                    "summary": f"Value {iv} in \"{group[0]['namespace']}\" conflicts: {detail}",
                    "namespace": group[0]["namespace"], "value": iv,
                    "conflicts": dict(spec_names), "severity": severity,
                    "locations": sorted(specs_involved),
                    "suggested_fix": f"Reconcile value {iv} — define canonical mapping in one source.",
                })

    has_fails = any(i.get("severity") == "FAIL" for i in issues)
    status = "FAIL" if has_fails else ("WARN" if issues else "PASS")
    return {"status": status, "issue_count": len(issues), "issues": issues,
            "details": f"Found {len(all_mappings)} numeric mapping tables across {len(spec_contents)} specs."}
