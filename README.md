# LIFELINE GRAPH
### AI-Powered Supply Chain Resilience & Business Continuity Network

> **SEE THE RISK. FIND THE ALTERNATIVE. KEEP THE SUPPLY CHAIN ALIVE.**

LIFELINE GRAPH is an interactive full-stack supply-chain resilience platform connecting manufacturing companies, suppliers, and administrators to turn supplier disruptions into guided recovery workflows.

## Quick Start (Zero External Dependencies)

Requires Python 3.10+ standard library only — no `npm install` or `pip install` needed.

```bash
cd C:\Users\chakr\.gemini\antigravity\scratch\lifeline-graph
python server.py
```

Open **http://localhost:8080** in your browser.

*(On Windows systems where `python` is not on PATH, run `C:\Users\chakr\AppData\Local\Python\bin\python.exe server.py`.)*

## Sample Demonstration Accounts

All pre-seeded records are clearly identified as **sample demonstration data** (`is_demo = true`).

| Portal Role | Email | Password | Entity |
|---|---|---|---|
| **Administrator** | `admin@lifelinegraph.demo` | `admin123` | Network Data Manager |
| **Company** | `apex@lifelinegraph.demo` | `company123` | Apex Precision Motors (`COMP-001`) |
| **Supplier** | `bharat@lifelinegraph.demo` | `supplier123` | Bharat ElectroSteel Works (`SUP-006`) |

You can also register a brand-new Company or Supplier account directly from the landing page (**Register Your Company**) — new organizations start as `pending` verification for Admin approval, and missing data fields explicitly display as `Unavailable`.

## Signature Demo: 11-Step Supplier Failure → Recovery Workflow

1. Enter **Company Portal (Apex Precision Motors)**.
2. Click **Simulate Helios Failure** to report an outage at **Helios Alloy Forgings** (`SUP-001`, 100% single-source supplier of EV-Grade Silicon Electrical Steel).
3. Inspect the live **Disruption Recovery Report** (affected material, blast radius across Meridian Aerospace & Helios Grid Energy, supplier criticality score, and network vulnerability index).
4. Explore recommended alternatives on the **Interactive Geographical Map** (Leaflet + OpenStreetMap with automatic offline SVG projection fallback).
5. Compare top candidates side by side (specs, capacity, inventory, Haversine distance, lead time, certifications, data completeness).
6. Click **Request Supply** on **Bharat ElectroSteel Works** (`SUP-006`, #1 ranked regional match).
7. Use the **Demo Role Switcher** in the sidebar to jump to **Supplier Portal**.
8. Open the incoming urgent enquiry and click **Respond → Accept & Reserve Capacity** (or **Confirm Active Supply**).
9. Switch back to **Company Portal → Disruptions** to track live recovery progress and mark supply restored.
10. Open **Network Graph** to visualize the disrupted link alongside green recovery pathways.
11. Click **Reset Demo** at any time to restore the healthy baseline for the next presentation.

## Key Capabilities & Architecture

- **Backend (`server.py`, `database.py`, `engine.py`)**: ThreadingHTTPServer REST API + SQLite3 persistent store + PBKDF2-HMAC-SHA256 role-based authentication + Haversine geo-engine + weighted 8-factor matching engine + criticality engine + structural vulnerability index + duplicate detection + audit logs + CSV/JSON exports.
- **Production Database Schema (`schema_postgres_postgis.sql`)**: Ready-to-deploy PostgreSQL 15+ / PostGIS 3.3+ equivalent schema with `GEOGRAPHY(POINT, 4326)` GiST spatial indexes.
- **Frontend (`static/`)**: Enterprise dark-navy & crisp-white SPA with responsive sidebar (11 role-scoped views), Leaflet + OpenStreetMap interactive map (with built-in offline coordinate projection fallback), interactive drag/zoom/pan SVG Supply-Chain Network Graph, and zero-dependency SVG analytics charts.

## Scoring Transparency Notice

- **Alternative Supplier Match Score (0–100)**: Product compatibility (25%), technical specifications (20%), spare production capacity (15%), available inventory (10%), Haversine geographical proximity (12%), delivery lead time (8%), certifications (5%), operational status & reliability (5%). Missing attributes are excluded from the denominator and flagged as *Unavailable* rather than fabricated.
- **Network Vulnerability Score (0–100)**: Rule-based structural exposure index — **not** a scientifically validated failure-probability forecast.
