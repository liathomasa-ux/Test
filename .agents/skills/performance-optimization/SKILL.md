---
name: performance-optimization
description: Diagnose and fix performance problems across frontend, backend, and database layers. Activate when the user says anything is "slow", "laggy", "takes forever", "needs to be faster", has high latency, poor Core Web Vitals, slow queries, memory leaks, large bundle sizes, or wants to optimize response times, reduce load times, profile code, analyze flamegraphs, set performance budgets, or investigate regressions. Also activate during BUILD when the spec includes performance requirements (SLAs, load time budgets, throughput targets), or during VERIFY when profiling reveals bottlenecks. Covers Go, Python, Rust, TypeScript/Node, Java, and database profiling.
---

# Performance Optimization

Performance work without measurement is superstition. Profile first, identify the actual bottleneck, fix it, measure again. The goal is to optimize what measurements prove matters — not what feels slow.

> **SC Integration:** Invoked from ⚡ BUILD when the spec includes performance requirements, or from 🔍 VERIFY when regressions are detected. Performance targets belong in the spec first — this skill provides the diagnostic and fix workflow.

## The Optimization Loop

```
1. MEASURE   → Establish baseline with real numbers
2. DIAGNOSE  → Find the actual bottleneck (not the assumed one)
3. FIX       → Address the specific bottleneck with the smallest change
4. VERIFY    → Measure again — improvement must be quantified
5. GUARD     → Prevent regression with budgets, tests, or monitoring
```

Every step produces evidence. "It feels faster" is not evidence.

---

## Step 1: Measure — Establish Baseline

You need numbers before you touch anything. What you measure depends on what's slow.

### Frontend (Browser)

| Tool | What it measures | When to use |
|------|-----------------|-------------|
| Chrome DevTools → Performance tab | Frame-by-frame rendering, main thread, long tasks | Diagnosing interaction jank and rendering bottlenecks |
| Lighthouse (DevTools or CI) | LCP, INP, CLS, bundle analysis | Synthetic baseline in controlled conditions |
| `web-vitals` library (RUM) | Real-user LCP, INP, CLS | Validating fixes improve actual user experience |
| Network waterfall (DevTools) | TTFB, resource load order, blocking chains | Diagnosing slow page loads |

```javascript
// RUM baseline — add to your app entry point
import { onLCP, onINP, onCLS } from 'web-vitals';
onLCP(metric => console.log('LCP:', metric.value, 'ms'));
onINP(metric => console.log('INP:', metric.value, 'ms'));
onCLS(metric => console.log('CLS:', metric.value));
```

**Core Web Vitals targets:**

| Metric | Good | Needs Work | Poor |
|--------|------|------------|------|
| **LCP** (Largest Contentful Paint) | ≤ 2.5s | ≤ 4.0s | > 4.0s |
| **INP** (Interaction to Next Paint) | ≤ 200ms | ≤ 500ms | > 500ms |
| **CLS** (Cumulative Layout Shift) | ≤ 0.1 | ≤ 0.25 | > 0.25 |

### Backend (API / Server)

```javascript
// Structured timing — wrap the operation, log the duration
const start = performance.now();
const result = await operation();
const ms = performance.now() - start;
logger.info({ duration_ms: ms, operation: 'fetchUsers', status: 'ok' });
```

**Key backend metrics:** p50/p95/p99 latency, throughput (req/s), error rate under load, memory usage trend, CPU utilization.

### Language-Specific Profiling

Use the right profiler for the language. Flamegraphs are the universal visualization — they show where CPU time actually goes.

| Language | Profiler | Command | Output |
|----------|----------|---------|--------|
| **Go** | `pprof` | `go tool pprof -http=:6060 cpu.prof` | Interactive flamegraph in browser |
| **Python** | `py-spy` | `py-spy record -o profile.svg -- python app.py` | SVG flamegraph (attaches to running process too) |
| **Rust** | `cargo-flamegraph` | `cargo flamegraph -- ./target/release/app` | SVG flamegraph (uses `perf` on Linux) |
| **Node.js** | `--prof` + `0x` | `node --prof app.js` then `0x` or `clinic flame` | Flamegraph |
| **Java** | async-profiler | `asprof -d 30 -f profile.html <pid>` | Interactive flamegraph |

**Go — live service profiling:**
```go
import _ "net/http/pprof" // exposes /debug/pprof/ endpoints

// Then: curl http://localhost:6060/debug/pprof/profile?seconds=30 > cpu.prof
// Then: go tool pprof -http=:8080 cpu.prof
```

