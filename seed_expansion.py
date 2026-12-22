"""
LIFELINE GRAPH — Idempotent Expansion Seed Data (+50 Companies, +50 Suppliers & Relationships)
All records are clearly flagged is_demo = 1 (Sample Demonstration Data).
Safe to run repeatedly or automatically on server startup via init_db().
"""

import json
import sqlite3
from datetime import datetime, timezone, timedelta


def _ago(days: int = 10) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


# 12 diverse material ecosystems with real specifications & certs
ECOSYSTEMS = [
    {
        "category": "Electrical Steel",
        "materials": ["EV-Grade Silicon Electrical Steel", "M19 Lamination Steel", "CRGO Transformer Steel"],
        "unit": "tons/mo",
        "spec": {"grade": "M19", "thickness": "0.27mm", "core_loss": "<= 1.25 W/kg"},
        "certs": ["IATF 16949", "ISO 9001"],
        "industry": "Automotive & EV",
    },
    {
        "category": "Copper Conductors",
        "materials": ["Enameled Copper Magnet Wire", "Oxygen-Free Copper Busbar", "High-Voltage EV Harness"],
        "unit": "tons/mo",
        "spec": {"purity": "99.97% OFC", "insulation": "Class H 200C", "standard": "IEC 60317"},
        "certs": ["ISO 9001", "ISO 14001"],
        "industry": "Electrical & Powertrain",
    },
    {
        "category": "Semiconductors",
        "materials": ["SiC Power Modules", "Automotive MCU 32-bit", "IGBT Inverter Chips"],
        "unit": "units/mo",
        "spec": {"voltage": "1200V", "current": "400A", "package": "half-bridge"},
        "certs": ["IATF 16949", "AEC-Q100"],
        "industry": "Electronics & Semiconductors",
    },
    {
        "category": "Bearings & Motion",
        "materials": ["Precision Hybrid Bearings", "Linear Ball Guides", "Planetary Gearboxes"],
        "unit": "units/mo",
        "spec": {"series": "6208 ceramic", "tolerance": "ABEC-7", "rpm_max": "24000"},
        "certs": ["ISO 9001", "IATF 16949"],
        "industry": "Industrial Automation",
    },
    {
        "category": "Thermal Materials",
        "materials": ["Thermal Interface Paste", "Phase Change Gap Pads", "Liquid Cooling Cold Plates"],
        "unit": "kg/mo",
        "spec": {"conductivity": "5.2 W/mK", "type": "silicone-free", "dielectric": "8 kV/mm"},
        "certs": ["ISO 9001", "RoHS"],
        "industry": "Thermal & Cooling Systems",
    },
    {
        "category": "PCB Assemblies",
        "materials": ["Aerospace PCB Assemblies", "Rigid-Flex HDI Boards", "BMS Control PCBs"],
        "unit": "units/mo",
        "spec": {"layers": "12-layer HDI", "standard": "IPC Class 3", "tg": "180C"},
        "certs": ["AS9100", "ISO 9001"],
        "industry": "Aerospace & Defense",
    },
    {
        "category": "Titanium Alloys",
        "materials": ["Titanium Alloy Bar Ti-6Al-4V", "Inconel 718 Forgings", "Aerospace Grade Fasteners"],
        "unit": "tons/mo",
        "spec": {"grade": "Ti-6Al-4V", "standard": "AMS 4928", "condition": "annealed"},
        "certs": ["AS9100", "NADCAP"],
        "industry": "Aerospace & Defense",
    },
    {
        "category": "Aluminum Castings",
        "materials": ["Aluminum Die-Cast Enclosures", "A356-T6 Structural Castings", "Battery Tray Extrusions"],
        "unit": "units/mo",
        "spec": {"alloy": "A356-T6", "wall_min": "2.5mm", "leak_test": "IP67"},
        "certs": ["IATF 16949", "ISO 14001"],
        "industry": "Automotive & EV",
    },
    {
        "category": "Energy Storage",
        "materials": ["Prismatic LFP Battery Cells", "Cylindrical 21700 NMC Cells", "Solid-State Separator Film"],
        "unit": "units/mo",
        "spec": {"chemistry": "LFP 3.2V", "capacity": "280Ah", "cycle_life": "6000 cycles"},
        "certs": ["ISO 9001", "UL 1973"],
        "industry": "Renewable Energy",
    },
    {
        "category": "Sensors & Controls",
        "materials": ["Optical Encoders & Sensors", "Industrial LiDAR Modules", "Current Hall Sensors"],
        "unit": "units/mo",
        "spec": {"resolution": "20-bit", "protocol": "BiSS-C / CAN", "ip_rating": "IP65"},
        "certs": ["ISO 9001", "CE"],
        "industry": "Robotics & Motion",
    },
    {
        "category": "Medical Polymers",
        "materials": ["Medical-Grade PEEK Polymer", "Biocompatible Silicone Tubing", "Sterile Barrier Tyvek Film"],
        "unit": "kg/mo",
        "spec": {"grade": "USP Class VI", "sterilization": "EtO / Gamma", "melt_flow": "high"},
        "certs": ["ISO 13485", "ISO 9001"],
        "industry": "Medical Devices",
    },
    {
        "category": "Rare Earth Magnets",
        "materials": ["NdFeB Sintered Magnets", "SmCo High-Temp Magnets", "Ferrite Motor Arcs"],
        "unit": "tons/mo",
        "spec": {"grade": "N52SH", "coating": "Ni-Cu-Ni", "temp_max": "150C"},
        "certs": ["IATF 16949", "ISO 14001"],
        "industry": "Automotive & EV",
    },
]

