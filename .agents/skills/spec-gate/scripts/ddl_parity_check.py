#!/usr/bin/env python3
"""
ddl_parity_check — Cross-reference spec field mapping columns vs migration DDL.

Structural enforcement: cross-reference spec field mapping columns
vs migration DDL to ensure column names match.

Detects:
- Field mapping tables in spec with "DB Column" header
- CREATE TABLE statements in migration files
- Mismatches between spec column names and actual DDL columns

Usage:
    python3 ddl_parity_check.py --spec <spec.md> --migrations <migrations_dir>

Output: JSON report with matches and mismatches.
"""

import sys
import re
import json
import os
from pathlib import Path
from collections import defaultdict


def extract_ddl_columns(migration_dir):
    """Extract column names from CREATE TABLE statements in SQL files.
    
    Returns: {table_name: [column_names]}
    """
    tables = {}
    migration_path = Path(migration_dir)
    
    if not migration_path.exists():
        return tables
    
    for sql_file in sorted(migration_path.glob("*.sql")):
        content = sql_file.read_text(encoding="utf-8")
        
        # Find CREATE TABLE statements
        for match in re.finditer(
            r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*\((.*?)\);',
            content,
            re.DOTALL | re.IGNORECASE
        ):
            table_name = match.group(1).lower()
            body = match.group(2)
            
            columns = []
            for line in body.split('\n'):
                line = line.strip().rstrip(',')
                if not line:
                    continue
                # Skip constraints, indexes, etc.
                if re.match(r'(?i)\s*(CONSTRAINT|PRIMARY|UNIQUE|CHECK|FOREIGN|INDEX|CREATE)', line):
                    continue
                # Extract column name (first word)
                col_match = re.match(r'(\w+)\s+', line)
                if col_match:
                    col_name = col_match.group(1).lower()
                    # Skip SQL keywords that aren't columns
                    if col_name not in ('constraint', 'primary', 'unique', 'check', 'foreign', 'index', 'create'):
                        columns.append(col_name)
            
            if columns:
                tables[table_name] = columns
    
    return tables


def extract_field_mappings(spec_content, filename):
    """Extract field mapping tables from spec markdown.
    
    Looks for tables with headers containing "DB Column" or "Column"
    preceded by "Field Mapping" headings.
    
    Returns: [
        {
            "table_context": "Buildings" or "rooms" (from heading),
            "mappings": [
                {"source_field": "buildingId", "db_column": "google_building_id", "line": 42}
            ]
        }
    ]
    """
    mappings = []
    lines = spec_content.split('\n')
    
    # Find "Field Mapping" sections
    field_mapping_pattern = re.compile(r'\*\*Field\s+Mapping.*?\*\*|#+\s*Field\s+Mapping', re.IGNORECASE)
    
    i = 0
    while i < len(lines):
        line = lines[i]
        fm_match = field_mapping_pattern.search(line)
        if fm_match:
            # Extract context from the heading (e.g., "Buildings", "Calendar Resources → rooms")
            context_match = re.search(r'(?:Field\s+Mapping\s*(?:\(([^)]+)\))?)', line, re.IGNORECASE)
            context = context_match.group(1) if context_match and context_match.group(1) else line.strip()
            
            # Look for the table starting on next lines
            j = i + 1
            # Skip blank lines
            while j < len(lines) and not lines[j].strip():
                j += 1
            
            # Find the header row
            if j < len(lines) and '|' in lines[j]:
                header = lines[j]
                # Find which column index has "DB Column" or "Column"
                cols = [c.strip() for c in header.split('|')]
                db_col_idx = None
                source_col_idx = None
                for idx, col in enumerate(cols):
                    if re.search(r'(?i)db\s*column|database\s*column', col):
                        db_col_idx = idx
                    elif re.search(r'(?i)google\s*field|source|field|api\s*field', col):
                        source_col_idx = idx
                
                if db_col_idx is not None:
                    # Skip the separator row
                    j += 1
                    if j < len(lines) and re.match(r'\s*\|[\s\-:|]+\|', lines[j]):
                        j += 1
                    
                    # Parse data rows
                    section_mappings = []
                    while j < len(lines) and lines[j].strip().startswith('|'):
                        row_cols = [c.strip() for c in lines[j].split('|')]
                        if db_col_idx < len(row_cols):
                            raw_col = row_cols[db_col_idx].strip()
                            # Extract column name: prefer backtick-wrapped, strip annotations
                            backtick_match = re.search(r'`([^`]+)`', raw_col)
                            if backtick_match:
                                db_col = backtick_match.group(1).strip()
                            else:
                                # Strip common annotations: (full JSON), (array), etc.
                                db_col = re.sub(r'\s*\(.*?\)\s*$', '', raw_col).strip('`').strip()
                            source = row_cols[source_col_idx].strip('`').strip() if source_col_idx and source_col_idx < len(row_cols) else ""
                            if db_col and not re.match(r'^[\s\-:|]+$', db_col):
                                section_mappings.append({
                                    "source_field": source,
                                    "db_column": db_col,
                                    "line": j + 1  # 1-indexed
                                })
                        j += 1
                    
                    if section_mappings:
                        mappings.append({
                            "table_context": context,
                            "mappings": section_mappings
                        })
            
            i = j
        else:
            i += 1
    
    return mappings


