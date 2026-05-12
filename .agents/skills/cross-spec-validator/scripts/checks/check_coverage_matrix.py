#!/usr/bin/env python3
"""
Check 5 — Coverage Matrix Integrity

Validates bi-directional consistency between the Master Spec's Coverage Matrix
and module spec Covers: headers.

Supports common formats:
- Column names: Feature ID, Spec file, Status (English and French variants)
- Feature IDs: F1, F2, F22a, F22b, FEAT-01, etc.
- Spec file references: plain text or markdown links [01_fondations.md](./01_fondations.md#L1)
- Covers headers: "Covers:", "Couvre :", "**Covers:**", "**Couvre :**"
"""

import re
import os


def _extract_coverage_matrix(content):
    """Extract feature-to-spec assignments from the Master Spec Coverage Matrix.

    Returns: {feature_id: {"spec_file": str, "status": str}} or None if no matrix found.
    """
    # Find coverage matrix section (English and French variants)
    matrix_patterns = [
        r'(?i)#+\s*(?:\d+\.?\s*)?(?:blueprint\s+)?coverage\s+matrix',
        r'(?i)#+\s*(?:\d+\.?\s*)?feature\s+(?:coverage|mapping|assignment)',
        r'(?i)#+\s*(?:\d+\.?\s*)?matrice\s+(?:de\s+)?couverture',
    ]

    matrix_match = None
    for pattern in matrix_patterns:
        matrix_match = re.search(pattern, content)
        if matrix_match:
            break

    if not matrix_match:
        return None

    section_start = matrix_match.end()
    # Find next heading of same or higher level
    next_heading = re.search(r'\n#{1,3}\s+', content[section_start:])
    section_end = section_start + next_heading.start() if next_heading else len(content)
    section = content[section_start:section_end]

    lines = section.split('\n')

    # Find the table header row to identify column positions
    header_idx = None
    feature_col = None
    spec_col = None
    status_col = None

    for i, line in enumerate(lines):
        if not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.split('|')]
        cells = [c for c in cells if c]

        if len(cells) < 2:
            continue

        # Identify columns by header text
        for col_idx, cell in enumerate(cells):
            cell_lower = cell.lower().strip()
            if re.search(r'feature\s*id', cell_lower):
                feature_col = col_idx
            elif re.search(r'spec\s*file|fichier\s*spec', cell_lower):
                spec_col = col_idx
            elif re.search(r'statu[st]|état', cell_lower):
                status_col = col_idx

        if feature_col is not None and spec_col is not None:
            header_idx = i
            break

    if header_idx is None:
        return None

    # Skip separator row
    data_start = header_idx + 1
    if data_start < len(lines) and re.match(r'^\s*\|[\s\-:|]+\|', lines[data_start]):
        data_start += 1

    # Parse data rows
    assignments = {}
    for i in range(data_start, len(lines)):
        line = lines[i]
        if not line.strip().startswith('|'):
            break  # end of table

        cells = [c.strip() for c in line.split('|')]
        cells = [c for c in cells if c]

        if len(cells) <= max(feature_col or 0, spec_col or 0):
            continue

        # Extract feature ID
        feature_id = None
        if feature_col is not None and feature_col < len(cells):
            raw_id = cells[feature_col].strip()
            # Match feature IDs: F1, F22a, F22b, FEAT-01, etc.
            id_match = re.match(r'^(F\d+[a-z]?|FEAT-?\d+[a-z]?)$', raw_id, re.IGNORECASE)
            if id_match:
                feature_id = id_match.group(1).upper()

        # Extract spec file reference
        spec_file = None
        if spec_col is not None and spec_col < len(cells):
            raw_spec = cells[spec_col].strip()
            # Handle markdown links: [01_fondations.md](./01_fondations.md#L1)
            link_match = re.search(r'\[([^\]]*\.md)\]', raw_spec)
            if link_match:
                spec_file = link_match.group(1)
            else:
                # Handle plain text spec references
                plain_match = re.search(r'(\d{2}_[\w]+\.md)', raw_spec)
                if plain_match:
                    spec_file = plain_match.group(1)

        # Extract status
        status = ""
        if status_col is not None and status_col < len(cells):
            status = cells[status_col].strip()

        if feature_id and spec_file:
            assignments[feature_id] = {"spec_file": spec_file, "status": status}

    return assignments if assignments else None


