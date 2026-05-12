#!/usr/bin/env python3
"""
Check 1 — Singleton/Global Consistency

Detects classes used in singleton notation (ClassName.method()) across multiple
specs that are not declared in the canonical global registry.
"""

import re
import os
from collections import defaultdict


def _extract_code_blocks(content: str) -> list[str]:
    """Extract all fenced code block contents from markdown."""
    blocks = []
    for m in re.finditer(r'```[^\n]*\n(.*?)```', content, re.DOTALL):
        blocks.append(m.group(1))
    return blocks


def _extract_global_registry(content: str) -> set[str]:
    """Extract class names from the canonical globals section.

    Looks for autoload tables, singleton lists, DI registrations, etc.
    Handles various formats:
    - Markdown tables with class names
    - Bullet lists with class names
    - Code blocks declaring globals
    """
    globals_set = set()
    if not content:
        return globals_set

    # Pattern: table rows with PascalCase names
    for m in re.finditer(r'\|\s*`?([A-Z][A-Za-z0-9_]+)`?\s*\|', content):
        globals_set.add(m.group(1))

    # Pattern: bullet list items starting with PascalCase
    for m in re.finditer(r'[-*]\s+`?([A-Z][A-Za-z0-9_]+)`?', content):
        globals_set.add(m.group(1))

    # Pattern: autoload/singleton declarations in code
    for m in re.finditer(r'(?:autoload|singleton|@Singleton|@Component)\s*[=(]\s*"?([A-Z][A-Za-z0-9_]+)', content):
        globals_set.add(m.group(1))

    return globals_set


def _is_data_class(class_name: str, all_content: str) -> bool:
    """Heuristic: is this class likely a data/value type (Resource, struct, record)?"""
    data_markers = [
        rf'class\s+{re.escape(class_name)}\s*(?:extends|:)\s*(?:Resource|Object|RefCounted|Struct|Record|Data)',
        rf'(?:dataclass|@dataclass|@Data|record|struct)\s+.*{re.escape(class_name)}',
        rf'{re.escape(class_name)}\s*=\s*(?:dataclass|namedtuple|TypedDict|struct)',
    ]
    for pattern in data_markers:
        if re.search(pattern, all_content):
            return True
    return False


def _is_locally_instantiated(class_name: str, spec_content: str) -> bool:
    """Check if the class is instantiated locally in this spec (var x = ClassName.new() etc)."""
    instantiation_patterns = [
        rf'{re.escape(class_name)}\.new\(',
        rf'{re.escape(class_name)}\(\)',
        rf'new\s+{re.escape(class_name)}\(',
        rf'{re.escape(class_name)}::new\(',
        rf'{re.escape(class_name)}::create\(',
        rf'(?:var|let|const|val)\s+\w+\s*[:=]\s*{re.escape(class_name)}',
    ]
    for pattern in instantiation_patterns:
        if re.search(pattern, spec_content):
            return True
    return False