**Python — attach to running process (no code change):**
```bash
py-spy top --pid <PID>              # live top-like view
py-spy record --pid <PID> -o out.svg  # flamegraph of running process
```

**Rust — build release with debug symbols for readable flamegraphs:**
```toml
# Cargo.toml
[profile.release]
debug = true
```

### Database Profiling

```sql
-- PostgreSQL: analyze query execution plan
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) SELECT ...;

-- Look for: Seq Scan (missing index), Nested Loop (N+1 join), high actual rows vs estimated

-- Enable slow query logging
-- postgresql.conf: log_min_duration_statement = 100  (log queries > 100ms)
```

```sql
-- MySQL: analyze query
EXPLAIN ANALYZE SELECT ...;
-- Check: SHOW GLOBAL STATUS LIKE 'Slow_queries';
```

---

## Step 2: Diagnose — Find the Bottleneck

Use the symptom to navigate to the right diagnostic. Don't guess — follow the tree.

```
What is slow?
│
├── Page load (first visit)
│   ├── Large JS bundle? → Bundle analyzer (webpack-bundle-analyzer, source-map-explorer)
│   ├── Slow server response (high TTFB)?
│   │   ├── DNS/TLS overhead → preconnect, HTTP/2, edge deployment
│   │   └── Server processing → Profile backend (see language table above)
│   ├── Render-blocking CSS/JS? → Network waterfall, defer/async scripts
│   └── Large images/fonts? → Responsive images, AVIF/WebP, font-display: swap
│
├── Interaction sluggish (high INP)
│   ├── Long task on click? → DevTools Performance → break up with yield()
│   ├── Too many re-renders? → React DevTools Profiler, check stable refs
│   ├── Heavy third-party script? → Defer analytics/chat until after interaction
│   └── Animation jank? → Check forced reflows, layout thrashing
│
├── API endpoint slow
│   ├── Single endpoint? → Profile the handler, check DB queries (EXPLAIN)
│   ├── All endpoints? → Connection pool exhaustion, memory pressure, CPU
│   ├── Intermittent? → Lock contention, GC pauses, external service timeouts
│   └── High p99 but ok p50? → Tail latency — check outlier queries, cold caches
│
├── Database slow
│   ├── Specific query? → EXPLAIN ANALYZE, check missing indexes
│   ├── Write-heavy? → Check lock contention, WAL pressure, batch inserts
│   └── Growing slowly? → Table bloat, missing VACUUM, index fragmentation
│
└── Memory issue
    ├── Growing over time? → Heap profiler (pprof heap, heaptrack, memray)
    ├── Spike on specific request? → Unbounded data fetch, missing pagination
    └── OOM kills? → Check container limits vs actual usage
```

---

## Step 3: Fix — Address the Bottleneck

### Common Anti-Patterns by Layer

**Frontend:**

| Anti-Pattern | Symptom | Fix |
|---|---|---|
| Monolithic JS bundle | Slow first load, high LCP | Code splitting with dynamic `import()`, route-based chunks |
| Render-blocking resources | High LCP, blank screen | `defer`/`async` scripts, inline critical CSS, `preload` key resources |
| Unoptimized images | Slow LCP, high bandwidth | `<img srcset>`, `loading="lazy"`, AVIF/WebP, explicit `width`/`height` |
| Layout shifts | High CLS | Explicit dimensions on media, `font-display: swap` with `size-adjust` |
| Heavy event handlers | High INP | Break long tasks with `scheduler.yield()` or `setTimeout(0)`, use Web Workers |
| Unnecessary re-renders | Sluggish interactions | Stable references, memoize only where measured (not everywhere) |
| Third-party script bloat | Slow INP, high TBT | Defer non-essential scripts, use `loading="lazy"` on iframes |

**Backend / API:**

| Anti-Pattern | Symptom | Fix |
|---|---|---|
| N+1 queries | Many DB round-trips per request | Eager loading, JOINs, DataLoader batching |
| Unbounded data fetch | Memory spikes, slow responses | Cursor-based pagination, LIMIT, streaming |
| Missing caching | Repeated expensive computation | TTL cache (Redis/in-memory) for read-heavy data, HTTP `Cache-Control` |
| Synchronous blocking | Thread starvation, high latency | Async I/O, offload CPU-heavy work to worker pool/queue |
| No connection pooling | Connection churn, high latency | Use connection pool (pgx pool, HikariCP, SQLAlchemy pool) |
| Serializing independent calls | Unnecessary latency | `Promise.all` / `errgroup` / `asyncio.gather` for independent fetches |
| Missing timeouts | Cascading failures from slow deps | Set timeouts on all external calls (HTTP, DB, cache) |

