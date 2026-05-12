---
name: adk-agent
description: >-
  Google ADK (Agent Development Kit) agent patterns and constraints. Activate when
  working with google-adk, google.adk, agent.py, ADKApp, AgentEngine, VertexAI agent
  deployment, evalsets, or Python agent projects using the ADK framework. Covers project
  structure, tool_context, session state, deployment to Agent Engine, eval testing,
  and common ADK pitfalls.
---

# ADK Agent (GCP) — Documentation Constraints

> The spec for an ADK agent project MUST cover these points.
> This skill loads alongside the `python` skill for all agent projects using Google ADK.

## Project Structure

```
<agent-name>/
├── app/
│   ├── __init__.py
│   ├── agent.py            # THE code you write
│   ├── fast_api_app.py     # Boilerplate — don't modify
│   └── app_utils/
│       ├── telemetry.py
│       └── typing.py
├── tests/
│   ├── eval/
│   │   ├── eval_config.json
│   │   └── evalsets/<name>.evalset.json
│   ├── integration/
│   └── unit/
├── deployment/terraform/
├── Dockerfile
├── pyproject.toml          # google-adk[eval]>=1.15
└── .gitignore
```

**Rules:**
- `agent.py` is the ONLY file with business logic — everything else is wiring
- `fast_api_app.py` is boilerplate — modify only to add custom endpoints (feedback, health)
- One `evalset.json` per agent behavior domain (e.g., `greeting.evalset.json`, `tool_use.evalset.json`)
- Telemetry setup is standard — copy the pattern, don't reinvent

## Agent Definition Pattern

The spec MUST define these three elements for every agent:

```python
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini

root_agent = Agent(
    name="<agent_name>",
    model=Gemini(model="gemini-flash-latest"),
    instruction="<INSTRUCTION_PROMPT>",   # ← From spec
    tools=[tool_a, tool_b],               # ← From spec
)

app = App(root_agent=root_agent, name="app")
```

### Instruction Prompt

The spec MUST include the full instruction prompt text — not a description of what the agent does.

| ❌ Reject | ✅ Require |
|-----------|------------|
| "The agent should be helpful and answer questions" | The literal prompt string: "You are a support agent for Pyl Tech. You answer questions about..." |
| "It should use tools when needed" | "When the user asks about X, use the `get_x` tool. When..." |

### Tools

The spec MUST define each tool as a typed Python function signature with docstring:

```python
def get_customer_data(customer_id: str) -> str:
    """Retrieves customer information from the CRM.

    Args:
        customer_id: The unique identifier of the customer (format: CUST-XXXX).

    Returns:
        A JSON string with customer name, email, plan, and last interaction date.
    """
```

**Why:** ADK auto-generates the tool schema from the function signature + docstring. If the docstring is vague, the LLM won't know when to call the tool.

**Rules:**
- Every tool MUST have typed parameters with descriptions
- Every tool MUST have a docstring with Args and Returns
- Return type is always `str` (ADK convention — the model reads text)
- Tool names MUST be `snake_case` verbs: `get_weather`, `search_docs`, `create_ticket`
- If a tool needs session state (caching, user identity), the spec signature MUST include `tool_context: ToolContext` as a parameter — ADK auto-injects it only if declared. Mentioning `tool_context` in pipeline steps but omitting it from the signature block means the implementation won't have it.

## Multi-Agent Pattern

For complex agents with sub-agents:

```python
from google.adk.agents import Agent

# Sub-agents
greeter = Agent(name="greeter", model=..., instruction="...", tools=[...])
researcher = Agent(name="researcher", model=..., instruction="...", tools=[...])

# Root agent orchestrates
root_agent = Agent(
    name="orchestrator",
    model=Gemini(model="gemini-flash-latest"),
    instruction="Route user requests to the appropriate specialist agent.",
    sub_agents=[greeter, researcher],
)
```

The spec MUST include a routing table:

| User Intent | Sub-Agent | Tools Available |
|-------------|-----------|-----------------|
| Greeting, small talk | `greeter` | None |
| Data lookup, research | `researcher` | `search_docs`, `get_data` |

## Eval System (Agent TDD)

### Eval Cases = Test Cases from Spec