def infer_target_table(context, ddl_tables):
    """Try to infer which DDL table a field mapping refers to.
    
    Uses context clues from the heading (e.g., "Buildings" → "buildings",
    "Calendar Resources → rooms" → "resources").
    """
    context_lower = context.lower()
    
    # Direct matches
    for table_name in ddl_tables:
        if table_name in context_lower:
            return table_name
    
    # Common aliases
    aliases = {
        "room": "resources",
        "rooms": "resources",
        "calendar resource": "resources",
        "calendar resources": "resources",
        "building": "buildings",
        "user": "users",
        "floor": "floors",
        "zone": "zones",
    }
    for alias, table in aliases.items():
        if alias in context_lower and table in ddl_tables:
            return table
    
    return None


def check_parity(spec_mappings, ddl_tables):
    """Cross-reference spec field mappings against DDL columns.
    
    Returns list of findings: matches, mismatches, and unresolvable.
    """
    findings = []
    
    for section in spec_mappings:
        context = section["table_context"]
        target_table = infer_target_table(context, ddl_tables)
        
        if target_table is None:
            findings.append({
                "status": "UNRESOLVED",
                "context": context,
                "message": f"Cannot infer target DDL table from context: '{context}'",
                "available_tables": list(ddl_tables.keys())
            })
            continue
        
        ddl_columns = set(ddl_tables[target_table])
        
        for mapping in section["mappings"]:
            db_col = mapping["db_column"].lower()
            
            # Handle compound references like "metadata.description"
            # The base column is "metadata", but spec says "metadata.description"
            base_col = db_col.split('.')[0] if '.' in db_col else db_col
            
            # Handle "Lookup →", "Mapped to X", or descriptive columns (not real column names)
            if re.search(r'lookup|via|→|used to|n/a|mapped to|set in', db_col, re.IGNORECASE):
                findings.append({
                    "status": "SKIP",
                    "context": context,
                    "target_table": target_table,
                    "spec_column": mapping["db_column"],
                    "line": mapping["line"],
                    "message": "Descriptive/lookup reference, not a direct column"
                })
                continue
            
            # Check: does the spec column name exist in the DDL?
            if base_col in ddl_columns:
                # Exact match or valid jsonb subpath
                if '.' in db_col:
                    findings.append({
                        "status": "MATCH_JSONB",
                        "context": context,
                        "target_table": target_table,
                        "spec_column": mapping["db_column"],
                        "ddl_column": base_col,
                        "line": mapping["line"],
                        "message": f"JSONB subpath: spec says '{mapping['db_column']}', DDL column is '{base_col}' (jsonb). SQL must use jsonb syntax, not a top-level column."
                    })
                else:
                    findings.append({
                        "status": "MATCH",
                        "context": context,
                        "target_table": target_table,
                        "spec_column": mapping["db_column"],
                        "ddl_column": base_col,
                        "line": mapping["line"]
                    })
            elif db_col in ddl_columns:
                findings.append({
                    "status": "MATCH",
                    "context": context,
                    "target_table": target_table,
                    "spec_column": mapping["db_column"],
                    "ddl_column": db_col,
                    "line": mapping["line"]
                })
            else:
                # MISMATCH: spec column not in DDL
                # Try fuzzy: maybe the spec uses a shorthand
                close_matches = [c for c in ddl_columns if db_col in c or c in db_col]
                findings.append({
                    "status": "MISMATCH",
                    "context": context,
                    "target_table": target_table,
                    "spec_column": mapping["db_column"],
                    "line": mapping["line"],
                    "ddl_columns_available": sorted(ddl_columns),
                    "close_matches": close_matches,
                    "message": f"Spec says '{mapping['db_column']}' but no column '{db_col}' exists in {target_table} DDL"
                })
    
    return findings


def main():
    import argparse
    parser = argparse.ArgumentParser(description="DDL Parity Check")
    parser.add_argument("--spec", required=True, help="Path to spec markdown file")
    parser.add_argument("--migrations", required=True, help="Path to migrations directory")
    args = parser.parse_args()
    
    spec_content = Path(args.spec).read_text(encoding="utf-8")
    ddl_tables = extract_ddl_columns(args.migrations)
    spec_mappings = extract_field_mappings(spec_content, os.path.basename(args.spec))
    
    findings = check_parity(spec_mappings, ddl_tables)
    
    # Summary
    match_count = sum(1 for f in findings if f["status"] == "MATCH")
    jsonb_count = sum(1 for f in findings if f["status"] == "MATCH_JSONB")
    mismatch_count = sum(1 for f in findings if f["status"] == "MISMATCH")
    skip_count = sum(1 for f in findings if f["status"] == "SKIP")
    unresolved_count = sum(1 for f in findings if f["status"] == "UNRESOLVED")
    
    report = {
        "spec_file": os.path.basename(args.spec),
        "migrations_dir": args.migrations,
        "ddl_tables_found": {t: len(cols) for t, cols in ddl_tables.items()},
        "field_mapping_sections": len(spec_mappings),
        "findings": findings,
        "summary": {
            "match": match_count,
            "match_jsonb": jsonb_count,
            "mismatch": mismatch_count,
            "skip": skip_count,
            "unresolved": unresolved_count,
            "gate": "PASS" if mismatch_count == 0 else "FAIL"
        }
    }
    
    print(json.dumps(report, indent=2))
    sys.exit(1 if mismatch_count > 0 else 0)


if __name__ == "__main__":
    main()