# 50 realistic industrial cities across India & global supply hubs
LOCATIONS = [
    ("Pune, Maharashtra", "India", 18.5204, 73.8567),
    ("Mumbai, Maharashtra", "India", 19.0760, 72.8777),
    ("Chennai, Tamil Nadu", "India", 13.0827, 80.2707),
    ("Bengaluru, Karnataka", "India", 12.9716, 77.5946),
    ("Hyderabad, Telangana", "India", 17.3850, 78.4867),
    ("Ahmedabad, Gujarat", "India", 23.0225, 72.5714),
    ("Surat, Gujarat", "India", 21.1702, 72.8311),
    ("Vadodara, Gujarat", "India", 22.3072, 73.1812),
    ("Rajkot, Gujarat", "India", 22.3039, 70.8022),
    ("Jamshedpur, Jharkhand", "India", 22.8046, 86.2029),
    ("Coimbatore, Tamil Nadu", "India", 11.0168, 76.9558),
    ("Hosur, Tamil Nadu", "India", 12.7409, 77.8253),
    ("Noida, Uttar Pradesh", "India", 28.5355, 77.3910),
    ("Gurugram, Haryana", "India", 28.4595, 77.0266),
    ("Faridabad, Haryana", "India", 28.4089, 77.3178),
    ("Manesar, Haryana", "India", 28.3516, 76.9403),
    ("Nashik, Maharashtra", "India", 19.9975, 73.7898),
    ("Aurangabad, Maharashtra", "India", 19.8762, 75.3433),
    ("Nagpur, Maharashtra", "India", 21.1458, 79.0882),
    ("Kochi, Kerala", "India", 9.9312, 76.2673),
    ("Thiruvananthapuram, Kerala", "India", 8.5241, 76.9366),
    ("Kolkata, West Bengal", "India", 22.5726, 88.3639),
    ("Visakhapatnam, Andhra Pradesh", "India", 17.6868, 83.2185),
    ("Indore, Madhya Pradesh", "India", 22.7196, 75.8577),
    ("Jaipur, Rajasthan", "India", 26.9124, 75.7873),
    ("Ludhiana, Punjab", "India", 30.9010, 75.8573),
    ("Mysuru, Karnataka", "India", 12.2958, 76.6394),
    ("Bhopal, Madhya Pradesh", "India", 23.2599, 77.4126),
    ("Sanand, Gujarat", "India", 22.9912, 72.3818),
    ("Sri City, Andhra Pradesh", "India", 13.5568, 80.0252),
    ("Munich, Bavaria", "Germany", 48.1351, 11.5820),
    ("Stuttgart, Baden-Wurttemberg", "Germany", 48.7758, 9.1829),
    ("Frankfurt, Hesse", "Germany", 50.1109, 8.6821),
    ("Tokyo, Kanto", "Japan", 35.6762, 139.6503),
    ("Osaka, Kansai", "Japan", 34.6937, 135.5023),
    ("Nagoya, Aichi", "Japan", 35.1815, 136.9066),
    ("Seoul, Gyeonggi", "South Korea", 37.5665, 126.9780),
    ("Busan, Yeongnam", "South Korea", 35.1796, 129.0756),
    ("Taipei, Taiwan", "Taiwan", 25.0330, 121.5654),
    ("Hsinchu, Taiwan", "Taiwan", 24.8138, 120.9675),
    ("Singapore", "Singapore", 1.3521, 103.8198),
    ("Austin, Texas", "USA", 30.2672, -97.7431),
    ("Detroit, Michigan", "USA", 42.3314, -83.0458),
    ("San Jose, California", "USA", 37.3382, -121.8863),
    ("Monterrey, Nuevo Leon", "Mexico", 25.6866, -100.3161),
    ("Milan, Lombardy", "Italy", 45.4642, 9.1900),
    ("Zurich, Switzerland", "Switzerland", 47.3769, 8.5417),
    ("Eindhoven, Netherlands", "Netherlands", 51.4416, 5.4697),
    ("Ho Chi Minh City", "Vietnam", 10.8231, 106.6297),
    ("Penang, Malaysia", "Malaysia", 5.4141, 100.3288),
]