**Database:**

| Anti-Pattern | Symptom | Fix |
|---|---|---|
| Missing index on filter column | Seq Scan in EXPLAIN | `CREATE INDEX` on columns in WHERE/JOIN/ORDER BY |
| `SELECT *` | Unnecessary data transfer | Select only needed columns |
| Missing composite index | Index scan + filter | Composite index matching the query's filter + sort |
| No query parameterization | Plan cache misses | Use prepared statements / parameterized queries |
| Large table without partitioning | Slow scans, index bloat | Range/hash partitioning on high-cardinality column |

---

## Step 4: Verify — Confirm Improvement

1. Re-run the exact same measurement from Step 1 (same tool, same conditions)
2. Compare before/after numbers side by side
3. If no measurable improvement → **revert** (the change added complexity without benefit)
4. If improvement exists → document the delta in the commit message

```
BEFORE: /api/users p95 = 420ms, LCP = 3.8s
AFTER:  /api/users p95 = 85ms,  LCP = 2.1s
FIX:    Added composite index on (tenant_id, created_at)
```

---

## Step 5: Guard — Prevent Regression

Performance fixes without regression guards get undone within weeks.

**Performance budgets (enforce in CI):**

```
JavaScript bundle:    < 200KB gzipped (initial load)
CSS:                  < 50KB gzipped
Images:               < 200KB per above-the-fold image
Fonts:                < 100KB total (prefer variable fonts)
API response time:    < 200ms (p95)
Time to Interactive:  < 3.5s on simulated 4G
Lighthouse score:     ≥ 90
```

**CI enforcement:**
```bash
# Bundle size
npx bundlesize --config bundlesize.config.json

# Lighthouse CI
npx lhci autorun

# Custom API benchmark
k6 run --vus 50 --duration 30s benchmark.js
```

**Monitoring:** Add alerting on the metric you fixed. If p95 latency was the problem, alert when it exceeds the new baseline by 20%.

---

## Output Format

After completing an optimization cycle, document what you did:

```
PERFORMANCE OPTIMIZATION REPORT
================================
Target:     [what was slow — endpoint, page, query]
Baseline:   [before numbers with tool used]
Bottleneck: [what EXPLAIN/profiler/flamegraph revealed]
Fix:        [what you changed]
Result:     [after numbers with same tool]
Guard:      [budget/alert/test added to prevent regression]
```

---

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "We'll optimize later" | Anti-patterns compound. Fix N+1 queries and missing indexes now — defer micro-optimizations. |
| "It's fast on my machine" | Your machine has 32GB RAM and SSD. Profile on representative hardware and network conditions. |
| "This optimization is obvious" | If you didn't measure, you don't know. The flamegraph often reveals a different bottleneck than the one you assumed. |
| "Users won't notice 100ms" | Research shows 100ms delays measurably impact conversion rates and user satisfaction. |
| "React.memo everywhere will fix it" | Memoization has a cost (comparison overhead, memory). Measure first — most components don't benefit. |
| "The ORM handles query optimization" | ORMs generate queries. They don't add indexes, fix N+1s, or optimize execution plans. Run EXPLAIN. |
| "I'll add an index on every column" | Over-indexing slows writes and wastes storage. Index what the query actually filters/sorts on. |

## Red Flags

- Optimization without profiling data to justify it
- N+1 query patterns in any data fetching code
- List endpoints without pagination
- Images without explicit dimensions, lazy loading, or responsive sizes
- Bundle size growing without review
- No performance monitoring in production
- `React.memo` / `useMemo` applied everywhere without measurement
- Missing timeouts on external HTTP/DB/cache calls
- `SELECT *` in production queries
- No EXPLAIN ANALYZE run on slow queries

## Verification Checklist

After any performance-related change:

- [ ] Before and after measurements exist (specific numbers, same tool)
- [ ] The specific bottleneck was identified by profiling (not assumed)
- [ ] Core Web Vitals within "Good" thresholds (if frontend)
- [ ] API response times within SLA (if backend)
- [ ] Bundle size hasn't increased (if frontend)
- [ ] No N+1 queries in new data fetching code
- [ ] Performance budget passes in CI (if configured)
- [ ] Regression guard added (budget, alert, or benchmark test)
- [ ] Existing tests still pass (optimization didn't break behavior)
