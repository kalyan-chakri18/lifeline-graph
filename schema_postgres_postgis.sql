-- LIFELINE GRAPH: Production PostgreSQL + PostGIS Schema
-- Note: The local zero-dependency runtime uses SQLite3 (database.py) with identical
-- domain entities and Haversine spatial queries for instant setup.
-- Deploy to PostgreSQL 15+ with PostGIS 3.3+ using this schema.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id              VARCHAR(40) PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,
    full_name       VARCHAR(160) NOT NULL,
    role            VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'company', 'supplier')),
    entity_id       VARCHAR(40),
    is_demo         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE companies (
    id                      VARCHAR(40) PRIMARY KEY,
    company_code            VARCHAR(32) UNIQUE NOT NULL,
    name                    VARCHAR(200) NOT NULL,
    industry                VARCHAR(120) NOT NULL,
    description             TEXT,
    location                VARCHAR(200) NOT NULL,
    country                 VARCHAR(80) NOT NULL,
    geom                    GEOGRAPHY(POINT, 4326) NOT NULL,
    required_materials      JSONB NOT NULL DEFAULT '[]'::jsonb,
    required_components     JSONB NOT NULL DEFAULT '[]'::jsonb,
    monthly_requirements    JSONB NOT NULL DEFAULT '{}'::jsonb,
    production_dependency   TEXT,
    contact_name            VARCHAR(160),
    contact_email           VARCHAR(255),
    contact_phone           VARCHAR(60),
    verification_status     VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (verification_status IN ('verified', 'pending', 'rejected')),
    is_demo                 BOOLEAN NOT NULL DEFAULT TRUE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_companies_geom ON companies USING GIST (geom);

CREATE TABLE suppliers (
    id                      VARCHAR(40) PRIMARY KEY,
    supplier_code           VARCHAR(32) UNIQUE NOT NULL,
    name                    VARCHAR(200) NOT NULL,
    industry                VARCHAR(120) NOT NULL,
    description             TEXT,
    products                JSONB NOT NULL DEFAULT '[]'::jsonb,
    material_category       VARCHAR(120) NOT NULL,
    specifications          JSONB NOT NULL DEFAULT '{}'::jsonb,
    production_capacity     DOUBLE PRECISION,
    monthly_supply_capacity DOUBLE PRECISION,
    available_inventory     DOUBLE PRECISION,
    capacity_unit           VARCHAR(40) DEFAULT 'tons/mo',
    location                VARCHAR(200) NOT NULL,
    country                 VARCHAR(80) NOT NULL,
    geom                    GEOGRAPHY(POINT, 4326) NOT NULL,
    delivery_radius_km      DOUBLE PRECISION,
    certifications          JSONB NOT NULL DEFAULT '[]'::jsonb,
    lead_time_days          INTEGER,
    reliability_score       DOUBLE PRECISION, -- NULL when verified historical data is unavailable
    contact_name            VARCHAR(160),
    contact_email           VARCHAR(255),
    contact_phone           VARCHAR(60),
    operational_status      VARCHAR(24) NOT NULL DEFAULT 'active'
                            CHECK (operational_status IN ('active', 'limited', 'inactive', 'disrupted')),
    verification_status     VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (verification_status IN ('verified', 'pending', 'rejected')),
    is_demo                 BOOLEAN NOT NULL DEFAULT TRUE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_suppliers_geom ON suppliers USING GIST (geom);
CREATE INDEX idx_suppliers_category ON suppliers (material_category);

CREATE TABLE relationships (
    id                      VARCHAR(40) PRIMARY KEY,
    company_id              VARCHAR(40) NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    supplier_id             VARCHAR(40) NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    material_name           VARCHAR(200) NOT NULL,
    material_type           VARCHAR(40) NOT NULL DEFAULT 'raw_material',
    supply_quantity_monthly DOUBLE PRECISION NOT NULL,
    unit                    VARCHAR(40) NOT NULL DEFAULT 'tons/mo',
    dependency_pct          DOUBLE PRECISION NOT NULL CHECK (dependency_pct BETWEEN 0 AND 100),
    essentiality            VARCHAR(20) NOT NULL CHECK (essentiality IN ('low', 'medium', 'high', 'critical')),
    switching_difficulty    VARCHAR(20) NOT NULL DEFAULT 'medium',
    status                  VARCHAR(24) NOT NULL DEFAULT 'active'
                            CHECK (status IN ('active', 'disrupted', 'recovering', 'backup', 'inactive')),
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE disruptions (
    id                      VARCHAR(40) PRIMARY KEY,
    company_id              VARCHAR(40) NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    supplier_id             VARCHAR(40) NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    relationship_id         VARCHAR(40) REFERENCES relationships(id) ON DELETE SET NULL,
    affected_materials      JSONB NOT NULL DEFAULT '[]'::jsonb,
    reason                  TEXT NOT NULL,
    severity                VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    status                  VARCHAR(30) NOT NULL DEFAULT 'open'
                            CHECK (status IN ('open', 'analyzing', 'matching', 'enquiry_sent', 'recovering', 'resolved')),
    estimated_duration_days INTEGER,
    selected_alternative_id VARCHAR(40) REFERENCES suppliers(id) ON DELETE SET NULL,
    reported_by             VARCHAR(40) REFERENCES users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE enquiries (
    id                      VARCHAR(40) PRIMARY KEY,
    disruption_id           VARCHAR(40) REFERENCES disruptions(id) ON DELETE SET NULL,
    company_id              VARCHAR(40) NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    supplier_id             VARCHAR(40) NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    material_name           VARCHAR(200) NOT NULL,
    required_quantity       DOUBLE PRECISION NOT NULL,
    unit                    VARCHAR(40) NOT NULL DEFAULT 'tons/mo',
    target_lead_time_days   INTEGER,
    message                 TEXT,
    status                  VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'reviewed', 'quoted', 'accepted', 'declined', 'active_supply')),
    supplier_response       TEXT,
    quoted_lead_time_days   INTEGER,
    quoted_capacity         DOUBLE PRECISION,
    match_score             DOUBLE PRECISION,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    actor_id    VARCHAR(40),
    actor_name  VARCHAR(160),
    actor_role  VARCHAR(24),
    action      VARCHAR(100) NOT NULL,
    entity_type VARCHAR(60) NOT NULL,
    entity_id   VARCHAR(60),
    details     TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
