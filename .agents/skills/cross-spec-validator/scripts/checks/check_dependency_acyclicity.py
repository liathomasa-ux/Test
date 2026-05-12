#!/usr/bin/env python3
"""
Check 6 — Dependency Graph Acyclicity

Detects cycles in spec dependency declarations and validates that the
Master Spec ordering respects the dependency DAG.
"""

import re
import os


def _extract_dependencies(content, spec_name):
    """Extract dependency declarations from a spec.

    Looks for:
    - Depends on: 01_fondations.md, 02_player.md
    - Dépend de: 01_fondations, 03_world
    - Dependencies: [spec1, spec2]
    - **Depends on:** spec1, spec2
    """
    patterns = [
        r'(?i)(?:\*{0,2})(?:depends?\s+on|dépend\s+de|dependencies)(?:\*{0,2})\s*:\s*(.+?)$',
    ]

    deps = set()
    for pattern in patterns:
        for m in re.finditer(pattern, content, re.MULTILINE):
            raw = m.group(1).strip()
            # Extract spec references
            # Match numbered spec names (01_fondations, 02_player.md)
            for d in re.finditer(r'(\d{2}_[\w]+)(?:\.md)?', raw):
                dep_name = d.group(1)
                if not dep_name.endswith('.md'):
                    dep_name += '.md'
                deps.add(dep_name)
            # Match backtick-wrapped references
            for d in re.finditer(r'`([^`]+\.md)`', raw):
                deps.add(d.group(1))

    return deps


def _extract_spec_order(master_content):
    """Extract the intended spec ordering from Master Spec.

    Looks for numbered references to specs in the order they appear.
    Returns: ordered list of spec basenames.
    """
    order = []
    seen = set()
    for m in re.finditer(r'(\d{2}_[\w]+)(?:\.md)?', master_content):
        name = m.group(1)
        if not name.endswith('.md'):
            name += '.md'
        if name not in seen:
            seen.add(name)
            order.append(name)
    return order


def _find_cycles(graph):
    """Find all cycles in a directed graph using DFS.

    Args:
        graph: {node: set of neighbor nodes}

    Returns:
        list of cycles, each cycle is a list of nodes forming the cycle.
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {node: WHITE for node in graph}
    parent = {}
    cycles = []

    def dfs(node, path):
        color[node] = GRAY
        for neighbor in graph.get(node, set()):
            if neighbor not in color:
                color[neighbor] = WHITE
            if color[neighbor] == GRAY:
                # Found cycle — extract it
                cycle_start = path.index(neighbor) if neighbor in path else -1
                if cycle_start >= 0:
                    cycle = path[cycle_start:] + [neighbor]
                    cycles.append(cycle)
            elif color[neighbor] == WHITE:
                dfs(neighbor, path + [neighbor])
        color[node] = BLACK

    for node in graph:
        if color[node] == WHITE:
            dfs(node, [node])

    return cycles


def run(spec_contents, config, master_spec):
    # Build dependency graph
    graph = {}  # {spec_name: set of dependency spec_names}
    specs_with_deps = 0

    for sp, content in spec_contents.items():
        spec_name = os.path.basename(sp)
        deps = _extract_dependencies(content, spec_name)
        if deps:
            specs_with_deps += 1
        graph[spec_name] = deps

    if specs_with_deps == 0:
        return {
            "status": "SKIP", "issue_count": 0, "issues": [],
            "skip_reason": "No `Depends on:` / `Dépend de:` headers found in module specs — check skipped.",
        }

    issues = []

    # Check for cycles
    cycles = _find_cycles(graph)
    for cycle in cycles:
        cycle_str = " → ".join(f"`{c}`" for c in cycle)
        issues.append({
            "summary": f"Dependency cycle detected: {cycle_str}",
            "cycle": cycle,
            "locations": cycle[:-1],  # all specs in the cycle (last is duplicate of first)
            "suggested_fix": "Break the cycle by removing one dependency or restructuring the modules.",
        })

    # Bonus: check that Master Spec ordering respects the DAG
    if master_spec and master_spec in spec_contents:
        master_order = _extract_spec_order(spec_contents[master_spec])
        if master_order:
            # For each spec, check that all its dependencies appear earlier in the order
            order_index = {name: idx for idx, name in enumerate(master_order)}
            for spec_name, deps in graph.items():
                if spec_name not in order_index:
                    continue
                spec_idx = order_index[spec_name]
                for dep in deps:
                    if dep in order_index:
                        dep_idx = order_index[dep]
                        if dep_idx >= spec_idx:
                            issues.append({
                                "summary": (f"`{spec_name}` depends on `{dep}`, but `{dep}` appears "
                                            f"later (or at same position) in Master Spec ordering."),
                                "locations": [spec_name, dep, os.path.basename(master_spec)],
                                "expected": f"`{dep}` should appear before `{spec_name}` in Master Spec",
                                "severity": "WARN",
                                "suggested_fix": (
                                    f"Reorder specs in Master Spec so `{dep}` comes before `{spec_name}`, "
                                    f"or remove the dependency."
                                ),
                            })

    # Verify that declared dependencies point to existing specs
    existing_specs = set(os.path.basename(sp) for sp in spec_contents)
    for spec_name, deps in graph.items():
        for dep in deps:
            if dep not in existing_specs:
                issues.append({
                    "summary": f"`{spec_name}` depends on `{dep}`, but `{dep}` does not exist.",
                    "locations": [spec_name],
                    "suggested_fix": f"Create `{dep}` or fix the dependency reference in `{spec_name}`.",
                })

    status = "FAIL" if issues else "PASS"
    return {
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
        "details": f"Analyzed dependency graph: {specs_with_deps} specs with dependency declarations, "
                   f"{sum(len(d) for d in graph.values())} total edges.",
    }