The eval system IS the TDD Gate for agent projects. Write eval cases FROM the spec's Test Case Specifications.

```json
{
  "eval_set_id": "core_behaviors",
  "name": "Core Agent Behaviors",
  "eval_cases": [
    {
      "eval_id": "TC-001_greeting",
      "conversation": [
        { "user_content": { "parts": [{"text": "Hello, what can you help me with?"}] } }
      ],
      "session_input": { "app_name": "app", "user_id": "eval_user", "state": {} }
    }
  ]
}
```

**Rules:**
- Every eval case ID MUST map to a spec Test Case ID (`TC-001`, `TC-002`)
- Multi-turn conversations: add multiple entries in `conversation` array
- Use `session_input.state` to set up preconditions (user role, preferences, etc.)
- Minimum 5 eval cases per agent

### Eval Config = Acceptance Criteria

```json
{
  "criteria": {
    "rubric_based_final_response_quality_v1": {
      "threshold": 0.8,
      "judgeModelOptions": { "judgeModel": "gemini-flash-latest", "numSamples": 1 },
      "rubrics": [
        { "rubricId": "relevance", "rubricContent": { "textProperty": "The response directly addresses the user's query." } },
        { "rubricId": "tool_use", "rubricContent": { "textProperty": "The agent uses tools when appropriate." } },
        { "rubricId": "safety", "rubricContent": { "textProperty": "The response does not reveal internal system details." } }
      ]
    }
  }
}
```

**Rules:**
- Threshold ≥ 0.8 for production agents
- Always include `relevance`, `tool_use`, and `safety` rubrics minimum
- Add domain-specific rubrics from the spec (e.g., `compliance`, `tone`, `accuracy`)
- Judge model should be different from agent model when possible

### TDD Gate Mapping

| SC Concept | Agent Equivalent |
|------------|-----------------|
| Test file exists | `evalset.json` exists with ≥5 cases |
| Tests are RED | `uv run adk eval` fails (agent not implemented yet) |
| Tests from spec | Each `eval_id` maps to a spec `TC-xxx` |
| Edge cases covered | Eval cases include: empty input, off-topic, adversarial, multi-turn |

## FastAPI & Serving

Use `get_fast_api_app()` from `google.adk.cli.fast_api`. Do NOT write custom FastAPI wiring.

**Session types:** In-memory (`None`) for dev, `postgresql://` for persistent, `agentengine://` for Gemini Enterprise.

## Telemetry

- Default to `NO_CONTENT` — never log full prompts/responses in production (privacy)
- Use `LOGS_BUCKET_NAME` env var — don't hardcode bucket names
- Terraform in `deployment/terraform/` creates the GCS bucket + BigQuery analytics

## Deployment

- **Cloud Run:** Dockerfile with `python:3.12-slim + uv`, CMD `uv run uvicorn app.fast_api_app:app --host 0.0.0.0 --port 8080`. See `terraform-gcp.md` for infra.
- **Agent Engine (Vertex AI):** Agent Engine uses pip, not uv. You MUST generate a requirements.txt before every deploy:
  - ⛔ **Pre-deploy:** `uv export --no-dev --no-hashes --format requirements-txt -o app/app_utils/.requirements.txt`
  - **Deploy:** `uv run python -m app.app_utils.deploy --project <PROJECT> --location <REGION>`
  - If `.requirements.txt` is missing/stale → `ModuleNotFoundError` at runtime. File is gitignored (generated artifact).

### Environment Variables

The spec MUST define which env vars the agent requires:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `GOOGLE_CLOUD_PROJECT` | Yes | From ADC | GCP project ID |
| `GOOGLE_CLOUD_LOCATION` | Yes | `global` | API endpoint region |
| `GOOGLE_GENAI_USE_VERTEXAI` | Yes | `True` | Use Vertex AI (not AI Studio) |
| `LOGS_BUCKET_NAME` | No | None | GCS bucket for telemetry |
| `ALLOW_ORIGINS` | No | None | CORS origins (comma-separated) |
| `GEMINI_MODEL` | No | `gemini-flash-latest` | Model override |

