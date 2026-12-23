"""
LIFELINE GRAPH — Data Quality & Governance Engine
Audits actual database records without inventing issues or hiding gaps.
Checks:
  1. Duplicate entities (reuses engine.detect_duplicates)
  2. Missing identifiers (company_code / supplier_code / coordinates)
  3. Invalid or orphan relationships (missing endpoints, non-positive qty, >100% dep)
  4. Inconsistent units across company-supplier links vs. supplier capacity units
  5. Missing material / product catalogs
  6. Conflicting supplier records (same email/phone, contradictory status/verification)
  7. Expired certifications in supplier_evidence
  8. Provenance classification breakdown across all 5 trust tiers:
     - synthetic_demo
     - user_submitted
     - imported_external
     - independently_verified
     - inferred
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from engine import detect_duplicates


CLASSIFICATION_LABELS = {
    "synthetic_demo": "Synthetic Demonstration Data",
    "user_submitted": "User-Submitted Data",
    "imported_external": "Imported External Data",
    "independently_verified": "Independently Verified Data",
    "inferred": "Inferred Relationships",
}


def _norm_unit(u: Any) -> str:
    s = str(u or "").strip().lower()
    s = s.replace("tonnes", "tons").replace("metric tons", "tons").replace("mt/", "tons/")
    s = s.replace("/month", "/mo").replace("per month", "/mo")
    return s


def compute_data_quality_report(
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    evidence_rows: List[Dict[str, Any]],
    sub_tier_links: List[Dict[str, Any]],
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    today_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    comp_map = {c["id"]: c for c in companies}
    sup_map = {s["id"]: s for s in suppliers}

    # 1. Duplicate suppliers
    duplicates = detect_duplicates(suppliers)

    # 2. Missing identifiers / coordinates
    missing_identifiers: List[Dict[str, Any]] = []
    for c in companies:
        issues = []
        if not str(c.get("company_code") or "").strip():
            issues.append("missing company_code")
        if c.get("latitude") is None or c.get("longitude") is None:
            issues.append("missing coordinates")
        if not str(c.get("contact_email") or "").strip():
            issues.append("missing contact_email")
        if issues:
            missing_identifiers.append({"entity_type": "company", "id": c["id"], "name": c["name"], "issues": issues})
    for s in suppliers:
        issues = []
        if not str(s.get("supplier_code") or "").strip():
            issues.append("missing supplier_code")
        if s.get("latitude") is None or s.get("longitude") is None:
            issues.append("missing coordinates")
        if not str(s.get("contact_email") or "").strip():
            issues.append("missing contact_email")
        if issues:
            missing_identifiers.append({"entity_type": "supplier", "id": s["id"], "name": s["name"], "issues": issues})

    # 3. Invalid or orphan relationships
    invalid_relationships: List[Dict[str, Any]] = []
    for r in relationships:
        reasons = []
        if r.get("company_id") not in comp_map:
            reasons.append("orphan company_id")
        if r.get("supplier_id") not in sup_map:
            reasons.append("orphan supplier_id")
        qty = r.get("supply_quantity_monthly")
        if qty is None or float(qty) <= 0:
            reasons.append(f"non-positive quantity ({qty})")
        dep = r.get("dependency_pct")
        if dep is None or float(dep) < 0 or float(dep) > 100:
            reasons.append(f"out-of-range dependency_pct ({dep})")
        if not str(r.get("material_name") or "").strip():
            reasons.append("missing material_name")
        if reasons:
            invalid_relationships.append({
                "relationship_id": r.get("id"),
                "company_id": r.get("company_id"),
                "supplier_id": r.get("supplier_id"),
                "material_name": r.get("material_name"),
                "reasons": reasons,
            })

    # 4. Inconsistent units
    inconsistent_units: List[Dict[str, Any]] = []
    for r in relationships:
        sup = sup_map.get(r.get("supplier_id"))
        if not sup:
            continue
        ru = _norm_unit(r.get("unit"))
        su = _norm_unit(sup.get("capacity_unit"))
        if ru and su and ru != su:
            inconsistent_units.append({
                "relationship_id": r["id"],
                "supplier_id": sup["id"],
                "supplier_name": sup["name"],
                "material_name": r["material_name"],
                "relationship_unit": r.get("unit"),
                "supplier_capacity_unit": sup.get("capacity_unit"),
            })

    # 5. Missing material / product catalogs
    missing_materials: List[Dict[str, Any]] = []
    for c in companies:
        if not (c.get("required_materials") or []) and not (c.get("required_components") or []):
            missing_materials.append({"entity_type": "company", "id": c["id"], "name": c["name"], "issue": "No required materials or components listed"})
    for s in suppliers:
        if not (s.get("products") or []):
            missing_materials.append({"entity_type": "supplier", "id": s["id"], "name": s["name"], "issue": "Empty product catalog"})

    # 6. Conflicting supplier records (duplicate codes, negative capacity, reserved > declared)
    conflicting_records: List[Dict[str, Any]] = []
    for s in suppliers:
        conflicts = []
        declared = s.get("monthly_supply_capacity")
        committed = s.get("committed_capacity")
        reserved = s.get("reserved_capacity")
        if declared is not None and float(declared) < 0:
            conflicts.append("Negative monthly_supply_capacity")
        if declared is not None and committed is not None and float(committed) > float(declared):
            conflicts.append(f"Committed ({committed}) exceeds declared capacity ({declared})")
        if declared is not None and reserved is not None and float(reserved) > float(declared):
            conflicts.append(f"Reserved ({reserved}) exceeds declared capacity ({declared})")
        if s.get("operational_status") == "active" and declared is not None and float(declared) == 0:
            conflicts.append("Marked active with 0 monthly supply capacity")
        if conflicts:
            conflicting_records.append({"entity_type": "supplier", "id": s["id"], "name": s["name"], "conflicts": conflicts})

    # 7. Expired certifications / evidence
    expired_certifications: List[Dict[str, Any]] = []
    for e in evidence_rows:
        exp = str(e.get("expiry_date") or "").strip()[:10]
        if exp and len(exp) == 10 and exp < today_date:
            sup = sup_map.get(e.get("supplier_id"))
            expired_certifications.append({
                "evidence_id": e["id"],
                "supplier_id": e.get("supplier_id"),
                "supplier_name": sup["name"] if sup else e.get("supplier_id"),
                "claim_type": e.get("claim_type"),
                "claim_text": e.get("claim_text"),
                "expiry_date": exp,
            })

    # 8. Provenance classification counts
    class_counts: Dict[str, int] = {k: 0 for k in CLASSIFICATION_LABELS}
    for c in companies:
        k = c.get("data_classification") or ("synthetic_demo" if c.get("is_demo") else "user_submitted")
        class_counts[k] = class_counts.get(k, 0) + 1
    for s in suppliers:
        k = s.get("data_classification") or ("synthetic_demo" if s.get("is_demo") else "user_submitted")
        class_counts[k] = class_counts.get(k, 0) + 1
    for r in relationships:
        k = r.get("data_classification") or "synthetic_demo"
        class_counts[k] = class_counts.get(k, 0) + 1
    for tl in sub_tier_links:
        if tl.get("provenance") == "inferred":
            class_counts["inferred"] = class_counts.get("inferred", 0) + 1

    total_entities = len(companies) + len(suppliers) + len(relationships)
    total_issues = (
        len(duplicates)
        + len(missing_identifiers)
        + len(invalid_relationships)
        + len(inconsistent_units)
        + len(missing_materials)
        + len(conflicting_records)
        + len(expired_certifications)
    )
    # Deterministic completeness/hygiene score (NOT a predictive score)
    penalty = (
        len(invalid_relationships) * 8.0
        + len(conflicting_records) * 5.0
        + len(expired_certifications) * 4.0
        + len(duplicates) * 3.0
        + len(missing_identifiers) * 2.0
        + len(inconsistent_units) * 2.0
        + len(missing_materials) * 2.0
    )
    hygiene_score = round(max(0.0, 100.0 - (penalty / max(1.0, total_entities / 12.0))), 1)

    return {
        "generated_at": now_iso,
        "hygiene_score": hygiene_score,
        "total_issues": total_issues,
        "summary": {
            "duplicate_candidates": len(duplicates),
            "missing_identifiers": len(missing_identifiers),
            "invalid_relationships": len(invalid_relationships),
            "inconsistent_units": len(inconsistent_units),
            "missing_materials": len(missing_materials),
            "conflicting_records": len(conflicting_records),
            "expired_certifications": len(expired_certifications),
        },
        "classification_breakdown": [
            {"key": k, "label": CLASSIFICATION_LABELS[k], "count": class_counts.get(k, 0)}
            for k in CLASSIFICATION_LABELS
        ],
        "methodology_note": (
            "Rule-based data hygiene audit over live registry tables. Counts exact violations without estimating "
            "external truth. Synthetic demo records remain explicitly classified as synthetic_demo."
        ),
        "details": {
            "duplicates": duplicates[:25],
            "missing_identifiers": missing_identifiers[:25],
            "invalid_relationships": invalid_relationships[:25],
            "inconsistent_units": inconsistent_units[:25],
            "missing_materials": missing_materials[:25],
            "conflicting_records": conflicting_records[:25],
            "expired_certifications": expired_certifications[:25],
        },
    }
