---
name: mcp-ge
description: >-
  MCP server deployment patterns for Gemini Enterprise Agent Designer. Activate when
  building or deploying MCP servers (Model Context Protocol), working with mcp.Server,
  mcpserver, discoveryengine, Agent Designer data stores, or custom tool connectors
  for Gemini Enterprise. Covers org policy, transport (StreamableHTTP), Cloud Run
  deployment, OAuth patterns, identity resolution, and production-validated behaviors.
---

# MCP Servers for Gemini Enterprise (GE)

> Best practices for building and deploying custom MCP servers for Gemini Enterprise Agent Designer.
> Language-agnostic — applies to any MCP SDK (Go, Python, TypeScript, etc.).
> Production-validated. Items marked ⚠️ should be re-tested as GE evolves.

---

## Prerequisites

### 1. Org Policy Override

GCP orgs block custom MCP connectors by default. Before creating a data store:

```yaml
# policy.yaml
name: projects/<PROJECT>/policies/discoveryengine.managed.disableCustomMcpServerConnector
spec:
  rules:
    - enforce: false
```

```bash
gcloud org-policies set-policy policy.yaml --project=<PROJECT>
```

Requires: `orgpolicy.policy.set` permission on the project.

### 2. GE Data Store Configuration

| Field | Value |
|-------|-------|
| MCP Server URL | `https://<cloud-run-url>/mcp` |
| Authorization URL | `https://<cloud-run-url>/authorize` |
| Token URL | `https://<cloud-run-url>/token` |
| Scopes | `openid email` |

> `/callback` is the server's own endpoint for the Google→MCP leg of the double-OAuth flow. It is NOT configured in GE — it must be publicly accessible without auth middleware.

### 3. Required Environment Variables

| Var | Required | Description |
|-----|----------|-------------|
| `SERVER_BASE_URL` | ✅ | Public HTTPS URL of the server. Used to construct the Google OAuth callback URL (`{SERVER_BASE_URL}/callback`). If wrong or missing, the entire OAuth flow breaks silently. |

> Additional env vars depend on the backend (API tokens, Google OAuth client credentials, etc.). See the project's `.env.example`.

---

## Constraints

### 1. ⚠️ No Meta-Tool Indirection

**Status:** ⚠️ Re-test periodically — GE may support indirection in future releases.

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Lazy MCP pattern (meta-tools like `get_tools_in_category` + `execute_tool`) | Register all tools directly on the MCP server | GE treats each tool call as a visible step with user confirmation. Meta-tools multiply steps. |

**Threshold:** < 20 tools → always direct registration. > 20 tools → use semantic prefixes (`hr_get_leave_balance`, `hr_get_absences`) rather than meta-tool indirection.

### 2. StreamableHTTP Only

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| SSE transport, stdio transport, WebSocket | StreamableHTTP handler | GE only supports StreamableHTTP. All other transports are silently ignored. |

### 3. OAuth Must Support refresh_token

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| JWT with TTL < 24h without refresh | JWT TTL ≥ 24h + `grant_type=refresh_token` | GE sessions run hours to days. Short JWTs cause 401s. GE does NOT re-authenticate on 401 — user gets a generic error with no recovery path. |

**Token endpoint must handle two grant types:**
```
POST /token
  grant_type=authorization_code → issue JWT + refresh_token
  grant_type=refresh_token      → issue new JWT (same email claim)
```

Refresh tokens: stored server-side, long-lived (no expiration for PoC, rotated on use for production).

**Production-validated:** 3 token refreshes observed over 5 hours in Cloud Run logs. GE calls `/token` with `grant_type=refresh_token` autonomously when the JWT approaches expiration. No user interaction required.

### 4. OAuth Redirect URI — Exact Match

GE uses a fixed callback URL. Validate **exact match**, never prefix:

```
redirect_uri == "https://vertexaisearch.cloud.google.com/oauth-redirect"
```

Use timing-safe string comparison for `client_secret` validation.

### 5. Data Store Caches tools/list

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Expect GE to auto-refresh tools after redeploying | Delete and recreate the MCP data store in GE after tool schema changes | GE caches `tools/list` at data store creation time. |

**When to recreate:**
- ✅ Tool renamed or removed → **must recreate**
- ✅ Tool input schema changed → **must recreate**
- ⚠️ New tool added → may work without recreation (test first)
- ❌ Tool handler logic changed (same schema) → no recreation needed

### 6. Tool Description Language

GE's LLM reads tool descriptions to decide which tool to call. Write descriptions in the **user's language**:

```
✅ Good — tool description is concrete and complete
name:        "get_leave_summary"
description: "Complete summary: leave balances + absences taken this year + upcoming leave"

❌ Bad — description is vague and unhelpful for routing
name:        "get_leave_summary"
description: "Get leave data"
```

### 7. Identity Resolution — Zero-Parameter Pattern

The user should never need to provide their email or ID. The MCP server resolves identity from the OAuth bearer token:

```
GE user → OAuth flow → JWT with email claim → middleware extracts email → tool uses email
```

