# LIFELINE GRAPH — Enterprise Supply Chain Resilience & Recovery Platform

> **DATA → NETWORK → INTELLIGENCE → RISK → SIMULATION → ALTERNATIVE → VERIFICATION → RECOVERY.**

LIFELINE GRAPH is an enterprise-grade, zero-dependency (Python 3.10+ stdlib + SQLite + vanilla JS/SVG/Leaflet) supply-chain resilience and business-continuity platform built around three role-locked portals (**Administrator**, **Company**, **Supplier**).

---

## Core Architecture & Modules

| Module | File | Responsibility |
|---|---|---|
| **Directed Graph Analytics** | [`graph_analytics.py`](./graph_analytics.py) | Exact **Brandes Betweenness Centrality**, **Harmonic Closeness Centrality** (disconnected-safe), **Degree Centrality**, **Weighted Downstream Reach**, **Supplier HHI**, **Single-Source Detection**, and **Critical Bridge / Articulation Point Identification** over the directed material-flow graph (`sub_tier/route → supplier → company`). |
| **Blast-Radius & Vulnerability v2** | [`blast_radius.py`](./blast_radius.py) | Cascading failure simulation across 5 scenario modes (`single_supplier`, `multi_supplier`, `geographic`, `material_shortage`, `lead_time_disruption`) with propagation states (**Red** disrupted, **Orange** affected, **Amber** investigate, **Green** supported, **Grey** unknown), zero double-counting of backup capacity, explicit **Confirmed / Estimated / Hypothetical** evidence separation, and a 5-dimension configurable vulnerability engine. |
| **Matching & Criticality Engine** | [`engine.py`](./engine.py) | Haversine geo distance, 8-factor weighted supplier matching with optional mandatory constraint rejection (`enforce_constraints`), 8-stage qualification ladder (`discovered` → `approved` / `rejected`), separated capacity breakdown (`declared`, `available`, `committed`, `reserved`), criticality scoring, and duplicate detection. |
| **Data Quality & Governance** | [`data_quality.py`](./data_quality.py) | Live hygiene audit detecting duplicate candidates, missing identifiers/coordinates, invalid/orphan relationships, inconsistent units, missing catalogs, conflicting records, and expired certifications, plus 5-tier provenance breakdown (`synthetic_demo`, `user_submitted`, `imported_external`, `independently_verified`, `inferred`). |
| **Additive DB Migrations** | [`migrations.py`](./migrations.py) | Idempotent schema evolution preserving existing production rows while adding `supplier_evidence`, `recovery_passports`, `simulations`, `recovery_tasks` (9-stage linked), `recovery_strategies`, `capacity_offers`, `sub_tier_links`, `password_reset_tokens`, provenance columns, and relational indexes. |
| **Grounded AI Analyst & Assistant** | [`ai_analyst.py`](./ai_analyst.py) | Deterministic, RBAC-scoped analytical insights and interactive assistant grounded strictly in authorized database records (zero fabricated stats or LLM hallucination). |
| **HTTP Server & REST API** | [`server.py`](./server.py) | ThreadingHTTPServer, PBKDF2-SHA256 auth (`100,000` rounds), server-side sessions, rate limiting, forgot/reset password flow, audit logs, CSV/JSON exports, and SPA static delivery. |

---

## Navigation Structure (5 Consolidated Enterprise Sections)

1. **Executive Overview** — Role-scoped KPIs, alerts, pending verifications, and network health summary.
2. **Network Intelligence** — Interactive Directed Graph Explorer (centrality metrics & bridge nodes), Dependency Explorer (5 separated dimensions), and Geographical Map (OpenStreetMap default + layer switcher + geodesic arcs).
3. **Risk & Simulation** — Supply Chain Blast-Radius Simulator (5 cascading modes), 5-Dimension Vulnerability Engine, Criticality Analysis, and Grounded AI Analyst.
4. **Supplier Recovery** — 9-Stage Recovery Command Center, Find Alternatives (strict constraint rejection + eligibility ladder), 10-Gate Lifeline Recovery Passports, Capacity Exchange, Suppliers Directory, and Organizations.
5. **Reports & Governance** — Data Quality & Provenance Audit, CSV/JSON/Print-PDF exports, Audit Trail (Admin), and Governance/User/Access Settings.

---

## Methodological Honesty & Limitations

- **Demo Records**: Seeded organizations, suppliers, certifications, and evidence are explicitly labeled `is_demo=true` / `data_classification='synthetic_demo'`. They are **not** verified external entities.
- **Disruption Likelihood**: Because no multi-year historical supplier failure dataset is connected, statistical failure probability is **NOT** computed (`statistical_probability: null`). A deterministic heuristic proxy is clearly labeled as non-probabilistic.
- **Financial Risk / Loss**: Revenue/financial loss figures are **not** fabricated because unit order pricing is not stored in this registry.
- **Capacity Claims**: Declared/stated supplier capacity is explicitly separated from `committed_capacity` and `reserved_capacity`, and is never treated as guaranteed supply until confirmed in the Lifeline Recovery Passport.

---

## Security Controls

- PBKDF2-SHA256 password hashing with unique per-user random salt and constant-time `hmac.compare_digest` verification.
- Server-side session tokens stored in SQLite; role and organization isolation enforced on every API route (not frontend hiding).
- Login lockout (`5` failures → `60s` cooldown) and password-reset rate limiting (`3` requests / `10 min`).
- SMTP-ready one-time hashed password reset tokens (`password_reset_tokens`).
- Production defaults in `render.yaml` and `Dockerfile`: `ALLOW_DEMO_LOGIN=false`, `ALLOW_DEV_RESET_PREVIEW=false`.
- Non-root Docker container user (`appuser`).

---

## Local Run & Testing

```bash
# Start server (zero external dependencies)
python server.py
# Open http://localhost:8080

# Run controlled mathematical algorithm tests
python tests/test_algorithms.py
```

---

## Deployment (Render / Docker)

- **Render Blueprint**: Connect the GitHub repository (`main` branch). `render.yaml` configures health check `/api/health`, `ALLOW_DEMO_LOGIN=false`, and `ALLOW_DEV_RESET_PREVIEW=false` for free-tier safe deploys. After pushing updates, click **Manual Deploy → Deploy latest commit** in the Render Dashboard.
- **PostgreSQL / PostGIS**: Reference production schema is included in [`schema_postgres_postgis.sql`](./schema_postgres_postgis.sql).

---

## Judge Demonstration Workflow (End-to-End)

1. Sign in as **Company** (`apex@lifelinegraph.demo`) or **Admin** (`admin@lifelinegraph.demo`).
2. Open **2. Network Intelligence → Network Explorer** to inspect directed material-flow edges, **Brandes Betweenness**, **Harmonic Closeness**, and **Critical Bridge** nodes.
3. Open **3. Risk & Simulation → Vulnerability Engine** to review the 5 separated dimensions, weights, and disclosed data gaps.
4. Open **3. Risk & Simulation → Blast-Radius Simulator** and run a **Single-Supplier** or **Geographic** outage — observe **Red / Orange / Amber / Green / Grey** propagation states and **Confirmed / Estimated / Hypothetical** evidence separation.
5. Open **4. Supplier Recovery → Find Alternatives**, enable mandatory constraint checks, compare qualified alternatives with separated capacity breakdowns.
6. Open a **10-Gate Lifeline Recovery Passport** and trace the **9-Stage Operational Recovery Timeline** inside **Recovery Command Center**.
7. Open **5. Reports & Governance → Reports & Data Quality** to inspect the live hygiene score, 5-tier provenance classification, and download CSV/JSON reports.
