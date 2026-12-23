"""
LIFELINE GRAPH — SQLite3 Database Layer & Realistic Demonstration Seed Data.
All seeded entities are explicitly flagged is_demo = 1 (Sample Data).
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get(
    "LIFELINE_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "lifeline_graph.db"),
)
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def utc_ago(hours: int = 0, days: int = 0) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours, days=days)).isoformat()


def hash_password(password: str, salt: str = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA cache_size = -16000")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA mmap_size = 67108864")
    return conn


def init_db(reset: bool = False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = get_conn()
    conn.execute("PRAGMA journal_mode = WAL")
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('admin', 'company', 'supplier')),
            entity_id TEXT,
            is_demo INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS companies (
            id TEXT PRIMARY KEY,
            company_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            industry TEXT NOT NULL,
            description TEXT,
            location TEXT NOT NULL,
            country TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            required_materials TEXT NOT NULL DEFAULT '[]',
            required_components TEXT NOT NULL DEFAULT '[]',
            monthly_requirements TEXT NOT NULL DEFAULT '{}',
            production_dependency TEXT,
            contact_name TEXT,
            contact_email TEXT,
            contact_phone TEXT,
            verification_status TEXT NOT NULL DEFAULT 'pending',
            is_demo INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS suppliers (
            id TEXT PRIMARY KEY,
            supplier_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            industry TEXT NOT NULL,
            description TEXT,
            products TEXT NOT NULL DEFAULT '[]',
            material_category TEXT NOT NULL,
            specifications TEXT NOT NULL DEFAULT '{}',
            production_capacity REAL,
            monthly_supply_capacity REAL,
            available_inventory REAL,
            capacity_unit TEXT DEFAULT 'tons/mo',
            location TEXT NOT NULL,
            country TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            delivery_radius_km REAL,
            certifications TEXT NOT NULL DEFAULT '[]',
            lead_time_days INTEGER,
            reliability_score REAL,
            contact_name TEXT,
            contact_email TEXT,
            contact_phone TEXT,
            operational_status TEXT NOT NULL DEFAULT 'active',
            verification_status TEXT NOT NULL DEFAULT 'pending',
            is_demo INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS relationships (
            id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            supplier_id TEXT NOT NULL,
            material_name TEXT NOT NULL,
            material_type TEXT NOT NULL DEFAULT 'raw_material',
            supply_quantity_monthly REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'tons/mo',
            dependency_pct REAL NOT NULL,
            essentiality TEXT NOT NULL DEFAULT 'medium',
            switching_difficulty TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'active',
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS disruptions (
            id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            supplier_id TEXT NOT NULL,
            relationship_id TEXT,
            affected_materials TEXT NOT NULL DEFAULT '[]',
            reason TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'high',
            status TEXT NOT NULL DEFAULT 'open',
            estimated_duration_days INTEGER,
            selected_alternative_id TEXT,
            reported_by TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS enquiries (
            id TEXT PRIMARY KEY,
            disruption_id TEXT,
            company_id TEXT NOT NULL,
            supplier_id TEXT NOT NULL,
            material_name TEXT NOT NULL,
            required_quantity REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'tons/mo',
            target_lead_time_days INTEGER,
            message TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            supplier_response TEXT,
            quoted_lead_time_days INTEGER,
            quoted_capacity REAL,
            match_score REAL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id TEXT,
            actor_name TEXT,
            actor_role TEXT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            details TEXT,
            created_at TEXT NOT NULL
        );
        """
    )

    count = cur.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    if count == 0:
        seed_demo_data(conn)

    conn.commit()
    conn.close()