COMPANY_NAMES = [
    "Deccan EV Powertrains", "Sahyadri Robotics Ltd", "Coromandel Wind Systems", "Vindhya Rail Dynamics",
    "Narmada MedTech Devices", "Malabar Marine Drives", "Konkan Aerospace Controls", "Aravalli Solar Inverters",
    "Nilgiri Precision CNC", "Satpura Defense Optics", "Tapti Battery Systems", "Godavari Traction Corp",
    "Kaveri Smart Sensors", "Kalinga Steel Fabrication", "Ganga Clean Hydrogen", "Brahmaputra Grid Tech",
    "Indira Drone Systems", "Chola Autonomous Mobility", "Maratha Heavy Forgings", "Pallava Electronics Mfg",
    "Vanguard MicroSystems", "Zenith Orbital Structures", "NovaGrid Energy Storage", "TitanMotion Robotics",
    "AeroPulse Avionics", "VoltEdge Commercial EV", "MedCore Diagnostics", "Solstice Photovoltaic",
    "Polaris Cryo Logistics", "QuantumDrive Industrial", "Helix Surgical Instruments", "Stratos UAV Dynamics",
    "CobaltFree Mobility", "Aurora Semiconductor Fab", "Vertex Rail Signaling", "OmniCharge EV Infra",
    "PrimeForge Heavy Equip", "EcoTorque Tractors", "HyperFlow Hydraulics", "ClearSight Optical Labs",
    "NextGen Turbine Works", "NordicWind Nacelles", "BavariaDrive Systems", "Kyoto Mechatronics",
    "HanRiver EV Components", "PacificCoast Marine Tech", "GreatLakes Tooling Corp", "AlpsMed Implantables",
    "Benelux Litho Systems", "Mekong Smart Assembly",
]

SUPPLIER_NAMES = [
    "Shree Durga Specialty Alloys", "Mahalaxmi Electro-Laminations", "Kovai Copper Drawers", "Tunga Magnet Wire",
    "Bhilai Precision Steels", "Chakan Silicon Carbide", "Peenya Semi Devices", "Oragadam Power Chips",
    "GIDC Hybrid Bearings", "Tambaram Motion Parts", "Pimpri Thermal Tech", "Bhosari Cooling Plates",
    "Bhiwadi Multi-Layer PCB", "Whitefield HDI Circuits", "Secunderabad Avionics PCB", "Visakha Titanium Forge",
    "Gwalior Aero Fasteners", "Dharwad Alloy Castings", "Hosur Structural DieCast", "SriCity LFP Cellworks",
    "Chitradurga Battery Tech", "Guindy Optical Encoders", "Hinjewadi Smart Sensors", "Baddi Medical Polymers",
    "Vapi Sterile Silicones", "Ankleshwar PEEK Resins", "Durgapur Rare Magnets", "Rourkela Motor Arcs",
    "Howrah Flux Steel", "Alwar Winding Coils", "Kundli IGBT Modules", "Manesar Ball Guides",
    "Thane Gap Pads", "Navi Mumbai Rigid-Flex", "Talegaon Inconel Works", "Ranjangaon Battery Trays",
    "Sriperumbudur Solid Cells", "Kakkanad LiDAR Optics", "Thiruvalla Bio-Tubing", "Mysuru NdFeB Sintering",
    "RheinMetallurgy GmbH", "Swabian Bearing Works", "Kansai Silicon Foundry", "Chubu Magnetics KK",
    "Yeongnam Cell Systems", "Formosa HDI Express", "Straits Semi Packaging", "LoneStar Titanium Supply",
    "Lombardy Precision Gear", "Lowlands Optical Sensors",
]


