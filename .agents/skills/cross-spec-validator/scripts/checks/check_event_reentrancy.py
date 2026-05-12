#!/usr/bin/env python3
"""
Check 4 — Event/Callback Reentrancy

Detects code that emits events directly from inside callback methods connected
to EventBus signals, violating the project's event reentrancy contract.

Only flags callbacks connected to the global EventBus — local signal connections
(e.g., hurtbox.hurt.connect(_on_hurt)) are NOT violations.
"""

import re
import os


def _extract_code_blocks(content):
    return [m.group(1) for m in re.finditer(r'```[^\n]*\n(.*?)```', content, re.DOTALL)]


def _find_reentrancy_contract(spec_contents, config, master_spec):
    """Search for event reentrancy rules in the configured canonical source."""
    contract_path = config.get("canonical", {}).get("events_contract", "")
    search_specs = []

    if contract_path:
        for sp in spec_contents:
            if contract_path in sp or os.path.basename(sp) == os.path.basename(contract_path):
                search_specs.insert(0, sp)
    if master_spec and master_spec in spec_contents:
        if master_spec not in search_specs:
            search_specs.append(master_spec)
    for sp in spec_contents:
        if sp not in search_specs:
            search_specs.append(sp)

    keywords = [
        r'(?i)reentrancy', r'(?i)re-entrancy', r'(?i)event\s+ordering',
        r'(?i)signal\s+contract', r'(?i)synchronization\s+rules',
        r'(?i)no\s+(?:direct\s+)?emit\s+from\s+callback',
        r'(?i)callback\s+safety', r'(?i)event\s+safety',
    ]

    for sp in search_specs:
        content = spec_contents[sp]
        for kw in keywords:
            if re.search(kw, content):
                return {"found": True, "source": os.path.basename(sp), "content": content}

    return {"found": False}


def _extract_eventbus_callbacks(block: str) -> set[str]:
    """Extract callback method names that are connected to EventBus signals.

    Looks for patterns like:
    - EventBus.signal_name.connect(_on_signal)
    - EventBus.signal_name.connect(self._on_signal)
    - EventBus.signal_name.connect(Callable(self, "_on_signal"))

    Returns set of callback function names connected to EventBus.
    """
    eventbus_callbacks = set()

    # Common global event bus names across frameworks
    bus_names = (
        r'EventBus', r'event_bus', r'eventBus', r'EventEmitter',
        r'MessageBus', r'SignalBus', r'EventDispatcher',
    )
    bus_pattern = '|'.join(bus_names)

    patterns = [
        # GDScript: EventBus.signal.connect(_on_xxx)
        rf'(?:{bus_pattern})\.\w+\.connect\(\s*(?:self\.)?(\w+)\s*\)',
        # GDScript: EventBus.signal.connect(Callable(self, "_on_xxx"))
        rf'(?:{bus_pattern})\.\w+\.connect\(\s*Callable\(\s*self\s*,\s*["\'](\w+)["\']\s*\)\s*\)',
        # Python/TS: event_bus.on("signal", self._on_xxx)
        rf'(?:{bus_pattern})\.(?:on|subscribe|listen|add_listener)\(\s*["\']?\w+["\']?\s*,\s*(?:self\.)?(\w+)\s*\)',
        # Java: eventBus.register(this::onXxx)
        rf'(?:{bus_pattern})\.(?:register|subscribe)\(\s*(?:this::)?(\w+)\s*\)',
    ]

    for pattern in patterns:
        for m in re.finditer(pattern, block):
            # Capture from whichever group matched
            for g in m.groups():
                if g:
                    eventbus_callbacks.add(g)

    return eventbus_callbacks


def run(spec_contents, config, master_spec):
    contract = _find_reentrancy_contract(spec_contents, config, master_spec)

    if not contract["found"]:
        return {
            "status": "SKIP", "issue_count": 0, "issues": [],
            "skip_reason": "No event reentrancy contract detected — check skipped.",
        }

    emit_pattern = config.get("patterns", {}).get(
        "event_emit", r'\.(emit|fire|publish|dispatch|notify|trigger|raise_event|send)\('
    )
    deferred_pattern = config.get("patterns", {}).get(
        "event_emit_deferred", r'\.(emit_deferred|call_deferred|defer|enqueue|post|schedule)\('
    )

    # Common global event bus names for emission detection
    bus_names = {"EventBus", "event_bus", "eventBus", "EventEmitter",
                 "MessageBus", "SignalBus", "EventDispatcher"}

    issues = []

    for sp, content in spec_contents.items():
        spec_name = os.path.basename(sp)
        code_blocks = _extract_code_blocks(content)

        for block in code_blocks:
            # Step 1: Identify which callbacks are connected to EventBus
            eventbus_callbacks = _extract_eventbus_callbacks(block)
            if not eventbus_callbacks:
                continue

            # Step 2: Parse the block for those callback functions
            lines = block.split('\n')
            in_eventbus_callback = False
            callback_name = ""
            callback_indent = 0

            for line_num, line in enumerate(lines, 1):
                stripped = line.strip()

                # Detect function declaration (keyword MUST be present — not optional)
                # Branch 1: single-keyword languages (GDScript, Python, Rust, Kotlin, TS)
                # Branch 2: multi-modifier languages (Java, C++, C#): public void x(), private static void x(), etc.
                func_match = re.match(
                    r'\s*(?:'
                    r'(?:func|def|fn|function)\s+'
                    r'|'
                    r'(?:(?:public|private|protected|internal|static|final|virtual|override|abstract|async|synchronized|sealed|void)\s+)+'
                    r')(\w+)\s*\(',
                    line
                )
                if func_match:
                    func_name = func_match.group(1)
                    if func_name in eventbus_callbacks:
                        in_eventbus_callback = True
                        callback_name = func_name
                        callback_indent = len(line) - len(line.lstrip())
                    else:
                        # Entering a different function → exit current callback
                        in_eventbus_callback = False
                        callback_name = ""
                    continue

                # Detect end of callback (dedent to same or lower level + new statement)
                if in_eventbus_callback and stripped:
                    current_indent = len(line) - len(line.lstrip())
                    if current_indent <= callback_indent and not stripped.startswith('#'):
                        if re.match(r'\s*(?:func|def|fn|function|void|private|public|class)', line):
                            in_eventbus_callback = False
                            callback_name = ""

                # Check for EventBus emits inside EventBus callbacks
                if in_eventbus_callback and stripped:
                    if re.search(emit_pattern, line):
                        if not re.search(deferred_pattern, line):
                            # Verify the emit is on the EventBus, not a local signal
                            is_bus_emit = False
                            for bus_name in bus_names:
                                if bus_name in line:
                                    is_bus_emit = True
                                    break
                            if is_bus_emit:
                                issues.append({
                                    "summary": (f"Direct EventBus emit inside EventBus callback "
                                                f"`{callback_name}` in `{spec_name}`."),
                                    "callback": callback_name,
                                    "emit_line": stripped,
                                    "locations": [spec_name],
                                    "expected": "Use deferred emit (emit_deferred_signal, call_deferred, enqueue)",
                                    "actual": f"Direct EventBus emit in EventBus callback `{callback_name}`",
                                    "suggested_fix": (
                                        f"Replace direct EventBus emit with "
                                        f"EventBus.emit_deferred_signal() in `{callback_name}`, "
                                        f"or document why reentrancy is safe here."
                                    ),
                                })

    status = "FAIL" if issues else "PASS"
    return {
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
        "details": f"Reentrancy contract found in {contract.get('source', 'unknown')}. "
                   f"Scanned {len(spec_contents)} specs for EventBus callback emit violations.",
    }