def seed_demo_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    now = utc_now()

    # --- USERS (Sample Demo Accounts — unique credentials per account, configurable via env) ---
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@lifelinegraph.demo").strip().lower()
    admin_pw = os.environ.get("ADMIN_PASSWORD", "Admin#LG2026!")
    apex_pw = os.environ.get("APEX_PASSWORD", "Apex#LG2026!")
    meridian_pw = os.environ.get("MERIDIAN_PASSWORD", "Meridian#LG2026!")
    bharat_pw = os.environ.get("BHARAT_PASSWORD", "Bharat#LG2026!")
    helios_pw = os.environ.get("HELIOS_PASSWORD", "Helios#LG2026!")
    users = [
        ("USR-ADMIN", admin_email, hash_password(admin_pw), "Ananya Deshmukh (Admin)", "admin", None, 1, utc_ago(days=45)),
        ("USR-COMP1", "apex@lifelinegraph.demo", hash_password(apex_pw), "Rajesh Kulkarni (Apex Motors)", "company", "COMP-001", 1, utc_ago(days=40)),
        ("USR-COMP2", "meridian@lifelinegraph.demo", hash_password(meridian_pw), "Dr. Meera Iyer (Meridian Aero)", "company", "COMP-002", 1, utc_ago(days=30)),
        ("USR-SUP6", "bharat@lifelinegraph.demo", hash_password(bharat_pw), "Vikram Patil (Bharat ElectroSteel)", "supplier", "SUP-006", 1, utc_ago(days=38)),
        ("USR-SUP1", "helios@lifelinegraph.demo", hash_password(helios_pw), "Sandeep Nair (Helios Alloys)", "supplier", "SUP-001", 1, utc_ago(days=40)),
    ]
    cur.executemany(
        "INSERT INTO users (id, email, password_hash, full_name, role, entity_id, is_demo, created_at) VALUES (?,?,?,?,?,?,?,?)",
        users,
    )

    # --- COMPANIES (Sample Demo Records) ---
    companies = [
        (
            "COMP-001", "CMP-APEX-01", "Apex Precision Motors", "Automotive & EV",
            "Manufacturer of high-efficiency EV traction motors, stator assemblies, and inverter drivetrains for electric commercial vehicles. [Sample Demo Record]",
            "Pune, Maharashtra", "India", 18.5204, 73.8567,
            json.dumps(["EV-Grade Silicon Electrical Steel", "Enameled Copper Magnet Wire", "Thermal Interface Paste"]),
            json.dumps(["SiC Power Modules", "Precision Hybrid Bearings"]),
            json.dumps({
                "EV-Grade Silicon Electrical Steel": {"qty": 120, "unit": "tons/mo", "spec": "0.27mm M19 grain-oriented, core loss <= 1.25 W/kg", "certs": ["IATF 16949", "ISO 9001"]},
                "Enameled Copper Magnet Wire": {"qty": 45, "unit": "tons/mo", "spec": "Class H 200C, 0.85mm oxygen-free copper", "certs": ["ISO 9001"]},
                "SiC Power Modules": {"qty": 2400, "unit": "units/mo", "spec": "1200V 400A half-bridge automotive grade", "certs": ["IATF 16949", "AEC-Q101"]},
                "Precision Hybrid Bearings": {"qty": 3800, "unit": "units/mo", "spec": "6208 ceramic-ball low-friction 18k RPM", "certs": ["ISO 9001"]},
                "Thermal Interface Paste": {"qty": 6, "unit": "tons/mo", "spec": "5.2 W/mK silicone-free dielectric", "certs": ["ISO 14001"]},
            }),
            "Stator lamination line halts within 9 days without EV-Grade Silicon Electrical Steel supply. Represents 68% of monthly plant output.",
            "Rajesh Kulkarni", "procurement@apexmotors.demo", "+91-20-5550-1042",
            "verified", 1, utc_ago(days=40), utc_ago(hours=3),
        ),
        (
            "COMP-002", "CMP-MERD-02", "Meridian Aerospace Components", "Aerospace & Defense",
            "Precision CNC machining of turbine brackets, avionics housings, and titanium structural fasteners. [Sample Demo Record]",
            "Bengaluru, Karnataka", "India", 12.9716, 77.5946,
            json.dumps(["Titanium Alloy Bar Ti-6Al-4V", "EV-Grade Silicon Electrical Steel"]),
            json.dumps(["Precision Hybrid Bearings", "Aerospace PCB Assemblies"]),
            json.dumps({
                "Titanium Alloy Bar Ti-6Al-4V": {"qty": 30, "unit": "tons/mo", "spec": "AMS 4928 Grade 5 annealed", "certs": ["AS9100", "ISO 9001"]},
                "EV-Grade Silicon Electrical Steel": {"qty": 35, "unit": "tons/mo", "spec": "0.27mm M19 grain-oriented", "certs": ["AS9100", "ISO 9001"]},
                "Precision Hybrid Bearings": {"qty": 1200, "unit": "units/mo", "spec": "6208 ceramic-ball high-temp", "certs": ["AS9100"]},
                "Aerospace PCB Assemblies": {"qty": 850, "unit": "units/mo", "spec": "12-layer rigid-flex IPC Class 3", "certs": ["AS9100", "ISO 9001"]},
            }),
            "Flight actuator motor assemblies rely on dual-certified electrical steel and titanium bar stock.",
            "Dr. Meera Iyer", "supplychain@meridianaero.demo", "+91-80-5550-2219",
            "verified", 1, utc_ago(days=34), utc_ago(days=1),
        ),
        (
            "COMP-003", "CMP-HELG-03", "Helios Grid Energy Systems", "Renewable Energy",
            "Utility-scale solar inverters, battery energy storage enclosures, and transformer cores. [Sample Demo Record]",
            "Chennai, Tamil Nadu", "India", 13.0827, 80.2707,
            json.dumps(["EV-Grade Silicon Electrical Steel", "Enameled Copper Magnet Wire", "Aluminum Die-Cast Enclosures"]),
            json.dumps(["SiC Power Modules", "LFP Battery Cells"]),
            json.dumps({
                "EV-Grade Silicon Electrical Steel": {"qty": 160, "unit": "tons/mo", "spec": "0.27mm-0.30mm CRGO electrical steel", "certs": ["ISO 9001"]},
                "Enameled Copper Magnet Wire": {"qty": 55, "unit": "tons/mo", "spec": "Class H 200C rectangular winding", "certs": ["ISO 9001"]},
                "SiC Power Modules": {"qty": 1800, "unit": "units/mo", "spec": "1200V 400A inverter module", "certs": ["ISO 9001"]},
                "LFP Battery Cells": {"qty": 14000, "unit": "units/mo", "spec": "3.2V 280Ah prismatic UL 1973", "certs": ["ISO 9001", "ISO 14001"]},
            }),
            "Grid transformer lines require continuous CRGO steel deliveries to meet utility commissioning windows.",
            "Karthik Sundaram", "ops@heliosgrid.demo", "+91-44-5550-3308",
            "verified", 1, utc_ago(days=30), utc_ago(hours=9),
        ),
        (
            "COMP-004", "CMP-NOVM-04", "NovaMed Diagnostics", "Medical Devices",
            "Portable ultrasound consoles, MRI gradient coil drivers, and surgical monitoring hardware. [Sample Demo Record]",
            "Hyderabad, Telangana", "India", 17.3850, 78.4867,
            json.dumps(["Thermal Interface Paste", "Polymer Medical Enclosures"]),
            json.dumps(["Aerospace PCB Assemblies", "Optical Encoders & Sensors"]),
            json.dumps({
                "Aerospace PCB Assemblies": {"qty": 1400, "unit": "units/mo", "spec": "10-layer high-density IPC Class 3", "certs": ["ISO 13485", "ISO 9001"]},
                "Thermal Interface Paste": {"qty": 3, "unit": "tons/mo", "spec": "5.0 W/mK biocompatible grade", "certs": ["ISO 13485"]},
                "Optical Encoders & Sensors": {"qty": 2200, "unit": "units/mo", "spec": "16-bit absolute encoder", "certs": ["ISO 13485"]},
            }),
            "Regulatory lock-in creates 6-month re-qualification lead time if primary PCB supplier is lost.",
            "Priya Reddy", "sourcing@novamed.demo", "+91-40-5550-4410",
            "verified", 1, utc_ago(days=27), utc_ago(days=2),
        ),
        (
            "COMP-005", "CMP-VANG-05", "Vanguard Heavy Robotics", "Industrial Automation",
            "6-axis articulated factory robots, servo drives, and autonomous warehouse AGVs. [Sample Demo Record]",
            "Ahmedabad, Gujarat", "India", 23.0225, 72.5714,
            json.dumps(["Aluminum Die-Cast Enclosures", "Enameled Copper Magnet Wire"]),
            json.dumps(["Precision Hybrid Bearings", "Optical Encoders & Sensors"]),
            json.dumps({
                "Aluminum Die-Cast Enclosures": {"qty": 95, "unit": "tons/mo", "spec": "A356-T6 structural housing", "certs": ["ISO 9001"]},
                "Precision Hybrid Bearings": {"qty": 4500, "unit": "units/mo", "spec": "6208 low-backlash robotics grade", "certs": ["ISO 9001"]},
                "Optical Encoders & Sensors": {"qty": 3100, "unit": "units/mo", "spec": "16-bit magnetic/optical feedback", "certs": ["ISO 9001"]},
                "Enameled Copper Magnet Wire": {"qty": 22, "unit": "tons/mo", "spec": "Class H 200C servo grade", "certs": ["ISO 9001"]},
            }),
            "Servo motor assembly line pauses if either copper wire or hybrid bearing shipments slip past 10 days.",
            "Devendra Shah", "materials@vanguardbot.demo", "+91-79-5550-5501",
            "verified", 1, utc_ago(days=22), utc_ago(days=3),
        ),
        (
            "COMP-006", "CMP-NORD-06", "Nordic Wind Drives GmbH", "Renewable Energy",
            "Offshore wind nacelle generators and pitch control drives seeking verified Asian & European backups. [Sample Demo Record]",
            "Munich, Bavaria", "Germany", 48.1351, 11.5820,
            json.dumps(["EV-Grade Silicon Electrical Steel", "Enameled Copper Magnet Wire"]),
            json.dumps(["Precision Hybrid Bearings"]),
            json.dumps({
                "EV-Grade Silicon Electrical Steel": {"qty": 210, "unit": "tons/mo", "spec": "0.27mm M19 grain-oriented", "certs": ["ISO 9001", "ISO 14001"]},
                "Precision Hybrid Bearings": {"qty": 1600, "unit": "units/mo", "spec": "Heavy-duty offshore grade", "certs": ["ISO 9001"]},
            }),
            "Expanding dual-source resilience program for 2027 generator ramp.",
            "Hannah Weber", "procurement@nordicwind.demo", "+49-89-5550-6600",
            "pending", 1, utc_ago(days=2), utc_ago(hours=6),
        ),
    ]
    cur.executemany(
        """INSERT INTO companies (
            id, company_code, name, industry, description, location, country, latitude, longitude,
            required_materials, required_components, monthly_requirements, production_dependency,
            contact_name, contact_email, contact_phone, verification_status, is_demo, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        companies,
    )

    # --- SUPPLIERS (Sample Demo Records) ---
    suppliers = [
        # --- ELECTRICAL STEEL CLUSTER (Flagship Recovery Scenario!) ---
        (
            "SUP-001", "SUP-HELI-01", "Helios Alloy Forgings", "Specialty Metallurgy",
            "Primary supplier of grain-oriented electrical steel coils and slit laminations for EV motors and grid transformers. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "CRGO Lamination Coils", "Low-Loss Motor Steel"]),
            "Electrical Steel",
            json.dumps({"grade": "M19 grain-oriented", "thickness": "0.27mm", "core_loss": "1.18 W/kg", "coating": "C5 inorganic", "alloy": "3.2% Si"}),
            420.0, 400.0, 45.0, "tons/mo",
            "Mumbai, Maharashtra", "India", 19.0760, 72.8777, 1600.0,
            json.dumps(["IATF 16949", "ISO 9001", "ISO 14001"]),
            7, 94.0, "Sandeep Nair", "dispatch@heliosalloys.demo", "+91-22-5551-0001",
            "active", "verified", 1, utc_ago(days=42), utc_ago(hours=2),
        ),
        (
            "SUP-006", "SUP-BHAR-06", "Bharat ElectroSteel Works", "Specialty Metallurgy",
            "Regional precision electrical steel slitter and annealing mill with dedicated EV motor grade production line and rapid Maharashtra dispatch. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "M19 Lamination Steel", "Non-Oriented Silicon Steel"]),
            "Electrical Steel",
            json.dumps({"grade": "M19 grain-oriented", "thickness": "0.27mm", "core_loss": "1.22 W/kg", "coating": "C5 inorganic", "alloy": "3.1% Si"}),
            520.0, 290.0, 260.0, "tons/mo",
            "Pimpri-Chinchwad, Pune", "India", 18.6298, 73.7997, 1400.0,
            json.dumps(["IATF 16949", "ISO 9001", "ISO 14001"]),
            6, 91.5, "Vikram Patil", "sales@bharatelectrosteel.demo", "+91-20-5551-0006",
            "active", "verified", 1, utc_ago(days=39), utc_ago(hours=4),
        ),
        (
            "SUP-007", "SUP-KAVE-07", "Kaveri Specialty Metals", "Specialty Metallurgy",
            "Southern India electrical steel processor supporting motor builders and renewable transformer OEMs. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "CRGO Lamination Coils", "Electrical Steel Strips"]),
            "Electrical Steel",
            json.dumps({"grade": "M23 / M19 compatible", "thickness": "0.27mm-0.30mm", "core_loss": "1.29 W/kg", "coating": "C4/C5", "alloy": "3.0% Si"}),
            300.0, 175.0, 140.0, "tons/mo",
            "Coimbatore, Tamil Nadu", "India", 11.0168, 76.9558, 1800.0,
            json.dumps(["ISO 9001", "ISO 14001"]),
            11, 86.0, "Lakshmi Narayanan", "orders@kaverimetals.demo", "+91-422-5551-0007",
            "active", "verified", 1, utc_ago(days=36), utc_ago(days=1),
        ),
        (
            "SUP-008", "SUP-DECC-08", "Deccan Precision Steels", "Specialty Metallurgy",
            "Emerging regional supplier of silicon steel laminations. Note: Verified historical reliability telemetry is not yet available. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "Motor Core Steel"]),
            "Electrical Steel",
            json.dumps({"grade": "M19 equivalent", "thickness": "0.27mm", "coating": "C5 inorganic"}),
            220.0, 145.0, 88.0, "tons/mo",
            "Hyderabad, Telangana", "India", 17.4401, 78.3489, 1200.0,
            json.dumps(["ISO 9001"]),
            13, None, "Ramesh Goud", "enquiries@deccansteels.demo", "+91-40-5551-0008",
            "active", "verified", 1, utc_ago(days=20), utc_ago(days=1),
        ),
        (
            "SUP-009", "SUP-NIPP-09", "Nippon Flux Materials", "Specialty Metallurgy",
            "High-volume Japanese manufacturer of ultra-low core-loss grain-oriented electrical steel for premium EV drivetrains. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "Ultra-Thin 0.23mm Electrical Steel", "CRGO Lamination Coils"]),
            "Electrical Steel",
            json.dumps({"grade": "M19 / Hi-B", "thickness": "0.27mm", "core_loss": "1.08 W/kg", "coating": "C5 inorganic", "alloy": "3.25% Si"}),
            950.0, 520.0, 480.0, "tons/mo",
            "Osaka, Kansai", "Japan", 34.6937, 135.5023, 12000.0,
            json.dumps(["IATF 16949", "ISO 9001", "ISO 14001", "AS9100"]),
            28, 97.2, "Kenji Takahashi", "global@nipponflux.demo", "+81-6-5551-0009",
            "active", "verified", 1, utc_ago(days=44), utc_ago(days=2),
        ),
        (
            "SUP-010", "SUP-STAH-10", "StahlWerk Ruhr GmbH", "Specialty Metallurgy",
            "European electrical steel rolling facility currently undergoing scheduled kiln refurbishment (inactive status). [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel", "M19 Lamination Steel"]),
            "Electrical Steel",
            json.dumps({"grade": "M19 grain-oriented", "thickness": "0.27mm", "core_loss": "1.20 W/kg", "coating": "C5"}),
            600.0, 0.0, 15.0, "tons/mo",
            "Stuttgart, Baden-Wuerttemberg", "Germany", 48.7758, 9.1829, 10000.0,
            json.dumps(["IATF 16949", "ISO 9001"]),
            35, 89.0, "Lukas Meyer", "export@stahlwerkruhr.demo", "+49-711-5551-0010",
            "inactive", "verified", 1, utc_ago(days=38), utc_ago(days=1),
        ),

        # --- COPPER MAGNET WIRE ---
        (
            "SUP-002", "SUP-INDC-02", "Indus Conductors Pvt Ltd", "Wire & Cables",
            "High-purity oxygen-free enameled copper magnet wire for EV stators and grid transformers. [Sample Demo Record]",
            json.dumps(["Enameled Copper Magnet Wire", "Rectangular Winding Wire"]),
            "Copper Conductors",
            json.dumps({"insulation": "Class H 200C", "diameter": "0.85mm", "purity": "99.99% OFC"}),
            180.0, 95.0, 62.0, "tons/mo",
            "Nashik, Maharashtra", "India", 19.9975, 73.7898, 1500.0,
            json.dumps(["ISO 9001", "IATF 16949"]),
            8, 90.5, "Amit Joshi", "sales@indusconductors.demo", "+91-253-5551-0002",
            "active", "verified", 1, utc_ago(days=35), utc_ago(hours=8),
        ),
        (
            "SUP-011", "SUP-VIND-11", "Vindhya Wire Tech", "Wire & Cables",
            "Alternative copper winding wire supplier with automated enameling towers and spare export capacity. [Sample Demo Record]",
            json.dumps(["Enameled Copper Magnet Wire", "Class H Magnet Wire"]),
            "Copper Conductors",
            json.dumps({"insulation": "Class H 200C", "diameter": "0.80mm-0.90mm", "purity": "99.97% ETP"}),
            210.0, 140.0, 95.0, "tons/mo",
            "Vadodara, Gujarat", "India", 22.3072, 73.1812, 2000.0,
            json.dumps(["ISO 9001", "ISO 14001"]),
            9, 88.2, "Neha Desai", "trade@vindhyawire.demo", "+91-265-5551-0011",
            "active", "verified", 1, utc_ago(days=29), utc_ago(days=1),
        ),

        # --- SiC POWER MODULES ---
        (
            "SUP-003", "SUP-VOLT-03", "VoltCore Semiconductors", "Power Electronics",
            "Silicon carbide automotive-grade half-bridge power modules for traction inverters and solar converters. [Sample Demo Record]",
            json.dumps(["SiC Power Modules", "IGBT Inverter Blocks"]),
            "Semiconductors",
            json.dumps({"voltage": "1200V", "current": "400A", "topology": "half-bridge", "grade": "automotive"}),
            6000.0, 3200.0, 1850.0, "units/mo",
            "Bengaluru, Karnataka", "India", 12.9352, 77.6245, 3500.0,
            json.dumps(["IATF 16949", "AEC-Q101", "ISO 9001"]),
            14, 92.8, "Siddharth Rao", "oem@voltcore.demo", "+91-80-5551-0003",
            "active", "verified", 1, utc_ago(days=33), utc_ago(hours=6),
        ),
        (
            "SUP-012", "SUP-SILK-12", "SinoSemicon Modules Ltd", "Power Electronics",
            "High-volume SiC power module packaging house serving global EV and solar inverter tiers. [Sample Demo Record]",
            json.dumps(["SiC Power Modules", "1200V Power Modules"]),
            "Semiconductors",
            json.dumps({"voltage": "1200V", "current": "400A", "topology": "half-bridge", "grade": "automotive/industrial"}),
            9500.0, 6200.0, 4100.0, "units/mo",
            "Shenzhen, Guangdong", "China", 22.5431, 114.0579, 9500.0,
            json.dumps(["IATF 16949", "ISO 9001", "AEC-Q101"]),
            21, 87.4, "Wei Chen", "intl@sinosemicon.demo", "+86-755-5551-0012",
            "active", "verified", 1, utc_ago(days=31), utc_ago(days=2),
        ),

        # --- PRECISION BEARINGS ---
        (
            "SUP-004", "SUP-ORBI-04", "Orbital Precision Bearings", "Precision Components",
            "Ceramic-ball hybrid bearings rated for 18,000 RPM EV traction motors and 6-axis industrial robots. [Sample Demo Record]",
            json.dumps(["Precision Hybrid Bearings", "Ceramic Ball Bearings", "Low-Backlash Bearings"]),
            "Bearings & Motion",
            json.dumps({"series": "6208", "type": "ceramic hybrid", "max_rpm": "18000", "friction": "low"}),
            15000.0, 8200.0, 5400.0, "units/mo",
            "Jamshedpur, Jharkhand", "India", 22.8046, 86.2029, 2500.0,
            json.dumps(["ISO 9001", "IATF 16949"]),
            10, 93.1, "Arjun Verma", "dispatch@orbitalbearings.demo", "+91-657-5551-0004",
            "active", "verified", 1, utc_ago(days=32), utc_ago(hours=12),
        ),
        (
            "SUP-013", "SUP-RAJA-13", "Rajkot Motion Systems", "Precision Components",
            "Alternative precision bearing manufacturer with ISO 9001 certification; ceramic hybrid capacity is limited. [Sample Demo Record]",
            json.dumps(["Precision Hybrid Bearings", "Standard Industrial Bearings"]),
            "Bearings & Motion",
            json.dumps({"series": "6208", "type": "steel/hybrid", "max_rpm": "15000"}),
            10000.0, 4800.0, 2900.0, "units/mo",
            "Rajkot, Gujarat", "India", 22.3039, 70.8022, 1800.0,
            json.dumps(["ISO 9001"]),
            12, 81.5, "Hitesh Patel", "sales@rajkotmotion.demo", "+91-281-5551-0013",
            "limited", "verified", 1, utc_ago(days=25), utc_ago(days=1),
        ),

        # --- THERMAL INTERFACE PASTE ---
        (
            "SUP-005", "SUP-THER-05", "ThermShield Chemicals", "Specialty Chemicals",
            "Dielectric silicone-free thermal interface compounds for power electronics and medical diagnostics. [Sample Demo Record]",
            json.dumps(["Thermal Interface Paste", "Dielectric Gap Fillers"]),
            "Thermal Materials",
            json.dumps({"conductivity": "5.2 W/mK", "base": "silicone-free", "grade": "industrial/medical"}),
            25.0, 16.0, 9.5, "tons/mo",
            "Navi Mumbai, Maharashtra", "India", 19.0330, 73.0297, 2200.0,
            json.dumps(["ISO 14001", "ISO 13485", "ISO 9001"]),
            5, 95.0, "Kavita Menon", "supply@thermshield.demo", "+91-22-5551-0005",
            "active", "verified", 1, utc_ago(days=28), utc_ago(hours=10),
        ),

        # --- AEROSPACE PCB, TITANIUM, ENCLOSURES, BATTERY, SENSORS ---
        (
            "SUP-014", "SUP-CIRC-14", "CircuitCraft Avionics", "Electronics Manufacturing",
            "High-reliability rigid-flex PCB assemblies for avionics and medical diagnostic consoles. [Sample Demo Record]",
            json.dumps(["Aerospace PCB Assemblies", "Medical HDI PCBs"]),
            "PCB Assemblies",
            json.dumps({"layers": "10-12", "class": "IPC Class 3", "type": "rigid-flex"}),
            3500.0, 1900.0, 720.0, "units/mo",
            "Chennai, Tamil Nadu", "India", 12.9815, 80.2180, 3000.0,
            json.dumps(["AS9100", "ISO 13485", "ISO 9001"]),
            16, 90.0, "Suresh Kumar", "rfq@circuitcraft.demo", "+91-44-5551-0014",
            "active", "verified", 1, utc_ago(days=24), utc_ago(days=1),
        ),
        (
            "SUP-015", "SUP-TITA-15", "TitanForge AeroMetals", "Specialty Metallurgy",
            "Aerospace titanium bars and forgings certified to AMS 4928 Grade 5. [Sample Demo Record]",
            json.dumps(["Titanium Alloy Bar Ti-6Al-4V", "Aerospace Forgings"]),
            "Titanium Alloys",
            json.dumps({"grade": "Grade 5 Ti-6Al-4V", "standard": "AMS 4928", "condition": "annealed"}),
            75.0, 42.0, 22.0, "tons/mo",
            "Hyderabad, Telangana", "India", 17.3616, 78.4747, 4000.0,
            json.dumps(["AS9100", "ISO 9001"]),
            18, 92.0, "Nikhil Sharma", "aero@titanforge.demo", "+91-40-5551-0015",
            "active", "verified", 1, utc_ago(days=23), utc_ago(days=2),
        ),
        (
            "SUP-016", "SUP-ALUM-16", "WestCoast DieCast", "Castings & Enclosures",
            "Structural A356-T6 aluminum housings for robotics, EV battery trays, and solar inverters. [Sample Demo Record]",
            json.dumps(["Aluminum Die-Cast Enclosures", "EV Battery Housings"]),
            "Aluminum Castings",
            json.dumps({"alloy": "A356-T6", "process": "HPDC"}),
            220.0, 125.0, 80.0, "tons/mo",
            "Pune, Maharashtra", "India", 18.5900, 73.7389, 1600.0,
            json.dumps(["ISO 9001", "ISO 14001"]),
            9, 88.8, "Prasad Kulkarni", "sales@westcoastdiecast.demo", "+91-20-5551-0016",
            "active", "verified", 1, utc_ago(days=19), utc_ago(days=1),
        ),
        # Pending Verification + Missing Fields demo record
        (
            "SUP-017", "SUP-NOVA-17", "NovaCell Vietnam JSC", "Energy Storage",
            "Prismatic LFP battery cell manufacturer awaiting verification. Reliability score unavailable until audited. [Sample Demo Record]",
            json.dumps(["LFP Battery Cells", "Optical Encoders & Sensors"]),
            "Energy Storage",
            json.dumps({"voltage": "3.2V", "capacity": "280Ah", "chemistry": "LFP"}),
            25000.0, 19000.0, 11000.0, "units/mo",
            "Ho Chi Minh City", "Vietnam", 10.8231, 106.6297, 6500.0,
            json.dumps(["ISO 9001"]),
            22, None, "Minh Nguyen", "export@novacell.demo", "+84-28-5551-0017",
            "active", "pending", 1, utc_ago(days=3), utc_ago(hours=5),
        ),
        # Intentional Near-Duplicate Record for Admin Data Quality duplicate detection demo!
        (
            "SUP-018", "SUP-BHAR-18", "Bharat Electro-Steel Works Ltd", "Specialty Metallurgy",
            "Duplicate candidate entry imported from legacy spreadsheet — requires admin deduplication review. [Sample Demo Record]",
            json.dumps(["EV-Grade Silicon Electrical Steel"]),
            "Electrical Steel",
            json.dumps({"grade": "M19", "thickness": "0.27mm"}),
            500.0, 280.0, None, "tons/mo",
            "Pimpri-Chinchwad, Pune", "India", 18.6310, 73.8010, 1400.0,
            json.dumps(["ISO 9001"]),
            None, None, "V. Patil", "sales@bharatelectrosteel.demo", "+91-20-5551-0006",
            "active", "pending", 1, utc_ago(days=1), utc_ago(hours=2),
        ),
        # Optical encoders
        (
            "SUP-019", "SUP-OPTI-19", "OptiSense Metrology", "Sensors & Controls",
            "16-bit absolute optical and magnetic encoders for robotic joints and medical imaging gantries. [Sample Demo Record]",
            json.dumps(["Optical Encoders & Sensors", "Servo Feedback Modules"]),
            "Sensors & Controls",
            json.dumps({"resolution": "16-bit", "type": "absolute optical", "grade": "medical/robotics"}),
            9000.0, 5400.0, 3200.0, "units/mo",
            "Bengaluru, Karnataka", "India", 13.0358, 77.5970, 3200.0,
            json.dumps(["ISO 13485", "ISO 9001"]),
            11, 91.2, "Divya Krishnan", "sales@optisense.demo", "+91-80-5551-0019",
            "active", "verified", 1, utc_ago(days=26), utc_ago(days=1),
        ),
    ]
    cur.executemany(
        """INSERT INTO suppliers (
            id, supplier_code, name, industry, description, products, material_category, specifications,
            production_capacity, monthly_supply_capacity, available_inventory, capacity_unit,
            location, country, latitude, longitude, delivery_radius_km, certifications,
            lead_time_days, reliability_score, contact_name, contact_email, contact_phone,
            operational_status, verification_status, is_demo, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        suppliers,
    )

    # --- RELATIONSHIPS (Company <-> Supplier <-> Material) ---
    relationships = [
        # Apex Precision Motors (Flagship!)
        ("REL-001", "COMP-001", "SUP-001", "EV-Grade Silicon Electrical Steel", "raw_material", 120, "tons/mo", 100, "critical", "high", "active", "SINGLE-SOURCE: Sole supplier for EV motor stator laminations.", utc_ago(days=40)),
        ("REL-002", "COMP-001", "SUP-002", "Enameled Copper Magnet Wire", "raw_material", 45, "tons/mo", 100, "high", "medium", "active", "SINGLE-SOURCE: Primary Class H stator winding wire.", utc_ago(days=35)),
        ("REL-003", "COMP-001", "SUP-003", "SiC Power Modules", "component", 2400, "units/mo", 100, "critical", "high", "active", "SINGLE-SOURCE: 1200V traction inverter core module.", utc_ago(days=33)),
        ("REL-004", "COMP-001", "SUP-004", "Precision Hybrid Bearings", "component", 2660, "units/mo", 70, "high", "medium", "active", "Primary bearing allocation (70/30 dual-source).", utc_ago(days=32)),
        ("REL-005", "COMP-001", "SUP-013", "Precision Hybrid Bearings", "component", 1140, "units/mo", 30, "medium", "medium", "backup", "Secondary backup bearing allocation.", utc_ago(days=25)),
        ("REL-006", "COMP-001", "SUP-005", "Thermal Interface Paste", "raw_material", 6, "tons/mo", 100, "medium", "low", "active", "Dielectric cooling paste for inverter assembly.", utc_ago(days=28)),

        # Meridian Aerospace Components
        ("REL-007", "COMP-002", "SUP-001", "EV-Grade Silicon Electrical Steel", "raw_material", 35, "tons/mo", 100, "critical", "high", "active", "Shared critical dependency on Helios Alloy Forgings.", utc_ago(days=34)),
        ("REL-008", "COMP-002", "SUP-015", "Titanium Alloy Bar Ti-6Al-4V", "raw_material", 30, "tons/mo", 100, "critical", "high", "active", "AMS 4928 flight-critical structural material.", utc_ago(days=23)),
        ("REL-009", "COMP-002", "SUP-004", "Precision Hybrid Bearings", "component", 1200, "units/mo", 100, "high", "high", "active", "Actuator high-temp bearing assembly.", utc_ago(days=30)),
        ("REL-010", "COMP-002", "SUP-014", "Aerospace PCB Assemblies", "component", 850, "units/mo", 100, "critical", "high", "active", "IPC Class 3 avionics board.", utc_ago(days=24)),

        # Helios Grid Energy Systems
        ("REL-011", "COMP-003", "SUP-001", "EV-Grade Silicon Electrical Steel", "raw_material", 100, "tons/mo", 62, "critical", "high", "active", "Primary CRGO steel supplier — creates concentration risk!", utc_ago(days=30)),
        ("REL-012", "COMP-003", "SUP-007", "EV-Grade Silicon Electrical Steel", "raw_material", 60, "tons/mo", 38, "high", "medium", "active", "Secondary regional steel supplier.", utc_ago(days=29)),
        ("REL-013", "COMP-003", "SUP-002", "Enameled Copper Magnet Wire", "raw_material", 55, "tons/mo", 100, "high", "medium", "active", "Grid transformer winding coils.", utc_ago(days=28)),
        ("REL-014", "COMP-003", "SUP-003", "SiC Power Modules", "component", 1800, "units/mo", 100, "critical", "high", "active", "Shared SiC module dependency with Apex.", utc_ago(days=27)),

        # NovaMed Diagnostics
        ("REL-015", "COMP-004", "SUP-014", "Aerospace PCB Assemblies", "component", 1400, "units/mo", 100, "critical", "high", "active", "ISO 13485 regulatory lock-in PCB assembly.", utc_ago(days=24)),
        ("REL-016", "COMP-004", "SUP-005", "Thermal Interface Paste", "raw_material", 3, "tons/mo", 100, "medium", "low", "active", "Ultrasound probe cooling paste.", utc_ago(days=24)),
        ("REL-017", "COMP-004", "SUP-019", "Optical Encoders & Sensors", "component", 2200, "units/mo", 100, "high", "high", "active", "Imaging gantry position encoders.", utc_ago(days=22)),

        # Vanguard Heavy Robotics
        ("REL-018", "COMP-005", "SUP-016", "Aluminum Die-Cast Enclosures", "raw_material", 95, "tons/mo", 100, "high", "medium", "active", "A356-T6 robotic arm housings.", utc_ago(days=19)),
        ("REL-019", "COMP-005", "SUP-004", "Precision Hybrid Bearings", "component", 4500, "units/mo", 100, "critical", "high", "active", "Joint low-backlash hybrid bearings.", utc_ago(days=22)),
        ("REL-020", "COMP-005", "SUP-019", "Optical Encoders & Sensors", "component", 3100, "units/mo", 100, "high", "medium", "active", "Servo joint feedback sensors.", utc_ago(days=21)),
        ("REL-021", "COMP-005", "SUP-011", "Enameled Copper Magnet Wire", "raw_material", 22, "tons/mo", 100, "medium", "low", "active", "Servo motor winding wire.", utc_ago(days=20)),
    ]
    cur.executemany(
        """INSERT INTO relationships (
            id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit,
            dependency_pct, essentiality, switching_difficulty, status, notes, created_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        relationships,
    )

    # --- INITIAL SAMPLE ENQUIRY (so Supplier Portal has live incoming item immediately) ---
    enquiries = [
        (
            "ENQ-001", None, "COMP-003", "SUP-006", "EV-Grade Silicon Electrical Steel",
            50.0, "tons/mo", 10,
            "Seeking proactive dual-source qualification quote for 50 tons/month of 0.27mm M19 electrical steel for Q1 inverter transformer builds.",
            "pending", None, None, None, 93.4, utc_ago(hours=18), utc_ago(hours=18),
        ),
        (
            "ENQ-002", None, "COMP-001", "SUP-011", "Enameled Copper Magnet Wire",
            20.0, "tons/mo", 12,
            "Evaluating secondary backup allocation for Class H 200C magnet wire to lower single-source exposure.",
            "quoted", "We can reserve 25 tons/month immediately with 9-day delivery to Pune. Sample coil ready for qualification.",
            9, 25.0, 86.2, utc_ago(days=5), utc_ago(days=3),
        ),
    ]
    cur.executemany(
        """INSERT INTO enquiries (
            id, disruption_id, company_id, supplier_id, material_name, required_quantity, unit,
            target_lead_time_days, message, status, supplier_response, quoted_lead_time_days,
            quoted_capacity, match_score, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        enquiries,
    )

    # --- AUDIT LOGS ---
    logs = [
        ("USR-ADMIN", "Ananya Deshmukh (Demo Admin)", "admin", "SEED_DEMO_DATA", "system", "INIT", "Initialized LIFELINE GRAPH with sample demo companies, suppliers, and relationships.", utc_ago(days=45)),
        ("USR-ADMIN", "Ananya Deshmukh (Demo Admin)", "admin", "VERIFY_SUPPLIER", "supplier", "SUP-006", "Verified Bharat ElectroSteel Works (Sample Demo Record).", utc_ago(days=15)),
        ("USR-COMP1", "Rajesh Kulkarni (Apex Motors)", "company", "SEND_ENQUIRY", "enquiry", "ENQ-002", "Sent dual-source backup enquiry to Vindhya Wire Tech for Enameled Copper Magnet Wire.", utc_ago(days=5)),
        ("USR-ADMIN", "Ananya Deshmukh (Demo Admin)", "admin", "FLAG_DUPLICATE", "supplier", "SUP-018", "Auto-detected potential duplicate between SUP-006 and SUP-018 (name & phone match).", utc_ago(hours=2)),
        ("USR-COMP2", "Dr. Meera Iyer (Meridian Aero)", "company", "RISK_REVIEW", "supplier", "SUP-001", "Reviewed shared concentration risk on Helios Alloy Forgings across 3 manufacturers.", utc_ago(hours=6)),
    ]
    cur.executemany(
        "INSERT INTO audit_logs (actor_id, actor_name, actor_role, action, entity_type, entity_id, details, created_at) VALUES (?,?,?,?,?,?,?,?)",
        logs,
    )