def run(spec_contents: dict, config: dict, master_spec: str) -> dict:
    """Run singleton consistency check.

    Args:
        spec_contents: {filepath: content} for all specs
        config: loaded config dict
        master_spec: path to master spec file

    Returns:
        {status, issue_count, issues, skip_reason?, details?}
    """
    singleton_pattern = config.get("patterns", {}).get(
        "singleton_call",
        r'\b[A-Z][A-Za-z0-9_]*(?:\.|::|->)[a-z_][a-zA-Z0-9_]*\('
    )

    # Find canonical globals source
    canonical_globals_path = config.get("canonical", {}).get("globals", "")
    globals_content = ""
    if canonical_globals_path:
        for sp, content in spec_contents.items():
            if canonical_globals_path in sp or os.path.basename(sp) == os.path.basename(canonical_globals_path):
                globals_content = content
                break

    # If no canonical source, try master spec
    if not globals_content and master_spec and master_spec in spec_contents:
        globals_content = spec_contents[master_spec]

    declared_globals = _extract_global_registry(globals_content)

    # Extract singleton usages from all code blocks in all specs
    # {class_name: [spec_files_where_used]}
    singleton_usages = defaultdict(set)
    all_content = "\n".join(spec_contents.values())

    for sp, content in spec_contents.items():
        spec_name = os.path.basename(sp)
        code_blocks = _extract_code_blocks(content)
        for block in code_blocks:
            for m in re.finditer(singleton_pattern, block):
                match_text = m.group(0)
                # Extract class name (before the . or :: or ->)
                class_match = re.match(r'([A-Z][A-Za-z0-9_]*)', match_text)
                if class_match:
                    class_name = class_match.group(1)
                    # Skip common false positives: engine/stdlib types
                    # that use static methods but aren't project singletons
                    _SKIP_CLASSES = {
                        # Universal
                        "String", "Array", "Dict", "List", "Map", "Set",
                        "Math", "OS", "JSON", "HTTP", "URL", "Path",
                        "System", "Console", "Object", "Type", "Enum",
                        "File", "Error", "Promise", "Future", "Result",
                        "Collections", "Arrays", "Objects", "Strings",
                        # Godot engine builtins
                        "Vector2", "Vector3", "Color", "Rect2", "Transform2D",
                        "Transform3D", "Basis", "AABB", "Plane", "Quaternion",
                        "FileAccess", "DirAccess", "ResourceLoader", "ResourceSaver",
                        "Engine", "Input", "Time", "Performance",
                        "PhysicsServer2D", "PhysicsServer3D",
                        "RenderingServer", "NavigationServer2D",
                        "DisplayServer", "ClassDB", "ProjectSettings",
                        "CollisionShape2D", "CollisionShape3D",
                        "RayCast2D", "RayCast3D", "Area2D", "Area3D",
                        "Tween", "Timer", "Node", "Node2D", "Node3D",
                        "Sprite2D", "Sprite3D", "AnimationPlayer",
                        "AudioStreamPlayer", "Camera2D", "Camera3D",
                        # Python stdlib
                        "datetime", "Decimal", "Counter", "OrderedDict",
                        # Java/Kotlin
                        "Integer", "Boolean", "Double", "Float", "Long",
                        "StringBuilder", "Optional", "Stream",
                        # Rust
                        "Vec", "Box", "Arc", "Rc", "Mutex", "HashMap",
                        # TypeScript/JS
                        "Date", "RegExp", "Number", "Symbol", "Buffer",
                    }
                    if class_name in _SKIP_CLASSES:
                        continue
                    singleton_usages[class_name].add(spec_name)

    if not singleton_usages:
        return {
            "status": "SKIP",
            "issue_count": 0,
            "issues": [],
            "skip_reason": "No singleton-style calls detected in any spec code blocks.",
        }

    # Check each singleton usage
    issues = []
    for class_name, used_in_specs in sorted(singleton_usages.items()):
        # Only flag if used in 2+ specs (single-spec usage might be local)
        if len(used_in_specs) < 2:
            continue

        # Check 1: declared in canonical globals
        if class_name in declared_globals:
            continue

        # Check 2: is a data/value type
        if _is_data_class(class_name, all_content):
            continue

        # Check 3: locally instantiated in every spec that uses it
        all_local = True
        for sp, content in spec_contents.items():
            spec_name = os.path.basename(sp)
            if spec_name in used_in_specs:
                if not _is_locally_instantiated(class_name, content):
                    all_local = False
                    break
        if all_local:
            continue

        # FAIL
        canonical_source = canonical_globals_path or (
            os.path.basename(master_spec) if master_spec else "no canonical source configured"
        )
        issues.append({
            "summary": f"`{class_name}` used as singleton in {len(used_in_specs)} specs but not declared globally.",
            "class_name": class_name,
            "locations": sorted(used_in_specs),
            "expected": f"Declared in canonical global registry ({canonical_source})",
            "suggested_fix": (
                f"Add `{class_name}` to the global registry in {canonical_source}, "
                f"OR refactor calls to use composition/dependency injection."
            ),
        })

    status = "FAIL" if issues else "PASS"
    return {
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
        "details": f"Checked {len(singleton_usages)} singleton-style classes across {len(spec_contents)} specs. "
                   f"{len(declared_globals)} globals declared in canonical registry.",
    }
