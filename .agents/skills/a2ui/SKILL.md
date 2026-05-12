---
name: a2ui
description: A2UI integration rules for ADK agents on Gemini Enterprise. Activate when working with a2ui, a2ui-agent-sdk, SendA2uiToClientToolset, VERSION_0_8, or rich UI agent responses.
---

# A2UI (Agent-to-User Interface) — Integration Rules

> Rules for combining A2UI with Google ADK agents deployed to Gemini Enterprise.
> This rule loads alongside `adk-agent.md` for agents that generate rich UI responses.

## ⛔ Critical: Version Constraint

**Gemini Enterprise only supports A2UI v0.8.** Using v0.9 causes GE to silently ignore all A2UI output.

```python
from a2ui.schema.constants import VERSION_0_8  # ALWAYS use VERSION_0_8 for GE

# ❌ WRONG — GE ignores v0.9 output silently
from a2ui.schema.constants import VERSION_0_9
```

## SDK: `a2ui-agent-sdk`

```
a2ui-agent-sdk >= 0.2.1
a2a-sdk
google-adk[a2a,eval] >= 1.15
```

## Canonical Integration: SendA2uiToClientToolset

The correct way to integrate A2UI with ADK for Gemini Enterprise is `SendA2uiToClientToolset`. This approach:
1. Exposes `send_a2ui_json_to_client` as an LLM-callable tool
2. Injects A2UI schema into instructions automatically (via `process_llm_request` → `append_instructions`)
3. Validates LLM-generated JSON against the catalog
4. Converts output to A2A `DataPart` with `mimeType: application/json+a2ui`

```python
from a2ui.schema.constants import VERSION_0_8
from a2ui.basic_catalog.provider import BasicCatalog
from a2ui.schema.catalog import A2uiCatalog
from a2ui.adk.send_a2ui_to_client_toolset import SendA2uiToClientToolset, A2uiEventConverter

# 1. Build catalog
catalog_config = BasicCatalog.get_config(version=VERSION_0_8)
catalog = A2uiCatalog(config=catalog_config)

# 2. Build toolset
toolset = SendA2uiToClientToolset(
    a2ui_enabled=True,
    a2ui_catalog=catalog,
    a2ui_examples="...",  # A2UI JSON examples for the LLM
)

# 3. Add to agent
root_agent = Agent(
    name="agent",
    model=Gemini(model="gemini-2.5-flash"),
    instruction="...",  # Plain text — NO A2UI schema here
    tools=[tool_a, tool_b, toolset],
)
```

### A2A Executor (required for GE rendering)

For A2UI components to reach Gemini Enterprise as structured A2A parts:

```python
from a2ui.adk.send_a2ui_to_client_toolset import A2uiEventConverter
from google.adk.a2a.executor.config import A2aAgentExecutorConfig

a2a_config = A2aAgentExecutorConfig(
    event_converter=A2uiEventConverter()
)
```

### End-to-End Data Flow

```
LLM calls send_a2ui_json_to_client(a2ui_json="[...]")
  → Tool validates JSON against v0.8 catalog
  → Returns {validated_a2ui_json: [...]}
  → A2uiEventConverter converts FunctionResponse → A2A DataPart (mimeType: application/json+a2ui)
  → Agent Engine wraps in A2A protocol messages
  → GE receives A2A messages → renders A2UI components natively
```

## Instruction Prompt

The agent instruction should be **plain text** — no A2UI schema injection. The toolset injects the schema automatically via `process_llm_request`.

The instruction should tell the LLM to use the `send_a2ui_json_to_client` tool:

```
7. After receiving data from a tool, you MUST use the `send_a2ui_json_to_client` tool
   to display the results using A2UI components.
```

## GE-Supported Components (v0.8)

| Category | Components |
|----------|------------|
| Layout | `Row`, `Column`, `List` |
| Display | `Text`, `Image`, `Icon`, `Divider` |
| Interactive | `Button`, `TextField`, `CheckBox`, `Slider`, `DateTimeInput`, `MultipleChoice` |
| Container | `Card`, `Modal`, `Tabs` |

All components use `BoundValue` for dynamic data: `{"literalString": "..."}` for static or `{"path": "/data/field"}` for bound values.

## Spec Requirements

When the spec includes A2UI integration, it MUST define:

| Section | Content |
|---------|---------|
| **A2UI Version** | Explicit: `VERSION_0_8` (GE constraint) |
| **UI Templates** | Which A2UI components to use for each data type |
| **UI Examples** | Concrete A2UI JSON examples for the `a2ui_examples` parameter |
| **Toolset Config** | `SendA2uiToClientToolset` initialization code |
| **A2A Executor** | `A2uiEventConverter` configuration |
| **Deployment** | `is_a2a: True` in deployment metadata |

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Use A2UI v0.9 with Gemini Enterprise | Use `VERSION_0_8` | GE only supports v0.8; v0.9 output is silently ignored |
| Inject A2UI schema into instruction text manually | Use `SendA2uiToClientToolset` | Toolset handles injection via `append_instructions` (bypasses ADK regex), validates JSON, converts to A2A format |
| Use `A2uiSchemaManager.generate_system_prompt()` + brace escaping | Use `SendA2uiToClientToolset` with `A2uiCatalog` | The Unicode brace escaping workaround is unnecessary with the correct toolset |
| Output A2UI JSON as text in LLM response | Use `send_a2ui_json_to_client` tool call | Text output isn't parsed by GE — only A2A `DataPart` with `application/json+a2ui` renders |
| Set `is_a2a: False` in deployment metadata | Set `is_a2a: True` for A2UI agents | GE requires A2A endpoint to receive structured UI parts |
| Describe UI components vaguely ("show a nice card") | Specify exact component types with properties | LLM needs concrete component names from the v0.8 catalog |
| Skip `validate_examples=True` | Always validate examples | Catches schema mismatches at init time, not runtime |

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| A2UI components don't render in GE | Using v0.9 instead of v0.8 | Switch to `VERSION_0_8` |
| A2UI components don't render in GE | Missing `A2uiEventConverter` | Add to `A2aAgentExecutorConfig` |
| `KeyError: 'Context variable not found: expression'` | Manual prompt injection without escaping | Switch to `SendA2uiToClientToolset` (handles this automatically) |
| Invalid A2UI JSON from LLM | No validation | `SendA2uiToClientToolset` validates against catalog |
| GE shows text instead of UI | A2UI JSON in text response, not tool call | Instruction must direct LLM to use `send_a2ui_json_to_client` tool |