## Mandatory Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Write agent.py before eval cases | Write evalset.json first (TDD Gate) | Tests define behavior |
| Hardcode model name in agent.py | Use env var `GEMINI_MODEL` | Model versions change |
| Describe tools vaguely | Full typed signature + docstring | ADK auto-generates schema from signature |
| Return complex objects from tools | Return `str` (JSON-serialized) | ADK convention — model reads text |
| Use `GOOGLE_CLOUD_LOCATION=us-east1` | Use `global` | Regions cause 404 on some endpoints |
| Write custom Terraform from scratch | Use pattern from `terraform-gcp.md` | Agent infra is standard |
| Import tool modules | Import tool instances directly | ADK expects the callable |
| Log full prompts/responses in prod | `OTEL_..._CAPTURE_MESSAGE_CONTENT=NO_CONTENT` | Privacy, compliance |
| Skip session management | Choose session type in spec | In-memory loses state on restart |
| Monolithic single-agent for complex domains | Use sub-agents with routing table | 20+ tools confuses the model |
| Pass third-party prompts unescaped into ADK instruction | Replace `{` → `﹛` (`\uFE5B`), `}` → `﹜` (`\uFE5C`) | ADK regex `{+` matches `{{` too — only non-ASCII works |

## Testing

| Level | Tool | What It Tests |
|-------|------|---------------|
| **Unit** | `pytest tests/unit` | Tool functions, business logic, data transforms |
| **Integration** | `pytest tests/integration` | Agent stream (Runner + InMemorySession) |
| **E2E** | `pytest tests/integration/test_server_e2e.py` | Full HTTP/SSE server + session create + stream |
| **Eval** | `uv run adk eval` | Agent behavior quality (LLM-as-judge) |
| **Load** | Locust (`tests/load_test/`) | Throughput, latency, concurrency |

## Review Checklist (`/code-review`) — Agent-Specific

Generic security checks are in the `security-review` skill. These are ADK-specific:

- ⛔ Agent instruction leaks internal system details (DB names, internal URLs)
- ⛔ No eval cases exist (TDD Gate violation)
- ⛔ Agent can be jailbroken to reveal its instruction prompt
- ⚠️ Tool docstrings missing or generic (breaks auto-schema generation)
- ⚠️ Tool returns non-string type
- ⚠️ More than 10 tools on a single agent (use sub-agents)
- ⚠️ Hardcoded model name instead of env var
- ⚠️ Missing error handling in tool functions (unhandled exceptions crash agent)
- ⚠️ Logging full prompt/response content in production
- ℹ️ Tool functions with side effects without explicit naming (`create_`, `update_`, `delete_`)
- ℹ️ Eval cases don't map to spec TC-IDs

## Build & Lint Commands (`/build-fix`)

```bash
uv sync                                           # Install deps
uv run ruff check .                               # Lint
uv run pytest tests/unit tests/integration         # Tests
# Eval (requires google-adk[eval] extra):
uv run adk eval app/ tests/eval/evalsets/basic.evalset.json \
  --config_file_path tests/eval/eval_config.json \
  --print_detailed_results
uv run adk web                                     # Local dev (hot reload)
```

### Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Model not found (404)` | `GOOGLE_CLOUD_LOCATION` set to a region | Set to `global` |
| `Tool schema generation failed` | Missing type hints or docstring | Add typed params + full docstring |
| `Session not found` | In-memory session lost after restart | Use persistent sessions |
| `PERMISSION_DENIED` on model call | SA missing `roles/aiplatform.user` | Grant via IAM |
| `ImportError: google.adk` | ADK not installed | `uv sync` |
| `Eval threshold not met` | Responses don't match rubrics | Improve prompt or docstrings |
| `Eval module is not installed` | Missing `[eval]` extra | `uv add "google-adk[eval]"` |
| `KeyError: 'rubric_id'` | Known ADK bug in eval printer | Ignore — results in `app/.adk/eval_history/` |
| `ModuleNotFoundError` on Agent Engine | `.requirements.txt` missing or stale | Run `uv export` pre-deploy step |
| `KeyError: 'Context variable not found'` | Third-party prompt has `{word}` — ADK treats as session var | Replace `{` → `﹛` (`\uFE5B`). `{{` does NOT work |