def seed_expansion(conn: sqlite3.Connection) -> dict:
    """Idempotently inserts +50 companies, +50 suppliers, and realistic multi-tier relationships."""
    cur = conn.cursor()
    added_companies = 0
    added_suppliers = 0
    added_relationships = 0

    # --- +50 COMPANIES (COMP-101 .. COMP-150) ---
    for i, name in enumerate(COMPANY_NAMES):
        idx = i + 1
        cid = f"COMP-{100 + idx}"
        if cur.execute("SELECT 1 FROM companies WHERE id = ?", (cid,)).fetchone():
            continue
        code = f"CMP-EX-{idx:03d}"
        eco_a = ECOSYSTEMS[i % len(ECOSYSTEMS)]
        eco_b = ECOSYSTEMS[(i + 3) % len(ECOSYSTEMS)]
        loc, country, lat, lon = LOCATIONS[i % len(LOCATIONS)]
        # Slight realistic coordinate jitter so clustered markers separate nicely
        lat = round(lat + ((i % 7) - 3) * 0.045, 4)
        lon = round(lon + ((i % 5) - 2) * 0.045, 4)

        mat_a = eco_a["materials"][i % len(eco_a["materials"])]
        mat_b = eco_b["materials"][(i + 1) % len(eco_b["materials"])]
        qty_a = 40 + (i * 13) % 240
        qty_b = 25 + (i * 17) % 180
        monthly_req = {
            mat_a: {"qty": qty_a, "unit": eco_a["unit"], "spec": " ".join(f"{k} {v}" for k, v in eco_a["spec"].items()), "certs": eco_a["certs"]},
            mat_b: {"qty": qty_b, "unit": eco_b["unit"], "spec": " ".join(f"{k} {v}" for k, v in eco_b["spec"].items()), "certs": eco_b["certs"]},
        }
        ver_status = "pending" if i % 9 == 0 else "verified"
        cur.execute(
            """INSERT OR IGNORE INTO companies (
                id, company_code, name, industry, description, location, country, latitude, longitude,
                required_materials, required_components, monthly_requirements, production_dependency,
                contact_name, contact_email, contact_phone, verification_status, is_demo, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                cid, code, name, eco_a["industry"],
                f"Enterprise manufacturer specializing in {eco_a['industry'].lower()} assemblies and high-reliability systems. [Sample Demo Record]",
                loc, country, lat, lon,
                json.dumps([mat_a]),
                json.dumps([mat_b]),
                json.dumps(monthly_req),
                f"Critical production line depends on timely supply of {mat_a} and {mat_b}.",
                f"Procurement Lead #{idx}",
                f"procurement.{idx}@demo-{code.lower()}.example",
                f"+91-20-5550-{1000 + idx}",
                ver_status, 1, _ago(days=12 + (i % 25)), _ago(days=i % 7),
            ),
        )
        added_companies += 1

    # --- +50 SUPPLIERS (SUP-101 .. SUP-150) ---
    for i, name in enumerate(SUPPLIER_NAMES):
        idx = i + 1
        sid = f"SUP-{100 + idx}"
        if cur.execute("SELECT 1 FROM suppliers WHERE id = ?", (sid,)).fetchone():
            continue
        code = f"SUP-EX-{idx:03d}"
        eco = ECOSYSTEMS[i % len(ECOSYSTEMS)]
        loc, country, lat, lon = LOCATIONS[(i + 5) % len(LOCATIONS)]
        lat = round(lat + ((i % 6) - 2.5) * 0.055, 4)
        lon = round(lon + ((i % 4) - 1.5) * 0.055, 4)

        products = eco["materials"][:]
        # Intentional data completeness realism (~10% have unavailable optional fields)
        missing_some = (i % 10 == 4)
        prod_cap = 350 + (i * 45) % 900
        spare_cap = None if missing_some else (90 + (i * 23) % 360)
        inv = None if (i % 8 == 3) else (40 + (i * 19) % 240)
        lead_time = None if missing_some else (4 + (i * 3) % 24)
        reliability = None if (i % 7 == 2) else round(78.0 + (i * 3.1) % 21.0, 1)
        certs = [] if (i % 11 == 5) else eco["certs"]

        if i % 14 == 0:
            op_status = "limited"
        elif i % 23 == 0:
            op_status = "inactive"
        else:
            op_status = "active"
        ver_status = "pending" if i % 8 == 0 else "verified"

        cur.execute(
            """INSERT OR IGNORE INTO suppliers (
                id, supplier_code, name, industry, description, products, material_category, specifications,
                production_capacity, monthly_supply_capacity, available_inventory, capacity_unit,
                location, country, latitude, longitude, delivery_radius_km, certifications,
                lead_time_days, reliability_score, contact_name, contact_email, contact_phone,
                operational_status, verification_status, is_demo, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                sid, code, name, eco["industry"],
                f"Qualified supplier of {eco['category'].lower()} materials serving regional and global manufacturers. [Sample Demo Record]",
                json.dumps(products), eco["category"], json.dumps(eco["spec"]),
                prod_cap, spare_cap, inv, eco["unit"],
                loc, country, lat, lon,
                600 + (i * 150) % 4500, json.dumps(certs),
                lead_time, reliability,
                f"Supply Desk #{idx}",
                f"sales.{idx}@demo-{code.lower()}.example",
                f"+91-22-5551-{2000 + idx}",
                op_status, ver_status, 1, _ago(days=15 + (i % 30)), _ago(days=i % 5),
            ),
        )
        added_suppliers += 1

    # --- Link new companies to primary + secondary suppliers for realistic risk topology ---
    for i in range(len(COMPANY_NAMES)):
        idx = i + 1
        cid = f"COMP-{100 + idx}"
        rid_p = f"REL-{200 + idx}"
        if not cur.execute("SELECT 1 FROM relationships WHERE id = ?", (rid_p,)).fetchone():
            eco_a = ECOSYSTEMS[i % len(ECOSYSTEMS)]
            mat_a = eco_a["materials"][i % len(eco_a["materials"])]
            # Match to a supplier in the exact same ecosystem index
            sup_num = 101 + (i % len(SUPPLIER_NAMES))
            sid = f"SUP-{sup_num}"
            is_single = (i % 3 != 0)  # ~66% single-source creates realistic analysis findings!
            dep_pct = 100.0 if is_single else 65.0
            ess = "critical" if i % 2 == 0 else "high"
            sw = "high" if i % 4 == 0 else "medium"
            cur.execute(
                """INSERT OR IGNORE INTO relationships (
                    id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit,
                    dependency_pct, essentiality, switching_difficulty, status, notes, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    rid_p, cid, sid, mat_a, "raw_material",
                    float(40 + (i * 13) % 240), eco_a["unit"], dep_pct, ess, sw, "active",
                    "[Sample Demo Relationship]", _ago(days=10 + (i % 20)),
                ),
            )
            added_relationships += 1

        # Add a second component dependency link for richer graphs & heatmaps
        rid_s = f"REL-{300 + idx}"
        if not cur.execute("SELECT 1 FROM relationships WHERE id = ?", (rid_s,)).fetchone():
            eco_b_idx = (i + 3) % len(ECOSYSTEMS)
            eco_b = ECOSYSTEMS[eco_b_idx]
            mat_b = eco_b["materials"][(i + 1) % len(eco_b["materials"])]
            # Find a supplier whose index % 12 == eco_b_idx
            cand_i = next((j for j in range(len(SUPPLIER_NAMES)) if j % len(ECOSYSTEMS) == eco_b_idx), 0)
            sid_b = f"SUP-{101 + cand_i}"
            cur.execute(
                """INSERT OR IGNORE INTO relationships (
                    id, company_id, supplier_id, material_name, material_type, supply_quantity_monthly, unit,
                    dependency_pct, essentiality, switching_difficulty, status, notes, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    rid_s, cid, sid_b, mat_b, "component",
                    float(25 + (i * 17) % 180), eco_b["unit"],
                    85.0 if i % 4 == 1 else 60.0,
                    "high" if i % 3 == 0 else "medium",
                    "medium", "active",
                    "[Sample Demo Relationship]", _ago(days=8 + (i % 15)),
                ),
            )
            added_relationships += 1

    conn.commit()
    return {
        "added_companies": added_companies,
        "added_suppliers": added_suppliers,
        "added_relationships": added_relationships,
    }


if __name__ == "__main__":
    from database import get_conn, init_db
    init_db()
    conn = get_conn()
    stats = seed_expansion(conn)
    tot_c = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    tot_s = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
    tot_r = conn.execute("SELECT COUNT(*) FROM relationships").fetchone()[0]
    conn.close()
    print(f"Expansion complete: {stats} -> Totals: {tot_c} companies, {tot_s} suppliers, {tot_r} relationships")
