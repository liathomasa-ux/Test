#!/usr/bin/env python3
"""
config_loader.py — Load and bootstrap cross-spec validator configuration.

Handles YAML config loading, language auto-detection, and default bootstrapping.
"""

import os
from pathlib import Path


# Default patterns for mixed/unknown language
DEFAULT_PATTERNS = {
    "singleton_call": r'\b[A-Z][A-Za-z0-9_]*(?:\.|::|->)[a-z_][a-zA-Z0-9_]*\(',
    "callback_naming": r'(_on_|on_|handle_|.*Handler|.*Listener|.*Callback)',
    "event_emit": r'\.(emit|fire|publish|dispatch|notify|trigger|raise_event|send)\(',
    "event_emit_deferred": r'\.(emit_deferred|call_deferred|defer|enqueue|post|schedule)\(',
    "constant_ref": r'\b[A-Z][A-Z_0-9]{2,}\b',
    "constant_decl": r'(?:const|final|static\s+final|#define|let|var)\s+([A-Z][A-Z_0-9]{2,})\s*[=:]',
    "class_decl": r'(?:class|struct|interface|enum)\s+([A-Z][A-Za-z0-9_]*)',
}

# Language-specific pattern overrides
LANGUAGE_PATTERNS = {
    "gdscript": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|emit_signal)\(',
        "event_emit_deferred": r'\.(emit_deferred|call_deferred)\(',
        "constant_decl": r'(?:const|enum)\s+([A-Z][A-Z_0-9]{2,})\s*[=:]',
    },
    "rust": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*::[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|publish|send|dispatch)\(',
        "constant_decl": r'(?:const|static)\s+([A-Z][A-Z_0-9]{2,})\s*:',
    },
    "java": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(fire|publish|dispatch|emit|notify|send)\(',
        "constant_decl": r'(?:static\s+final|final\s+static)\s+\w+\s+([A-Z][A-Z_0-9]{2,})\s*=',
    },
    "typescript": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|fire|publish|dispatch|trigger|send)\(',
        "constant_decl": r'(?:const|export\s+const)\s+([A-Z][A-Z_0-9]{2,})\s*[=:]',
    },
    "python": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|fire|publish|dispatch|send|notify)\(',
        "constant_decl": r'^([A-Z][A-Z_0-9]{2,})\s*[=:]',
    },
    "cpp": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*(?:::|->|\.|::Get\(\)\.)[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|fire|publish|dispatch|notify|send|raise)\(',
        "constant_decl": r'(?:const(?:expr)?|#define|static\s+const)\s+(?:\w+\s+)?([A-Z][A-Z_0-9]{2,})',
    },
    "go": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[A-Z][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(Emit|Fire|Publish|Dispatch|Send|Notify)\(',
        "constant_decl": r'(?:const\s+)([A-Z][A-Za-z0-9_]*)\s*=',
    },
    "php": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*(?:::|->)[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'(?:->|::)(emit|fire|publish|dispatch|trigger)\(',
        "constant_decl": r'(?:const|define\()\s*[\'"]?([A-Z][A-Z_0-9]{2,})',
    },
    "swift": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.shared\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(post|send|emit|fire|publish|notify)\(',
        "event_emit_deferred": r'DispatchQueue\.main\.async\s*\{',
        "constant_decl": r'(?:static\s+let|let)\s+([A-Z][A-Za-z0-9_]*)\s*[=:]',
    },
    "kotlin": {
        "singleton_call": r'\b[A-Z][A-Za-z0-9_]*\.[a-z_][a-zA-Z0-9_]*\(',
        "event_emit": r'\.(emit|fire|publish|dispatch|send|post|tryEmit)\(',
        "event_emit_deferred": r'(?:launch|async|withContext)\s*[({]',
        "constant_decl": r'(?:const\s+val|val|companion\s+object)\s+([A-Z][A-Z_0-9]{2,})\s*[=:]',
    },
    "terraform": {
        "singleton_call": r'\b(?:module|resource|data)\.[a-z_][a-zA-Z0-9_]*\.',
        "event_emit": r'$^',
        "event_emit_deferred": r'$^',
        "constant_decl": r'(?:variable|locals|output)\s+"([A-Z][A-Z_0-9]{2,})"',
    },
}

DEFAULT_CANONICAL = {
    "globals": "",
    "constants": "",
    "bitfields": "",
    "events_contract": "",
}

DEFAULT_CRITICAL_MAPPINGS = [
    "collision layers",
    "permission bits",
    "status codes",
    "error codes",
    "layer",
    "mask",
]

# Language detection markers
LANGUAGE_MARKERS = {
    "project.godot": "gdscript",
    "Cargo.toml": "rust",
    "composer.json": "php",
    "go.mod": "go",
    "pom.xml": "java",
    "build.gradle": "java",
    "build.gradle.kts": "kotlin",
    "CMakeLists.txt": "cpp",
    "pyproject.toml": "python",
    "requirements.txt": "python",
    "setup.py": "python",
    "package.json": "typescript",
    "tsconfig.json": "typescript",
    "Package.swift": "swift",
    "main.tf": "terraform",
}


def detect_language(project_root: str = ".") -> str:
    """Detect project language from marker files."""
    root = Path(project_root)
    for marker, lang in LANGUAGE_MARKERS.items():
        if (root / marker).exists():
            return lang
    return "mixed"


def load_config(config_path: str) -> dict:
    """Load config from YAML file, with fallback to defaults."""
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            raw = yaml.safe_load(f) or {}
    except ImportError:
        # No PyYAML — try JSON-like subset
        import json
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                raw = json.load(f)
        except Exception:
            raw = {}
    except Exception:
        raw = {}

    return _merge_defaults(raw)


def bootstrap_config(language: str = "mixed") -> dict:
    """Create a default config for the given language."""
    patterns = dict(DEFAULT_PATTERNS)
    if language in LANGUAGE_PATTERNS:
        patterns.update(LANGUAGE_PATTERNS[language])

    return {
        "language": language,
        "spec_root": "docs/specs/",
        "master_spec": "docs/specs/00_MASTER.md",
        "patterns": patterns,
        "canonical": dict(DEFAULT_CANONICAL),
        "critical_mappings": list(DEFAULT_CRITICAL_MAPPINGS),
    }


def _merge_defaults(raw: dict) -> dict:
    """Merge user config with defaults, filling missing keys."""
    lang = raw.get("language", "auto")
    if lang == "auto":
        lang = detect_language(".")

    # Start with defaults for the detected language
    base_patterns = dict(DEFAULT_PATTERNS)
    if lang in LANGUAGE_PATTERNS:
        base_patterns.update(LANGUAGE_PATTERNS[lang])

    # User patterns override
    user_patterns = raw.get("patterns", {})
    base_patterns.update(user_patterns)

    # Apply language_overrides if present
    overrides = raw.get("language_overrides", {})
    if lang in overrides:
        base_patterns.update(overrides[lang])

    canonical = dict(DEFAULT_CANONICAL)
    canonical.update(raw.get("canonical", {}))

    return {
        "language": lang,
        "spec_root": raw.get("spec_root", "docs/specs/"),
        "master_spec": raw.get("master_spec", "docs/specs/00_MASTER.md"),
        "patterns": base_patterns,
        "canonical": canonical,
        "critical_mappings": raw.get("critical_mappings", list(DEFAULT_CRITICAL_MAPPINGS)),
    }
