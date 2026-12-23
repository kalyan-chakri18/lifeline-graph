"""
LIFELINE GRAPH — Additive, Idempotent Database Migrations
Preserves all existing production tables and rows while adding enterprise entities:
  - supplier_evidence
  - recovery_passports (Signature Feature: Lifeline Recovery Passport)
  - simulations (Disruption Simulator reproducible scenarios)
  - recovery_tasks (Recovery Command Center action checklist)
  - recovery_strategies (Multi-strategy scenario comparisons)
  - capacity_offers (Capacity Exchange controlled B2B workflow)
  - sub_tier_links (Confirmed vs. Inferred upstream/downstream graph relationships)
"""

import json
import sqlite3
from datetime import datetime, timezone, timedelta


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def run_migrations(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS supplier_evidence (
            id TEXT PRIMARY KEY,
            supplier_id TEXT NOT NULL,
            claim_type TEXT NOT NULL,
            claim_text TEXT NOT NULL,
            source TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'pending',
            verified_by TEXT,
            verified_at TEXT,
            expiry_date TEXT,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_evidence_supplier ON supplier_evidence(supplier_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recovery_passports (
            id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            disruption_id TEXT,
            failed_supplier_id TEXT,
            candidate_supplier_id TEXT NOT NULL,
            material_name TEXT NOT NULL,
            overall_status TEXT NOT NULL DEFAULT 'candidate_found',
            tech_spec_status TEXT NOT NULL DEFAULT 'technical_fit_pending',
            quality_status TEXT NOT NULL DEFAULT 'documentation_pending',
            certification_status TEXT NOT NULL DEFAULT 'documentation_pending',
            production_capacity_status TEXT NOT NULL DEFAULT 'capacity_unverified',
            available_capacity_status TEXT NOT NULL DEFAULT 'capacity_unverified',
            lead_time_status TEXT NOT NULL DEFAULT 'pending',
            moq_status TEXT NOT NULL DEFAULT 'pending',
            commercial_status TEXT NOT NULL DEFAULT 'commercial_review_pending',
            logistics_status TEXT NOT NULL DEFAULT 'pending',
            buyer_approval_status TEXT NOT NULL DEFAULT 'pending',
            moq_value REAL,
            quoted_lead_time_days INTEGER,
            confirmed_capacity REAL,
            unit TEXT DEFAULT 'units/mo',
            commercial_terms TEXT DEFAULT '',
            rationale TEXT DEFAULT '',
            approval_history TEXT DEFAULT '[]',
            reviewed_by TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_passport_company ON recovery_passports(company_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS simulations (
            id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            title TEXT NOT NULL,
            scenario_type TEXT NOT NULL,
            target_entity_type TEXT NOT NULL DEFAULT 'supplier',
            target_entity_id TEXT NOT NULL,
            affected_material TEXT,
            parameters_json TEXT NOT NULL,
            impact_json TEXT NOT NULL,
            assumptions_json TEXT NOT NULL,
            is_synthetic INTEGER NOT NULL DEFAULT 1,
            saved_as_disruption_id TEXT,
            created_by TEXT,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sim_company ON simulations(company_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recovery_tasks (
            id TEXT PRIMARY KEY,
            disruption_id TEXT NOT NULL,
            company_id TEXT NOT NULL,
            title TEXT NOT NULL,
            owner_name TEXT DEFAULT 'Unassigned',
            owner_role TEXT DEFAULT 'procurement',
            priority TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'todo',
            due_date TEXT,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_task_disruption ON recovery_tasks(disruption_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recovery_strategies (
            id TEXT PRIMARY KEY,
            disruption_id TEXT NOT NULL,
            company_id TEXT NOT NULL,
            strategy_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            assumptions TEXT DEFAULT '',
            constraints TEXT DEFAULT '',
            estimated_time_days INTEGER,
            estimated_cost_note TEXT DEFAULT 'Requires commercial quote',
            status TEXT NOT NULL DEFAULT 'proposed',
            selected INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_strat_disruption ON recovery_strategies(disruption_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS capacity_offers (
            id TEXT PRIMARY KEY,
            supplier_id TEXT NOT NULL,
            component_name TEXT NOT NULL,
            stated_capacity REAL,
            confirmed_available_capacity REAL,
            unit TEXT DEFAULT 'units/mo',
            moq REAL,
            lead_time_days INTEGER,
            verification_status TEXT NOT NULL DEFAULT 'unverified',
            visibility TEXT NOT NULL DEFAULT 'network',
            valid_until TEXT,
            notes TEXT DEFAULT '',
            is_demo INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_cap_supplier ON capacity_offers(supplier_id)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sub_tier_links (
            id TEXT PRIMARY KEY,
            source_type TEXT NOT NULL,
            source_id TEXT NOT NULL,
            source_label TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            relationship_kind TEXT NOT NULL DEFAULT 'supplies',
            provenance TEXT NOT NULL DEFAULT 'inferred',
            confidence TEXT NOT NULL DEFAULT 'medium',
            source_note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            token_hash TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            requested_ip TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_reset_user ON password_reset_tokens(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_reset_hash ON password_reset_tokens(token_hash)")

    # Additive v4 enterprise governance, capacity separation & 9-stage recovery columns
    _add_column_if_missing(cur, "suppliers", "committed_capacity", "REAL")
    _add_column_if_missing(cur, "suppliers", "reserved_capacity", "REAL")
    _add_column_if_missing(cur, "suppliers", "data_classification", "TEXT NOT NULL DEFAULT 'synthetic_demo'")
    _add_column_if_missing(cur, "suppliers", "data_source", "TEXT DEFAULT 'LIFELINE GRAPH Demo Seed'")

    _add_column_if_missing(cur, "companies", "data_classification", "TEXT NOT NULL DEFAULT 'synthetic_demo'")
    _add_column_if_missing(cur, "companies", "data_source", "TEXT DEFAULT 'LIFELINE GRAPH Demo Seed'")

    _add_column_if_missing(cur, "relationships", "lead_time_days", "INTEGER")
    _add_column_if_missing(cur, "relationships", "data_source", "TEXT DEFAULT 'LIFELINE GRAPH Demo Seed'")
    _add_column_if_missing(cur, "relationships", "verification_status", "TEXT NOT NULL DEFAULT 'pending'")
    _add_column_if_missing(cur, "relationships", "evidence_ref", "TEXT")
    _add_column_if_missing(cur, "relationships", "last_updated", "TEXT")
    _add_column_if_missing(cur, "relationships", "data_classification", "TEXT NOT NULL DEFAULT 'synthetic_demo'")

    _add_column_if_missing(cur, "recovery_tasks", "stage_number", "INTEGER DEFAULT 1")
    _add_column_if_missing(cur, "recovery_tasks", "evidence_ref", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "recovery_tasks", "comments_json", "TEXT DEFAULT '[]'")

    _add_column_if_missing(cur, "capacity_offers", "committed_capacity", "REAL")
    _add_column_if_missing(cur, "capacity_offers", "reserved_capacity", "REAL")

    # Performance indexes on core relational lookups
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rel_company ON relationships(company_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rel_supplier ON relationships(supplier_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_dis_company ON disruptions(company_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_dis_supplier ON disruptions(supplier_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_enq_supplier ON enquiries(supplier_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_enq_company ON enquiries(company_id)")

    # Backfill honest provenance classification for non-demo user-submitted records
    cur.execute("UPDATE companies SET data_classification='user_submitted', data_source='User Registration' WHERE is_demo=0 AND data_classification='synthetic_demo'")
    cur.execute("UPDATE suppliers SET data_classification='user_submitted', data_source='User Registration' WHERE is_demo=0 AND data_classification='synthetic_demo'")
    cur.execute("UPDATE relationships SET last_updated=created_at WHERE last_updated IS NULL")

    # Seed realistic initial evidence, capacity offers, and sub-tier provenance links ONLY when empty
    _seed_initial_enterprise_records(cur)
    conn.commit()


def _add_column_if_missing(cur: sqlite3.Cursor, table: str, column: str, col_def: str) -> None:
    existing = {row[1] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in existing:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def _seed_initial_enterprise_records(cur: sqlite3.Connection) -> None:
    if cur.execute("SELECT COUNT(*) FROM supplier_evidence").fetchone()[0] == 0:
        sups = cur.execute("SELECT id, name, certifications, lead_time_days, monthly_supply_capacity, capacity_unit, verification_status FROM suppliers LIMIT 18").fetchall()
        ev_rows = []
        for idx, s in enumerate(sups, 1):
            sid = s[0]
            certs = json.loads(s[2] or "[]")
            is_ver = s[6] == "verified"
            if certs:
                ev_rows.append((
                    f"EVD-{idx:03d}-C", sid, "certification",
                    f"Holds {', '.join(certs)} quality management certificate(s) [Synthetic demo record]",
                    "Demo Registry Upload", "verified" if is_ver else "pending",
                    "Ananya Deshmukh (Admin)" if is_ver else None,
                    _ago(14) if is_ver else None, "2027-12-31",
                    "Synthetic certificate reference for demonstration — not externally audited.", _ago(20),
                ))
            if s[4] is not None:
                ev_rows.append((
                    f"EVD-{idx:03d}-K", sid, "capacity",
                    f"Stated spare monthly capacity: {s[4]:g} {s[5]} [Unverified until supplier confirmation]",
                    "Supplier Self-Declaration (Demo)", "pending",
                    None, None, "2027-03-31",
                    "Stated capacity is not reserved capacity until formal capacity confirmation.", _ago(9),
                ))
        if ev_rows:
            cur.executemany(
                """INSERT OR IGNORE INTO supplier_evidence
                   (id, supplier_id, claim_type, claim_text, source, verification_status, verified_by, verified_at, expiry_date, notes, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                ev_rows,
            )

    if cur.execute("SELECT COUNT(*) FROM capacity_offers").fetchone()[0] == 0:
        offer_rows = [
            ("CAP-001", "SUP-006", "EV-Grade Silicon Electrical Steel", 320, None, "tons/mo", 25, 6, "unverified", "network", "2027-03-31", "Demo self-declared annealing line availability; requires formal buyer verification.", 1, _ago(5), _ago(2)),
            ("CAP-002", "SUP-007", "EV-Grade Silicon Electrical Steel", 190, None, "tons/mo", 40, 12, "unverified", "network", "2027-04-30", "Demo rolling mill slot availability.", 1, _ago(8), _ago(3)),
            ("CAP-003", "SUP-003", "SiC Power Modules", 2400, 1800, "units/mo", 200, 14, "verified_demo", "network", "2027-06-30", "Demo confirmed allocation window for qualified EV buyers.", 1, _ago(10), _ago(1)),
            ("CAP-004", "SUP-011", "Aerospace PCB Assemblies", 900, None, "units/mo", 50, 18, "unverified", "network", "2027-05-15", "Demo HDI line open capacity.", 1, _ago(6), _ago(2)),
            ("CAP-005", "SUP-013", "Titanium Alloy Bar Ti-6Al-4V", 65, None, "tons/mo", 5, 22, "unverified", "network", "2027-05-01", "Demo AMS 4928 bar stock allocation.", 1, _ago(12), _ago(4)),
            ("CAP-006", "SUP-101", "M19 Lamination Steel", 260, None, "tons/mo", 30, 9, "unverified", "network", "2027-04-15", "Demo slitting and stamping capacity.", 1, _ago(4), _ago(1)),
            ("CAP-007", "SUP-103", "Enameled Copper Magnet Wire", 140, None, "tons/mo", 10, 7, "unverified", "network", "2027-03-31", "Demo Class H enameling capacity.", 1, _ago(7), _ago(2)),
            ("CAP-008", "SUP-120", "Prismatic LFP Battery Cells", 15000, None, "units/mo", 500, 21, "unverified", "network", "2027-06-01", "Demo 280Ah cell pack availability.", 1, _ago(3), _ago(1)),
        ]
        cur.executemany(
            """INSERT OR IGNORE INTO capacity_offers
               (id, supplier_id, component_name, stated_capacity, confirmed_available_capacity, unit, moq, lead_time_days, verification_status, visibility, valid_until, notes, is_demo, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            offer_rows,
        )

    if cur.execute("SELECT COUNT(*) FROM sub_tier_links").fetchone()[0] == 0:
        tier_rows = [
            ("ST-001", "sub_tier", "SUBTIER-CRGO", "Cold-Rolled Grain-Oriented Billet Mill (Tier-2)", "supplier", "SUP-001", "supplies", "inferred", "low", "Inferred Tier-2 upstream dependency based on electrical steel category — NOT confirmed.", _ago(12)),
            ("ST-002", "sub_tier", "SUBTIER-CRGO", "Cold-Rolled Grain-Oriented Billet Mill (Tier-2)", "supplier", "SUP-006", "supplies", "inferred", "low", "Inferred shared Tier-2 feedstock risk — requires supplier questionnaire to confirm.", _ago(12)),
            ("ST-003", "route", "ROUTE-NH48", "NH-48 Mumbai–Pune Freight Corridor", "supplier", "SUP-001", "transports", "confirmed", "high", "Synthetic demo confirmed logistics corridor.", _ago(15)),
            ("ST-004", "route", "ROUTE-JNPT", "JNPT Maritime Port Terminal", "supplier", "SUP-007", "transports", "inferred", "medium", "Inferred coastal freight dependency.", _ago(15)),
            ("ST-005", "facility", "FAC-PUNE-A", "Apex Chakan Drivetrain Plant", "company", "COMP-001", "manufactures", "confirmed", "high", "Synthetic demo registered manufacturing facility.", _ago(20)),
        ]
        cur.executemany(
            """INSERT OR IGNORE INTO sub_tier_links
               (id, source_type, source_id, source_label, target_type, target_id, relationship_kind, provenance, confidence, source_note, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            tier_rows,
        )