**Implementation pattern (pseudocode):**
```
function handle_tool(context, request):
    email = email_from_context(context)   // from JWT middleware, NOT from tool params
    // ... use email to query backend
```

### 8. Double-OAuth for Identity Resolution

When the MCP server needs to know **who** the user is (not just that they're authenticated), use a double-OAuth pattern: the server acts as both an OAuth **server** (for GE) and an OAuth **client** (for Google).

```
GE "Se connecter"
  → GET /authorize          (GE → MCP server)
    → 302 Google OAuth      (MCP server → accounts.google.com)
      → User consent        (auto if same Google Workspace org)
        → GET /callback     (Google → MCP server — NOT a GE endpoint)
          → Exchange code → Google access_token
          → GET userinfo → { email }
          → Verify email exists in backend (optional but recommended)
          → Generate our auth code with verified email
          → 302 redirect_uri  (MCP server → GE)
  → POST /token             (GE → MCP server)
    → Exchange our code → JWT with email claim + refresh_token
```

**When to use:** When tools need to act on behalf of a specific user (e.g. "my leave balance"), not just serve global data.

**Endpoint auth rules:**
- `/authorize`, `/callback`, `/token` → NO Bearer auth middleware (they ARE the auth flow)
- `/mcp` → Protected by Bearer auth middleware
- `/callback` must be publicly accessible (Google redirects to it)

### 9. In-Memory OAuth State and Scaling

Auth codes, pending states, and refresh tokens stored in-memory constrain horizontal scaling:

| Scenario | Impact |
|----------|--------|
| `max-instances=1` | ✅ No issues — all state in one process |
| `max-instances=2` | ⚠️ PoC-acceptable — 24h JWT means auth code exchange is rare |
| `max-instances>2` or production | ❌ Use external store (Redis/Firestore/Cloud SQL) for token storage |

**Deploy setting:** `--min-instances=1 --max-instances=2` for PoC. Document the scaling limitation if shipping to production.

---

## Architecture Template

```
┌──────────────┐    POST /mcp     ┌──────────────────┐    REST API    ┌─────────────┐
│ Gemini       │ ───(Bearer JWT)──▶│ MCP Server       │ ──────────────▶│ Backend     │
│ Enterprise   │                  │ (Cloud Run)       │               │ (API)       │
│              │ OAuth flow       │                   │               │             │
│              │──/authorize──────▶│ OAuth proxy       │               │             │
│              │                  │   ↓ 302 Google    │               │             │
│              │                  │   ↓ /callback     │──Google OAuth─▶│             │
│              │◀─302 code+state──│   ↓ verify backend│               │             │
│              │──POST /token────▶│ /token (JWT+RT)   │               │             │
└──────────────┘                  └──────────────────┘               └─────────────┘
```

---

## Deploy Checklist

- [ ] Org policy overridden (`disableCustomMcpServerConnector`)
- [ ] `SERVER_BASE_URL` set to public HTTPS URL
- [ ] OAuth `redirect_uri` validated with exact match against GE callback URL
- [ ] `client_secret` validated with timing-safe comparison
- [ ] `/token` supports both `authorization_code` and `refresh_token` grant types
- [ ] JWT TTL ≥ 24h
- [ ] All tools registered directly (no meta-tool indirection)
- [ ] Tool descriptions written in the end-user's language
- [ ] Tools use zero-parameter identity (email from JWT, not from params)
- [ ] `/callback` endpoint accessible without auth middleware
- [ ] Data store created/recreated in GE after tool schema finalized
- [ ] `--min-instances=1` (avoids cold start on first MCP call)
- [ ] `--max-instances` set with awareness of in-memory state (see Constraint #9)
- [ ] Health check endpoint (e.g. `/health`) for Cloud Run
- [ ] Minimal container image (distroless or slim base)
- [ ] `.gitignore` uses anchored patterns (e.g. `/server`, `/dist`) — see Build Context below

---

## Common Production Issues

### Build Context Exclusion

`gcloud builds submit` uses `.gitignore` as `.gcloudignore` by default. Unanchored patterns can exclude source directories from the build context:

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Unanchored binary names in `.gitignore` (`server`, `dist`) | Anchored patterns (`/server`, `/dist`) or explicit `.gcloudignore` | Unanchored patterns match subdirectories (e.g. `cmd/server/`) |

### Truncated Response Warnings (Expected)

Cloud Run logs will show:
```
WARNING: Truncated response body. Usually implies that the request timed out
```

This is **expected** with StreamableHTTP. The MCP SDK opens SSE streams for notifications that Cloud Run cuts at the request timeout. It does NOT indicate a failure.

### Silent Render Gaps

Occasionally, GE's chat UI shows no response text even though the tool call succeeded (visible in DevTools: `state: "SUCCEEDED"`). The tool returned data, GE received it, but the LLM didn't produce a formatted response.

**Workaround:** Refresh the page and retry. This is a GE-side issue, not a server issue.

### Garbled OAuth Parameters

Some browsers/extensions rewrite URL query parameters. This causes 400 errors on `/authorize` or `/callback` with nonsensical values. These 400s are **correct rejections**. Retry in an incognito window.