def _extract_covers_header(content):
    """Extract feature IDs from a spec's Covers/Couvre header.

    Handles:
    - Covers: F1, F2, F4
    - **Couvre :** F1 (description), F3 (description)
    - Covers: F1-F3, F5
    - **Covers:** F22a, F22b
    """
    covers_patterns = [
        r'(?i)(?:\*{0,2})(?:covers?|couvre)(?:\*{0,2})\s*:\s*(.+?)$',
    ]

    for pattern in covers_patterns:
        covers_match = re.search(pattern, content, re.MULTILINE)
        if covers_match:
            raw = covers_match.group(1).strip()
            features = set()

            # Handle ranges (F1-F3)
            for m in re.finditer(r'(F\d+)\s*[-–]\s*(F\d+)', raw, re.IGNORECASE):
                start = int(re.search(r'\d+', m.group(1)).group())
                end = int(re.search(r'\d+', m.group(2)).group())
                for n in range(start, end + 1):
                    features.add(f"F{n}")

            # Handle individual IDs — including F22a, F22b variants
            for m in re.finditer(r'\b(F\d+[a-z]?|FEAT-?\d+[a-z]?)\b', raw, re.IGNORECASE):
                features.add(m.group(1).upper())

            return features if features else None

    return None


def run(spec_contents, config, master_spec):
    # Find and parse coverage matrix from master spec
    if not master_spec or master_spec not in spec_contents:
        return {
            "status": "SKIP", "issue_count": 0, "issues": [],
            "skip_reason": "No Master Spec found — coverage matrix check skipped.",
        }

    matrix = _extract_coverage_matrix(spec_contents[master_spec])
    if not matrix:
        return {
            "status": "SKIP", "issue_count": 0, "issues": [],
            "skip_reason": "No Coverage Matrix table found in Master Spec — check skipped. "
                           "Expected a table with 'Feature ID' and 'Spec file' columns under "
                           "a '## Coverage Matrix' heading.",
        }

    # Parse Covers/Couvre headers from all module specs
    # {spec_basename: set of feature IDs}
    spec_covers = {}
    for sp, content in spec_contents.items():
        if sp == master_spec:
            continue
        spec_name = os.path.basename(sp)
        covers = _extract_covers_header(content)
        if covers:
            spec_covers[spec_name] = covers

    issues = []

    # Direction 1: Matrix → Covers (every feature assigned should appear in assigned spec)
    for feature_id, assignment in sorted(matrix.items()):
        assigned_spec = assignment["spec_file"]
        if assigned_spec not in spec_covers:
            issues.append({
                "summary": f"Feature `{feature_id}` assigned to `{assigned_spec}` in Coverage Matrix, "
                           f"but `{assigned_spec}` has no `Covers:`/`Couvre :` header.",
                "feature_id": feature_id,
                "locations": [os.path.basename(master_spec), assigned_spec],
                "suggested_fix": f"Add `**Couvre :** {feature_id}` header to `{assigned_spec}`.",
            })
        elif feature_id not in spec_covers[assigned_spec]:
            issues.append({
                "summary": f"Feature `{feature_id}` assigned to `{assigned_spec}` in Coverage Matrix, "
                           f"but not listed in its `Covers:`/`Couvre :` header.",
                "feature_id": feature_id,
                "locations": [os.path.basename(master_spec), assigned_spec],
                "suggested_fix": f"Add `{feature_id}` to the `Covers:` header in `{assigned_spec}`.",
            })

    # Direction 2: Covers → Matrix (every feature in headers should be in the matrix)
    matrix_features = set(matrix.keys())
    for spec_name, covers in spec_covers.items():
        for feature_id in sorted(covers):
            if feature_id not in matrix_features:
                issues.append({
                    "summary": f"Feature `{feature_id}` listed in `{spec_name}` Covers: header, "
                               f"but not found in Master Spec Coverage Matrix.",
                    "feature_id": feature_id,
                    "locations": [spec_name, os.path.basename(master_spec)],
                    "suggested_fix": f"Add `{feature_id}` to the Coverage Matrix in Master Spec, "
                                     f"or remove it from `{spec_name}`.",
                })

    status = "FAIL" if issues else "PASS"
    return {
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
        "details": f"Coverage Matrix has {len(matrix)} features. "
                   f"{len(spec_covers)} module specs have Covers:/Couvre: headers.",
    }
