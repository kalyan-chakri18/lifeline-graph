# LIFELINE GRAPH — Enterprise Supply Chain Resilience & Recovery Platform

> **"WHEN SUPPLY CHAINS BREAK, BUSINESS SHOULDN'T."**  
> *Know every dependency. Verify every alternative. Coordinate every recovery.*

[![Live Demo](https://img.shields.io/badge/Live%20Site-lifeline--graph.onrender.com-10B981?style=for-the-badge)](https://lifeline-graph.onrender.com)
[![Presentation](https://img.shields.io/badge/Deck-14--Slide%20PPTX-3B82F6?style=for-the-badge)](https://github.com/kalyan-chakri18/lifeline-graph/raw/main/docs/LIFELINE_GRAPH_Enterprise_Presentation.pptx)
[![Version](https://img.shields.io/badge/Release-v4.2-22D3EE?style=for-the-badge)](https://github.com/kalyan-chakri18/lifeline-graph)
[![Runtime](https://img.shields.io/badge/Python-3.10%2B%20Zero--Dep%20Stdlib-F59E0B?style=for-the-badge)](./Dockerfile)

---

## Live Links & Resources

| Resource | Link |
|---|---|
| **Live Web Application** | [https://lifeline-graph.onrender.com](https://lifeline-graph.onrender.com) |
| **GitHub Repository** | [https://github.com/kalyan-chakri18/lifeline-graph](https://github.com/kalyan-chakri18/lifeline-graph) |
| **Executive Presentation (`.pptx`, 14 slides)** | [Download LIFELINE_GRAPH_Enterprise_Presentation.pptx](https://github.com/kalyan-chakri18/lifeline-graph/raw/main/docs/LIFELINE_GRAPH_Enterprise_Presentation.pptx) |
| **PostgreSQL / PostGIS Production Schema** | [`schema_postgres_postgis.sql`](./schema_postgres_postgis.sql) |
| **Deployment Guide** | [`DEPLOY.md`](./DEPLOY.md) |

---

## Demo / Evaluation Login Details

> **Important Security Note:** All accounts below are **sample demonstration / evaluation accounts** backed by synthetic data (`is_demo = true`). Select the **matching role tab** (`Admin` / `Company` / `Supplier`) when signing in. If deploying for real production use, change `ADMIN_PASSWORD` and all account passwords inside your Render **Environment** tab immediately.

| Portal / Role | Email | Password | Linked Entity |
|---|---|---|---|
| **Admin** | `admin@lifelinegraph.demo` | `Admin#LG2026!` | Full platform governance, user access, data quality, diagnostics |
| **Company** | `apex@lifelinegraph.demo` | `Apex#LG2026!` | `COMP-001` — Apex Precision Motors (Pune, India) |
| **Company** | `meridian@lifelinegraph.demo` | `Meridian#LG2026!` | `COMP-002` — Meridian Aerospace Components (Bengaluru, India) |
| **Supplier** | `bharat@lifelinegraph.demo` | `Bharat#LG2026!` | `SUP-006` — Bharat ElectroSteel |
| **Supplier** | `helios@lifelinegraph.demo` | `Helios#LG2026!` | `SUP-001` — Helios Alloy Forgings (Mumbai, India) |

> Passwords are **never** hardcoded inside frontend JavaScript. The sign-in modal includes a collapsible **Sample Evaluation Accounts** email-fill helper with strict PBKDF2-SHA256 server-side authentication (`ALLOW_DEMO_LOGIN=false`).

---

## What Problem Does LIFELINE GRAPH Solve?

When a critical supplier fails suddenly (plant outage, port congestion, raw material shortage, geopolitical shock), manufacturers lose days or weeks answering basic operational questions. LIFELINE GRAPH transforms supply-chain disruption into a **structured, evidence-backed recovery workflow** that answers:

1. **Which supplier failed?** (Live operational status & disruption logging)
2. **Which organizations are affected?** (Multi-tier downstream blast-radius tracing)
3. **Which materials or components are at risk?** (Essentiality & dependency share exposure)
4. **How critical is the supplier?** (Exact centrality, articulation bridges & 5-dim vulnerability)
5. **Which alternative suppliers can replace it?** (8-factor matching + strict constraint rejection)
6. **Can those alternatives actually deliver?** (Separated capacity + 10-gate Lifeline Recovery Passport)

---

## Complete End-to-End Project Process

```mermaid
flowchart LR
    A["1. DATA\nRegistry & 5-Tier\nProvenance"] --> B["2. NETWORK\nDirected Flow Graph\nSub-tier -> Sup -> Co"]
    B --> C["3. INTELLIGENCE\nBrandes, Harmonic,\nHHI & Bridges"]
    C --> D["4. RISK\n5-Dim Separated\nVulnerability v2"]
    D --> E["5. SIMULATION\n5-Mode Blast-Radius\nRed/Org/Amb/Grn/Gry"]
    E --> F["6. ALTERNATIVE\n8-Factor Match &\nStrict Constraints"]
    F --> G["7. VERIFICATION\n10-Gate Recovery\nPassport & Capacity"]
    G --> H["8. RECOVERY\n9-Stage Command\nCenter & Audit"]
```

### Step-by-Step Workflow (Supplier Failure → Verified Recovery)
1. **Onboarding & Governance:** Administrators or organizations register companies, suppliers, products, specifications, capacity, lead times, and certifications. Records are classified across **5 trust tiers** (`synthetic_demo`, `user_submitted`, `imported_external`, `independently_verified`, `inferred`).
2. **Directed Graph Construction:** Material flows strictly from **`sub_tier / route → supplier → company`**. Invalid/orphan edges (missing endpoints, non-positive quantity, out-of-range share) are isolated and reported automatically.
3. **Structural Analytics:** The engine computes exact **Degree Centrality**, **Brandes Betweenness Centrality**, **Harmonic Closeness Centrality**, **Weighted Downstream Reach**, **Supplier HHI**, **Single-Source Links**, and **Critical Bridge / Articulation Nodes**.
4. **Vulnerability Assessment (v2):** Evaluates **5 separated dimensions** (never blended into one opaque black-box score) with configurable normalized weights and disclosed data gaps.
5. **Disruption / Blast-Radius Simulation:** Users trigger any of 5 cascading scenarios (`single_supplier`, `multi_supplier`, `geographic`, `material_shortage`, `lead_time_disruption`). Each entity receives a deterministic visual state (**Red** disrupted, **Orange** affected, **Amber** investigate, **Green** supported, **Grey** unknown) with **Confirmed / Estimated / Hypothetical** evidence separation and zero double-counting of backup capacity.
6. **Alternative Supplier Matching:** Ranks candidates across **8 weighted factors** with optional `enforce_constraints=true` mandatory rejection and an **8-stage eligibility ladder** (`discovered` → `approved` / `rejected`).
7. **Capacity Separation & 10-Gate Recovery Passport:** Strictly separates **`Declared`**, **`Available`**, **`Committed`**, and **`Reserved`** capacity. Candidates pass 10 independent verification gates before buyer sign-off.
8. **9-Stage Operational Recovery Command Center:** Tracks recovery from **Stage 1 (Disruption Detected)** through **Stage 9 (Recovery Completion)** with owners, timestamps, evidence refs, comments, and 5 comparable recovery strategies.
9. **Reporting & Governance:** Live Data Quality Audit (7 automated checks), CSV/JSON exports enriched with graph analytics + vulnerability v2 + data hygiene, print-ready reports, and Admin audit logs.

---

## Three Role-Locked Portals & 5 Consolidated Navigation Sections

| Portal | Capabilities |
|---|---|
| **Administrator** | Full network visibility, company/supplier verification, duplicate detection, bulk CSV import, relationship management, user & access management, live `/api/diagnostics/perf`, security audit trail |
| **Company** | Own organization dashboard, supplier discovery, Blast-Radius Simulator, Find Alternatives, 10-Gate Recovery Passports, enquiries/RFQs, 9-Stage Command Center, AI Analyst |
| **Supplier** | Own supplier profile & catalogue management, incoming company enquiries, business opportunity matching, Capacity Exchange publishing, evidence claim submission |

**5 Consolidated Enterprise Sidebar Sections** (responsive drawer on mobile `<=860px` + collapsible full-width toggle on desktop):
1. **Executive Overview** — Live KPIs, alerts, network health
2. **Network Intelligence** — Network Explorer (SVG + centrality), Dependency Explorer, Geographical Map (OpenStreetMap/Leaflet + geodesic arcs)
3. **Risk & Simulation** — Blast-Radius Simulator, 5-Dimension Vulnerability Engine, Criticality Analysis, Grounded AI Analyst
4. **Supplier Recovery** — 9-Stage Recovery Command Center, Find Alternatives, Recovery Passports, Capacity Exchange, Suppliers Directory, Organizations
5. **Reports & Governance** — Reports & Data Quality Audit, Governance & Settings

---

## Repository Module Map

| File | Purpose |
|---|---|
| [`server.py`](./server.py) | High-performance `LifelineHTTPServer` (`queue=128`, `max_concurrent=64`, `timeout=15s`), versioned read cache (bypassed on write via `conn.total_changes`), `gzip`, `ETag`/`304`, `Server-Timing`, REST API, PBKDF2 auth, rate limiting, diagnostics |
| [`database.py`](./database.py) | SQLite WAL schema, tuned PRAGMAs (`busy_timeout=10000`, `synchronous=NORMAL`, `cache_size=-16000`, `temp_store=MEMORY`, `mmap_size=64MB`), PBKDF2-SHA256 hashing, realistic demo seed |
| [`migrations.py`](./migrations.py) | Idempotent additive migrations (preserves existing production data) |
| [`seed_expansion.py`](./seed_expansion.py) | Idempotent +50 companies / +50 suppliers / +100 relationships across 14 countries |
| [`graph_analytics.py`](./graph_analytics.py) | Pure-stdlib exact Brandes betweenness, harmonic closeness, degree, weighted reach, HHI, single-source & bridge detection |
| [`blast_radius.py`](./blast_radius.py) | 5-mode cascading Blast-Radius simulator (non-double-counted backup capacity) + 5-dimension Vulnerability Engine v2 |
| [`engine.py`](./engine.py) | Haversine distance, 8-factor matching (`@lru_cache` tokenized), mandatory constraints, eligibility ladder, criticality & duplicate detection |
| [`data_quality.py`](./data_quality.py) | 7 automated data-hygiene checks + 5-tier provenance breakdown |
| [`enterprise.py`](./enterprise.py) | Separated dependency intelligence & single-org before/after disruption simulator |
| [`ai_analyst.py`](./ai_analyst.py) | Deterministic, RBAC-scoped grounded AI Analyst & floating chatbot assistant |
| [`tests/test_algorithms.py`](./tests/test_algorithms.py) | Controlled mathematical unit test suite (`11/11 PASS`) |
| `static/` | Zero-build vanilla JS/CSS/SVG/Leaflet SPA (`app.js`, `views.js`, `enterprise_views.js`, `map.js`, `graph.js`, `charts.js`, `matching.js`, `chatbot.js`, `api.js`, `icons.js`, `enterprise_dark.css`, `styles.css`) |

---

## Key REST API Endpoints

| Category | Endpoints | Auth / Role |
|---|---|---|
| **Health & Diagnostics** | `GET /api/health` · `GET /api/diagnostics/perf` | Public / Admin |
| **Public Preview** | `GET /api/public/network-preview` | Public (no PII) |
| **Auth & Users** | `POST /api/auth/login` · `register` · `logout` · `forgot-password` · `reset-password` · `change-password` · `GET /api/admin/users` | Mixed / Admin |
| **Registry** | `GET/POST /api/companies` · `GET/POST /api/suppliers` · `GET/POST /api/relationships` · `GET /api/admin/duplicates` | RBAC-scoped |
| **Graph & Analytics** | `GET /api/graph` · `GET /api/analytics/graph-metrics` · `GET /api/analytics/criticality` · `GET /api/analytics/vulnerability` · `GET/POST /api/analytics/vulnerability-v2` | Authenticated / Admin+Co |
| **Simulation & Blast-Radius** | `POST /api/blast-radius/simulate` · `GET /api/simulations` · `POST /api/simulations/run` | Admin / Company |
| **Matching & Recovery** | `POST /api/match` · `GET/POST /api/disruptions` · `GET /api/disruptions/{id}/command-center` · `GET/POST /api/recovery-passports` · `GET/POST /api/capacity-exchange` | RBAC-scoped |
| **Governance & Exports** | `GET /api/governance/data-quality` · `GET /api/audit-logs` · `GET /api/export/suppliers.csv` · `companies.csv` · `report.json` | Admin / Company |
| **AI Assistant** | `GET /api/ai/analyst` · `POST /api/ai/chat` | RBAC-scoped |

---

## Measured Performance Benchmarks (`v4.1` Optimizations)

| Benchmark (Isolated Port `8095`) | Before | After | Speedup |
|---|---|---|---|
| **30 Simultaneous Requests (wall)** | `14,196.8 ms` | **`985.6 ms`** | **14.4× faster** |
| **30 Simultaneous p50 / p95 / max** | `4.8s / 13.2s / 14.1s` | **`0.51s / 0.84s / 0.87s`** | **9.5×–16.3× faster** |
| `/api/overview` (warm cache) | `1,316.3 ms` | **`1.6 ms` live Render / `13.6 ms` local** | **~100×–690× faster** |
| `/api/map-data` | `398.3 ms` (`245.6 KB`) | **`37.3 ms` (`24.6 KB` gzip)** | **10.7× faster · 90% smaller** |
| `/js/app.js` | `95.9 KB` plain | **`19.3 KB` gzip + `ETag 304`** | **80% smaller** |

Frontend [`api.js`](./static/js/api.js) adds `15s` `AbortController` timeouts, in-flight `GET` deduplication, and single retry on transient `502`/`503`/`504` responses.

---

## Methodological Honesty & Known Limitations

- **Synthetic Demo Records:** Preloaded organizations, suppliers, certifications, and evidence carry `is_demo = true` / `data_classification = 'synthetic_demo'`. They are **not** verified external entities.
- **Disruption Likelihood:** No multi-year historical failure feed is connected, so statistical failure probability is explicitly `null` (heuristic proxy only — never fake ML accuracy).
- **Financial Loss:** Revenue loss figures are intentionally **not** fabricated because order unit pricing is not stored.
- **Render Free-Tier Storage:** SQLite resets on redeploy on the free plan (`disk:` disabled in [`render.yaml`](./render.yaml)). Attach a persistent disk (Starter+) or migrate to PostgreSQL/PostGIS ([`schema_postgres_postgis.sql`](./schema_postgres_postgis.sql)) for durable production storage.

---

## Security Architecture

- PBKDF2-SHA256 (`100,000` rounds, unique per-user random salt, constant-time `hmac.compare_digest`).
- Server-side session tokens & RBAC/IDOR enforcement on every API endpoint.
- Brute-force lockout (`5` failures → `60s`) & forgot-password rate limiting (`3` requests / `10 min`).
- SMTP-ready SHA-256 hashed one-time password reset tokens (15-min expiry; old sessions revoked on reset).
- Production defaults: `ALLOW_DEMO_LOGIN=false`, `ALLOW_DEV_RESET_PREVIEW=false`, non-root Docker `appuser`, `2 MB` payload cap (`413`).

---

## Automated Verification Suites (`87 / 87` Passed)

- `tests/test_algorithms.py`: **11/11 PASS** — Exact Brandes betweenness (`0.5`), harmonic closeness on disconnected graphs, single/multi-source, orphan edge isolation, non-double-counted backup capacity, constraint rejection, data quality checks.
- `v4_qa.py`: **26/26 PASS** — 5 Blast-Radius modes, graph metrics, vuln v2, 9-stage timeline, RBAC `401`/`403`.
- `perf_qa.py`: **12/12 PASS** — Gzip, ETag `304`, immediate write cache invalidation, diagnostics RBAC, `413`/`400`.
- `auth_reset_qa.py`: **15/15 PASS** — Reset flow, `429` rate limits, session revocation, zero `password_hash` leak.
- `enterprise_qa.py`: **23/23 PASS** — Workflows B–E, Recovery Passport separation of duties, evidence & Capacity Exchange.

---

## Local Run & Testing

```bash
# Start optimized zero-dependency server on http://localhost:8080
python server.py

# Run controlled mathematical algorithm tests
python tests/test_algorithms.py
```

## 5-Minute Judge Demonstration Script

1. Open [https://lifeline-graph.onrender.com](https://lifeline-graph.onrender.com) and sign in as **Company** (`apex@lifelinegraph.demo`) or **Admin** (`admin@lifelinegraph.demo`).
2. **2. Network Intelligence → Network Explorer:** Explore directed edges, Brandes Betweenness, Harmonic Closeness, and Critical Bridges.
3. **3. Risk & Simulation → Vulnerability Engine:** Inspect the 5 separated dimensions, weights, and disclosed data gaps.
4. **3. Risk & Simulation → Blast-Radius Simulator:** Run a **Single-Supplier** or **Geographic** outage to see Red/Orange/Amber/Green/Grey propagation states.
5. **4. Supplier Recovery → Find Alternatives:** Enable strict mandatory constraints, compare separated capacity breakdowns, and open a **10-Gate Lifeline Recovery Passport**.
6. **4. Supplier Recovery → Recovery Command Center:** Walk through the **9-Stage Operational Recovery Timeline**.
7. **5. Reports & Governance → Reports & Data Quality:** Review the live hygiene score, 5-tier provenance breakdown, and download CSV/JSON reports.
