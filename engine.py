"""
LIFELINE GRAPH — Intelligent Supply-Chain Resilience Engines
Includes:
1. Haversine Geographical Distance Engine
2. Weighted Multi-Factor Alternative Supplier Matching Engine (Explainable, no invented values)
3. Supplier Criticality Assessment Engine
4. Network Vulnerability Assessment Engine (Rule-based structural exposure index)
5. Duplicate Record Detection Engine (for Admin Data Quality)
"""

import json
import math
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. GEOGRAPHICAL DISTANCE (Haversine)
# ---------------------------------------------------------------------------
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def _safe_json_loads(value: Any, default: Any):
    if isinstance(value, (list, dict)):
        return value
    if not value:
        return default
    try:
        return json.loads(value)
    except Exception:
        return default


_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s\.\-]")
_STOP_WORDS = frozenset({"of", "the", "and", "for", "with", "grade", "type", "in", "to", "a"})


@lru_cache(maxsize=4096)
def _tokenize_cached(text: str) -> frozenset:
    if not text:
        return frozenset()
    clean = _NON_ALNUM_RE.sub(" ", text.lower())
    return frozenset(t for t in clean.split() if len(t) > 1 and t not in _STOP_WORDS)


def _tokenize(text: str) -> set:
    if not text:
        return set()
    return set(_tokenize_cached(str(text)))


# Synonym expansion for lightweight semantic material matching
SYNONYM_GROUPS = [
    {"electrical", "silicon", "crgo", "m19", "m23", "lamination", "core", "stator"},
    {"copper", "magnet", "wire", "winding", "enameled", "conductor", "ofc"},
    {"sic", "silicon-carbide", "semiconductor", "inverter", "power", "module", "igbt"},
    {"bearing", "bearings", "hybrid", "ceramic", "6208", "motion", "ball"},
    {"thermal", "paste", "dielectric", "cooling", "interface", "gap"},
    {"pcb", "pcbs", "board", "avionics", "rigid-flex", "hdi", "circuit"},
    {"titanium", "ti-6al-4v", "ams", "4928", "aerospace"},
    {"aluminum", "diecast", "die-cast", "enclosure", "housing", "a356"},
    {"encoder", "encoders", "sensor", "sensors", "optical", "feedback"},
    {"battery", "lfp", "cell", "cells", "prismatic", "energy"},
]


@lru_cache(maxsize=4096)
def _expanded_tokens_cached(text: str) -> frozenset:
    toks = _tokenize_cached(text)
    expanded = set(toks)
    for grp in SYNONYM_GROUPS:
        if toks & grp:
            expanded |= grp
    return frozenset(expanded)


def _expanded_tokens(text: str) -> set:
    if not text:
        return set()
    return set(_expanded_tokens_cached(str(text)))


def hydrate_company(row) -> Dict[str, Any]:
    d = dict(row)
    d["required_materials"] = _safe_json_loads(d.get("required_materials"), [])
    d["required_components"] = _safe_json_loads(d.get("required_components"), [])
    d["monthly_requirements"] = _safe_json_loads(d.get("monthly_requirements"), {})
    d["is_demo"] = bool(d.get("is_demo", 1))
    return d


def hydrate_supplier(row) -> Dict[str, Any]:
    d = dict(row)
    d["products"] = _safe_json_loads(d.get("products"), [])
    d["specifications"] = _safe_json_loads(d.get("specifications"), {})
    d["certifications"] = _safe_json_loads(d.get("certifications"), [])
    d["is_demo"] = bool(d.get("is_demo", 1))
    return d


def _product_similarity(target_material: str, supplier: Dict[str, Any]) -> Tuple[float, List[str]]:
    target_l = (target_material or "").lower().strip()
    products = [str(p) for p in supplier.get("products", [])]
    if not target_l or not products:
        return 0.0, ["Missing product catalog data"]

    best_exact = 0.0
    matched_product = None
    target_toks = _tokenize(target_l)
    target_exp = _expanded_tokens(target_l)

    for p in products:
        pl = p.lower()
        if pl == target_l:
            return 100.0, [f"Exact product match: {p}"]
        if target_l in pl or pl in target_l:
            if 92.0 > best_exact:
                best_exact = 92.0
                matched_product = p
            continue
        ptoks = _tokenize(pl)
        pexp = _expanded_tokens(pl)
        direct_overlap = len(target_toks & ptoks) / max(1, len(target_toks | ptoks))
        semantic_overlap = len(target_exp & pexp) / max(1, len(target_exp | pexp))
        score = min(88.0, (direct_overlap * 65.0 + semantic_overlap * 35.0) * 1.15)
        if score > best_exact:
            best_exact = score
            matched_product = p

    cat_toks = _expanded_tokens(supplier.get("material_category", ""))
    if target_exp & cat_toks and best_exact < 45.0:
        best_exact = max(best_exact, 45.0)

    if matched_product and best_exact >= 50:
        return round(best_exact, 1), [f"Compatible product: {matched_product}"]
    return round(best_exact, 1), ["Low product overlap"]


def _spec_compatibility(target_spec: Any, target_material: str, supplier: Dict[str, Any]) -> Tuple[Optional[float], List[str], List[str]]:
    sup_specs = supplier.get("specifications") or {}
    if not sup_specs:
        return None, [], ["Technical specifications unavailable"]

    # Normalize target spec to text tokens
    if isinstance(target_spec, dict):
        target_text = " ".join(f"{k} {v}" for k, v in target_spec.items())
    else:
        target_text = str(target_spec or "")

    if not target_text.strip():
        return 75.0, [f"{len(sup_specs)} verified spec attributes published"], []

    t_toks = _tokenize(target_text)
    s_text = " ".join(f"{k} {v}" for k, v in sup_specs.items())
    s_toks = _tokenize(s_text)

    if not t_toks:
        return 75.0, ["Supplier specifications listed"], []

    # Check key technical tokens (numbers like 0.27mm, 1200v, 400a, m19, 6208, class h)
    overlap = t_toks & s_toks
    important = {t for t in t_toks if any(ch.isdigit() for ch in t) or t in {"grain-oriented", "m19", "m23", "ceramic", "silicone-free", "half-bridge", "ipc", "ams", "a356-t6"}}
    matched_imp = important & s_toks

    base = len(overlap) / max(1, len(t_toks))
    imp_ratio = (len(matched_imp) / len(important)) if important else base
    score = min(100.0, (base * 0.45 + imp_ratio * 0.55) * 115.0)
    # Partial bonus if same unit / grade exists inside substring
    s_lower = s_text.lower()
    sub_hits = [t for t in important if t in s_lower and t not in matched_imp]
    if sub_hits:
        score = min(100.0, score + 14.0 * len(sub_hits))

    reasons = []
    warnings = []
    all_hits = sorted(list(matched_imp) + sub_hits)
    if all_hits:
        reasons.append(f"Spec match: {', '.join(all_hits[:4])}")
    else:
        warnings.append("Verify detailed technical tolerances before awarding")
    return round(score, 1), reasons, warnings


# ---------------------------------------------------------------------------
# 2. INTELLIGENT ALTERNATIVE SUPPLIER MATCHING ENGINE
# ---------------------------------------------------------------------------
MATCH_WEIGHTS = {
    "product": 0.25,
    "specification": 0.20,
    "capacity": 0.15,
    "inventory": 0.10,
    "proximity": 0.12,
    "lead_time": 0.08,
    "certifications": 0.05,
    "status_reliability": 0.05,
}


def find_alternative_suppliers(
    company: Dict[str, Any],
    material_name: str,
    required_qty: float,
    all_suppliers: List[Dict[str, Any]],
    exclude_supplier_ids: Optional[set] = None,
    max_distance_km: Optional[float] = None,
    required_certs: Optional[List[str]] = None,
    target_spec: Any = None,
    only_verified: bool = False,
    min_product_score: float = 35.0,
    enforce_constraints: bool = False,
) -> List[Dict[str, Any]]:
    exclude_supplier_ids = exclude_supplier_ids or set()
    req = (company.get("monthly_requirements") or {}).get(material_name, {})
    if target_spec is None:
        target_spec = req.get("spec", "")
    if required_certs is None:
        required_certs = req.get("certs", [])
    if not required_qty or required_qty <= 0:
        required_qty = float(req.get("qty") or 50.0)

    results = []
    for sup in all_suppliers:
        if sup["id"] in exclude_supplier_ids:
            continue
        if only_verified and sup.get("verification_status") != "verified":
            continue

        dist_km = haversine_km(company["latitude"], company["longitude"], sup["latitude"], sup["longitude"])
        if max_distance_km is not None and dist_km > max_distance_km:
            continue

        prod_score, prod_reasons = _product_similarity(material_name, sup)
        if prod_score < min_product_score:
            continue

        reasons: List[str] = []
        warnings: List[str] = []
        unavailable_fields: List[str] = []

        reasons.extend(prod_reasons)

        # Spec compatibility
        spec_score, spec_reasons, spec_warnings = _spec_compatibility(target_spec, material_name, sup)
        reasons.extend(spec_reasons)
        warnings.extend(spec_warnings)
        if spec_score is None:
            unavailable_fields.append("Technical specifications")

        # Capacity coverage
        spare_cap = sup.get("monthly_supply_capacity")
        if spare_cap is None:
            cap_score = None
            unavailable_fields.append("Monthly supply capacity")
        else:
            ratio = float(spare_cap) / max(1.0, float(required_qty))
            if ratio >= 1.5:
                cap_score = 100.0
                reasons.append(f"Ample spare capacity ({spare_cap:g} vs {required_qty:g} {sup.get('capacity_unit', 'units/mo')} needed)")
            elif ratio >= 1.0:
                cap_score = 86.0 + (ratio - 1.0) * 28.0
                reasons.append(f"Covers full demand ({spare_cap:g} {sup.get('capacity_unit', 'units/mo')} available)")
            elif ratio >= 0.5:
                cap_score = 50.0 + (ratio - 0.5) * 72.0
                warnings.append(f"Partial capacity ({int(ratio * 100)}% of required volume)")
            else:
                cap_score = max(0.0, ratio * 95.0)
                warnings.append(f"Low spare capacity ({spare_cap:g} {sup.get('capacity_unit', 'units/mo')})")

        # Inventory availability
        inv = sup.get("available_inventory")
        if inv is None:
            inv_score = None
            unavailable_fields.append("Available inventory")
        else:
            months_buffer = float(inv) / max(1.0, float(required_qty))
            if months_buffer >= 1.5:
                inv_score = 100.0
                reasons.append(f"Strong immediate buffer ({inv:g} {sup.get('capacity_unit', '').replace('/mo', '')} in stock)")
            elif months_buffer >= 0.75:
                inv_score = 72.0 + (months_buffer - 0.75) * 37.0
            elif months_buffer >= 0.25:
                inv_score = 38.0 + (months_buffer - 0.25) * 68.0
            else:
                inv_score = max(5.0, months_buffer * 140.0)
                warnings.append("Limited immediate buffer inventory")

        # Proximity score (exponential decay — local <250km shines, global >5000km still viable if needed)
        if dist_km <= 150:
            prox_score = 100.0
            reasons.append(f"Very close proximity ({dist_km:.0f} km away)")
        elif dist_km <= 550:
            prox_score = 88.0 - ((dist_km - 150) / 400.0) * 18.0
            reasons.append(f"Regional proximity ({dist_km:.0f} km)")
        elif dist_km <= 1600:
            prox_score = 70.0 - ((dist_km - 550) / 1050.0) * 26.0
        elif dist_km <= 5000:
            prox_score = 44.0 - ((dist_km - 1600) / 3400.0) * 20.0
            warnings.append(f"Long transit distance ({dist_km:,.0f} km)")
        else:
            prox_score = max(10.0, 24.0 - ((dist_km - 5000) / 7000.0) * 14.0)
            warnings.append(f"International freight distance ({dist_km:,.0f} km)")

        radius = sup.get("delivery_radius_km")
        if radius is not None and dist_km > float(radius):
            prox_score = max(5.0, prox_score * 0.55)
            warnings.append(f"Outside stated delivery radius ({radius:,.0f} km)")

        # Lead time
        lt = sup.get("lead_time_days")
        if lt is None:
            lt_score = None
            unavailable_fields.append("Delivery lead time")
        else:
            lt = float(lt)
            if lt <= 7:
                lt_score = 100.0
                reasons.append(f"Fast turnaround ({int(lt)} days)")
            elif lt <= 14:
                lt_score = 82.0 - ((lt - 7) / 7.0) * 18.0
            elif lt <= 25:
                lt_score = 64.0 - ((lt - 14) / 11.0) * 24.0
            else:
                lt_score = max(12.0, 40.0 - (lt - 25) * 1.2)
                warnings.append(f"Long lead time ({int(lt)} days)")

        # Certifications
        sup_certs = {c.upper().strip() for c in (sup.get("certifications") or [])}
        req_certs_set = {c.upper().strip() for c in (required_certs or [])}
        if not req_certs_set:
            cert_score = 85.0 if sup_certs else 50.0
        else:
            matched_certs = req_certs_set & sup_certs
            cert_score = (len(matched_certs) / len(req_certs_set)) * 100.0
            if len(matched_certs) == len(req_certs_set):
                reasons.append(f"All required certifications ({', '.join(sorted(matched_certs))})")
            elif matched_certs:
                warnings.append(f"Missing cert(s): {', '.join(sorted(req_certs_set - matched_certs))}")
            else:
                warnings.append("Missing required certifications")

        # Operational status & historical reliability
        op_status = (sup.get("operational_status") or "inactive").lower()
        rel = sup.get("reliability_score")
        if rel is None:
            unavailable_fields.append("Historical reliability")

        if op_status == "active":
            status_base = 100.0
        elif op_status == "limited":
            status_base = 55.0
            warnings.append("Operating at limited capacity")
        elif op_status == "disrupted":
            status_base = 10.0
            warnings.append("Currently experiencing disruption")
        else:
            status_base = 5.0
            warnings.append("Supplier is currently INACTIVE")

        if rel is not None:
            stat_rel_score = status_base * 0.6 + float(rel) * 0.4
        else:
            stat_rel_score = status_base

        # Compute normalized weighted score (excluding unavailable fields from denominator,
        # while applying a small transparent data-completeness confidence badge!)
        component_map = {
            "product": prod_score,
            "specification": spec_score,
            "capacity": cap_score,
            "inventory": inv_score,
            "proximity": prox_score,
            "lead_time": lt_score,
            "certifications": cert_score,
            "status_reliability": stat_rel_score,
        }
        weighted_sum = 0.0
        weight_total = 0.0
        for key, weight in MATCH_WEIGHTS.items():
            val = component_map[key]
            if val is not None:
                weighted_sum += val * weight
                weight_total += weight

        raw_score = weighted_sum / max(0.01, weight_total)

        # Hard operational penalty for inactive or disrupted suppliers
        if op_status == "inactive":
            raw_score *= 0.42
        elif op_status == "disrupted":
            raw_score *= 0.25
        elif op_status == "limited":
            raw_score *= 0.88

        # Small transparency penalty if pending verification
        if sup.get("verification_status") != "verified":
            raw_score *= 0.92
            warnings.append("Verification pending — audit before contracting")

        final_score = round(max(0.0, min(100.0, raw_score)), 1)
        completeness = round(weight_total * 100.0)

        if op_status in ("inactive", "disrupted"):
            suitability = "Not Recommended (Unavailable)"
        elif final_score >= 82:
            suitability = "Optimal Recovery Match"
        elif final_score >= 68:
            suitability = "Strong Alternative"
        elif final_score >= 52:
            suitability = "Viable Backup"
        else:
            suitability = "Conditional / Partial"

        # Mandatory constraint check (strict rejection when requested)
        constraint_failures: List[str] = []
        if op_status in ("inactive", "disrupted"):
            constraint_failures.append(f"Operational status is {op_status.upper()}")
        if req_certs_set and not req_certs_set.issubset(sup_certs):
            constraint_failures.append(f"Missing mandatory cert(s): {', '.join(sorted(req_certs_set - sup_certs))}")
        if enforce_constraints and constraint_failures:
            continue

        # 8-stage qualification eligibility status (strictly separates similarity from verified eligibility)
        declared_cap = sup.get("production_capacity")
        avail_cap = sup.get("monthly_supply_capacity")
        committed_cap = sup.get("committed_capacity")
        reserved_cap = sup.get("reserved_capacity")
        is_verified = sup.get("verification_status") == "verified"

        if op_status in ("inactive", "disrupted") or (req_certs_set and not req_certs_set.issubset(sup_certs)):
            eligibility_status = "rejected"
        elif reserved_cap is not None and float(reserved_cap) >= float(required_qty):
            eligibility_status = "approved"
        elif is_verified and committed_cap is not None and avail_cap is not None:
            eligibility_status = "capacity_confirmed"
        elif is_verified and (spec_score is not None and spec_score >= 60.0):
            eligibility_status = "verified"
        elif not is_verified and prod_score >= 60.0:
            eligibility_status = "evidence_pending"
        elif prod_score >= 60.0 and (spec_score is None or spec_score >= 50.0):
            eligibility_status = "technically_eligible"
        elif prod_score >= 45.0:
            eligibility_status = "matched"
        else:
            eligibility_status = "discovered"

        results.append({
            "supplier": sup,
            "supplier_id": sup["id"],
            "name": sup["name"],
            "location": sup["location"],
            "country": sup["country"],
            "distance_km": dist_km,
            "match_score": final_score,
            "suitability": suitability,
            "eligibility_status": eligibility_status,
            "constraint_failures": constraint_failures,
            "capacity_breakdown": {
                "declared_capacity": declared_cap,
                "available_capacity": avail_cap,
                "committed_capacity": committed_cap,
                "reserved_capacity": reserved_cap,
                "unit": sup.get("capacity_unit", "units/mo"),
                "note": "Declared capacity is NOT confirmed reserved supply unless reserved_capacity is verified.",
            },
            "data_classification": sup.get("data_classification") or ("synthetic_demo" if sup.get("is_demo", True) else "user_submitted"),
            "data_completeness_pct": completeness,
            "unavailable_fields": unavailable_fields,
            "breakdown": {
                "product": round(prod_score, 1),
                "specification": round(spec_score, 1) if spec_score is not None else None,
                "capacity": round(cap_score, 1) if cap_score is not None else None,
                "inventory": round(inv_score, 1) if inv_score is not None else None,
                "proximity": round(prox_score, 1),
                "lead_time": round(lt_score, 1) if lt_score is not None else None,
                "certifications": round(cert_score, 1),
                "status_reliability": round(stat_rel_score, 1),
            },
            "reasons": reasons[:4],
            "warnings": warnings[:3],
            "capacity_coverage_pct": round((float(spare_cap) / max(1.0, float(required_qty))) * 100.0) if spare_cap is not None else None,
        })

    results.sort(key=lambda x: (-x["match_score"], x["distance_km"]))
    return results


# ---------------------------------------------------------------------------
# 3. SUPPLIER CRITICALITY ANALYSIS ENGINE
# ---------------------------------------------------------------------------
def compute_supplier_criticality(
    supplier: Dict[str, Any],
    relationships: List[Dict[str, Any]],
    all_suppliers: List[Dict[str, Any]],
    companies_by_id: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    sup_rels = [r for r in relationships if r["supplier_id"] == supplier["id"]]
    dependent_company_ids = sorted(list({r["company_id"] for r in sup_rels}))
    dep_count = len(dependent_company_ids)

    # Factor 1: Dependent Companies (0-100, weight 25%)
    f_dep_companies = min(100.0, dep_count * 34.0) if dep_count else 0.0

    # Factor 2: Single-source dependency exposure (0-100, weight 25%)
    if sup_rels:
        avg_dep_pct = sum(float(r.get("dependency_pct") or 0) for r in sup_rels) / len(sup_rels)
        single_source_count = sum(1 for r in sup_rels if float(r.get("dependency_pct") or 0) >= 85)
        f_single_source = min(100.0, avg_dep_pct * 0.7 + (single_source_count / len(sup_rels)) * 30.0)
    else:
        f_single_source = 0.0

    # Factor 3: Alternative supplier scarcity (0-100, weight 20%)
    materials = list({r["material_name"] for r in sup_rels}) or list(supplier.get("products", []))[:1]
    alt_count = 0
    for mat in materials:
        for other in all_suppliers:
            if other["id"] == supplier["id"] or other.get("operational_status") != "active":
                continue
            ps, _ = _product_similarity(mat, other)
            if ps >= 60.0:
                alt_count += 1
    avg_alts = alt_count / max(1, len(materials))
    if avg_alts == 0:
        f_scarcity = 100.0
    elif avg_alts <= 1:
        f_scarcity = 82.0
    elif avg_alts <= 2:
        f_scarcity = 60.0
    elif avg_alts <= 3:
        f_scarcity = 38.0
    else:
        f_scarcity = 20.0

    # Factor 4: Essentiality (0-100, weight 20%)
    ess_map = {"low": 25.0, "medium": 52.0, "high": 78.0, "critical": 98.0}
    if sup_rels:
        f_essentiality = max(ess_map.get(r.get("essentiality", "medium"), 50.0) for r in sup_rels)
    else:
        f_essentiality = 30.0

    # Factor 5: Switching difficulty (0-100, weight 10%)
    sw_map = {"low": 22.0, "medium": 55.0, "high": 90.0}
    if sup_rels:
        f_switching = sum(sw_map.get(r.get("switching_difficulty", "medium"), 55.0) for r in sup_rels) / len(sup_rels)
    else:
        f_switching = 40.0

    score = (
        f_dep_companies * 0.25
        + f_single_source * 0.25
        + f_scarcity * 0.20
        + f_essentiality * 0.20
        + f_switching * 0.10
    )
    score = round(min(100.0, max(0.0, score)), 1)

    if score >= 75:
        level = "Very High Criticality"
        tier = "very_high"
    elif score >= 55:
        level = "High Criticality"
        tier = "high"
    elif score >= 35:
        level = "Medium Criticality"
        tier = "medium"
    else:
        level = "Low Criticality"
        tier = "low"

    factors = []
    if dep_count >= 3:
        factors.append(f"Shared dependency across {dep_count} companies")
    elif dep_count >= 1:
        factors.append(f"Supplies {dep_count} registered company(ies)")
    else:
        factors.append("No active downstream company dependencies")
    if sup_rels and any(float(r.get("dependency_pct") or 0) >= 85 for r in sup_rels):
        factors.append("Single-source dependency (>=85% share)")
    if avg_alts <= 1.5:
        factors.append("Few active alternative suppliers in network")
    elif avg_alts >= 3:
        factors.append(f"{round(avg_alts)} active alternatives available")
    if f_essentiality >= 90:
        factors.append("Supports production-critical materials")
    if supplier.get("operational_status") in ("disrupted", "inactive"):
        factors.append(f"Operational status is {supplier['operational_status'].upper()}")

    return {
        "supplier_id": supplier["id"],
        "supplier_code": supplier["supplier_code"],
        "name": supplier["name"],
        "material_category": supplier["material_category"],
        "location": supplier["location"],
        "country": supplier["country"],
        "operational_status": supplier["operational_status"],
        "verification_status": supplier["verification_status"],
        "criticality_score": score,
        "level": level,
        "tier": tier,
        "dependent_companies_count": dep_count,
        "dependent_companies": [companies_by_id[cid]["name"] for cid in dependent_company_ids if cid in companies_by_id],
        "dependent_company_ids": dependent_company_ids,
        "materials_supplied": materials,
        "active_alternatives_avg": round(avg_alts, 1),
        "factor_scores": {
            "dependent_companies": round(f_dep_companies, 1),
            "single_source_share": round(f_single_source, 1),
            "alternative_scarcity": round(f_scarcity, 1),
            "essentiality": round(f_essentiality, 1),
            "switching_difficulty": round(f_switching, 1),
        },
        "factors": factors,
    }


# ---------------------------------------------------------------------------
# 4. SUPPLY-CHAIN VULNERABILITY ANALYSIS ENGINE
# ---------------------------------------------------------------------------
def compute_vulnerability_report(
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    disruptions: List[Dict[str, Any]],
    company_id: Optional[str] = None,
) -> Dict[str, Any]:
    companies_by_id = {c["id"]: c for c in companies}
    suppliers_by_id = {s["id"]: s for s in suppliers}

    scoped_rels = [r for r in relationships if (not company_id or r["company_id"] == company_id)]
    scoped_disruptions = [d for d in disruptions if d["status"] != "resolved" and (not company_id or d["company_id"] == company_id)]

    # Single-source ratio
    total_rels = len(scoped_rels)
    single_source_rels = [r for r in scoped_rels if float(r.get("dependency_pct") or 0) >= 85]
    single_source_ratio = (len(single_source_rels) / total_rels) * 100.0 if total_rels else 0.0

    # Geographical concentration (top country/region share among linked suppliers)
    linked_sup_ids = {r["supplier_id"] for r in scoped_rels}
    linked_sups = [suppliers_by_id[sid] for sid in linked_sup_ids if sid in suppliers_by_id]
    geo_counts: Dict[str, int] = {}
    for s in linked_sups:
        key = s.get("location", "Unknown").split(",")[-1].strip()
        geo_counts[key] = geo_counts.get(key, 0) + 1
    top_geo_share = (max(geo_counts.values()) / len(linked_sups) * 100.0) if linked_sups else 0.0

    # Alternative depth
    no_alt_count = 0
    for r in scoped_rels:
        alts = 0
        for s in suppliers:
            if s["id"] == r["supplier_id"] or s.get("operational_status") != "active":
                continue
            ps, _ = _product_similarity(r["material_name"], s)
            if ps >= 60:
                alts += 1
        if alts == 0:
            no_alt_count += 1
    alt_scarcity_score = (no_alt_count / total_rels * 100.0) if total_rels else 0.0

    # Disrupted / inactive exposure
    at_risk_rels = [
        r for r in scoped_rels
        if suppliers_by_id.get(r["supplier_id"], {}).get("operational_status") in ("disrupted", "inactive")
        or r.get("status") == "disrupted"
    ]
    disruption_exposure = (len(at_risk_rels) / total_rels * 100.0) if total_rels else 0.0

    # Supplier concentration (HHI-inspired on supplier occurrences)
    sup_occ: Dict[str, float] = {}
    for r in scoped_rels:
        sup_occ[r["supplier_id"]] = sup_occ.get(r["supplier_id"], 0.0) + float(r.get("dependency_pct") or 50.0)
    tot_w = sum(sup_occ.values()) or 1.0
    hhi = sum(((w / tot_w) * 100.0) ** 2 for w in sup_occ.values()) / 100.0  # normalized 0-100

    # Critical material share
    crit_rels = [r for r in scoped_rels if r.get("essentiality") == "critical"]
    crit_share = (len(crit_rels) / total_rels * 100.0) if total_rels else 0.0

    # Overall structural vulnerability index (clearly documented as rule-based heuristic!)
    vuln_score = (
        single_source_ratio * 0.28
        + top_geo_share * 0.14
        + hhi * 0.14
        + alt_scarcity_score * 0.16
        + crit_share * 0.14
        + disruption_exposure * 0.14
    )
    vuln_score = round(min(100.0, max(0.0, vuln_score)), 1)

    if vuln_score >= 70:
        vuln_level = "Critical Exposure"
    elif vuln_score >= 52:
        vuln_level = "High Vulnerability"
    elif vuln_score >= 34:
        vuln_level = "Moderate Vulnerability"
    else:
        vuln_level = "Low Vulnerability"

    # Heatmap matrix: Companies x Risk Dimensions
    heatmap = []
    target_companies = [c for c in companies if not company_id or c["id"] == company_id]
    for c in target_companies:
        crels = [r for r in relationships if r["company_id"] == c["id"]]
        if not crels:
            continue
        ss = round(sum(1 for r in crels if float(r.get("dependency_pct") or 0) >= 85) / len(crels) * 100)
        cm = round(sum(1 for r in crels if r.get("essentiality") == "critical") / len(crels) * 100)
        c_sups = [suppliers_by_id[r["supplier_id"]] for r in crels if r["supplier_id"] in suppliers_by_id]
        c_geo_map: Dict[str, int] = {}
        for cs in c_sups:
            k = cs.get("location", "").split(",")[-1].strip()
            c_geo_map[k] = c_geo_map.get(k, 0) + 1
        gc = round(max(c_geo_map.values()) / len(c_sups) * 100) if c_sups else 0
        dis = round(sum(1 for r in crels if suppliers_by_id.get(r["supplier_id"], {}).get("operational_status") in ("disrupted", "inactive")) / len(crels) * 100)
        sw = round(sum({"low": 20, "medium": 55, "high": 90}.get(r.get("switching_difficulty", "medium"), 55) for r in crels) / len(crels))
        overall = round(ss * 0.30 + cm * 0.22 + gc * 0.16 + dis * 0.16 + sw * 0.16)
        heatmap.append({
            "company_id": c["id"],
            "company_name": c["name"],
            "industry": c["industry"],
            "single_source": ss,
            "critical_materials": cm,
            "geo_concentration": gc,
            "disruption_exposure": dis,
            "switching_friction": sw,
            "overall": overall,
        })

    # Criticality distribution across all suppliers
    crit_list = [compute_supplier_criticality(s, relationships, suppliers, companies_by_id) for s in suppliers]
    crit_list.sort(key=lambda x: -x["criticality_score"])
    distribution = {"very_high": 0, "high": 0, "medium": 0, "low": 0}
    for item in crit_list:
        distribution[item["tier"]] += 1

    # High-risk single-source dependency alerts
    high_risk_deps = []
    for r in single_source_rels:
        sup = suppliers_by_id.get(r["supplier_id"])
        comp = companies_by_id.get(r["company_id"])
        if not sup or not comp:
            continue
        high_risk_deps.append({
            "relationship_id": r["id"],
            "company_id": comp["id"],
            "company_name": comp["name"],
            "supplier_id": sup["id"],
            "supplier_name": sup["name"],
            "supplier_status": sup["operational_status"],
            "material_name": r["material_name"],
            "dependency_pct": r["dependency_pct"],
            "essentiality": r["essentiality"],
            "switching_difficulty": r["switching_difficulty"],
            "supply_quantity_monthly": r["supply_quantity_monthly"],
            "unit": r["unit"],
        })
    high_risk_deps.sort(key=lambda x: (0 if x["supplier_status"] in ("disrupted", "inactive") else 1, 0 if x["essentiality"] == "critical" else 1))

    return {
        "scope": company_id or "network",
        "vulnerability_score": vuln_score,
        "vulnerability_level": vuln_level,
        "methodology_note": (
            "Rule-based structural exposure index (0-100), NOT a scientifically validated failure-probability forecast. "
            "Weights: Single-source dependency (28%), Alternative scarcity (16%), Geographical concentration (14%), "
            "Supplier concentration HHI (14%), Critical material exposure (14%), Active disruption exposure (14%)."
        ),
        "metrics": {
            "single_source_ratio_pct": round(single_source_ratio, 1),
            "single_source_count": len(single_source_rels),
            "total_relationships": total_rels,
            "top_geo_share_pct": round(top_geo_share, 1),
            "geo_distribution": [{"region": k, "count": v} for k, v in sorted(geo_counts.items(), key=lambda x: -x[1])],
            "supplier_concentration_hhi": round(hhi, 1),
            "critical_material_share_pct": round(crit_share, 1),
            "alternative_scarcity_pct": round(alt_scarcity_score, 1),
            "active_disruption_exposure_pct": round(disruption_exposure, 1),
            "active_disruptions_count": len(scoped_disruptions),
        },
        "criticality_distribution": distribution,
        "top_critical_suppliers": crit_list[:10],
        "heatmap": heatmap,
        "high_risk_dependencies": high_risk_deps,
    }


# ---------------------------------------------------------------------------
# 5. DUPLICATE DETECTION ENGINE (Admin Data Quality)
# ---------------------------------------------------------------------------
def detect_duplicates(suppliers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    def norm(s: str) -> str:
        return re.sub(r"\b(ltd|pvt|llc|inc|gmbh|jsc|works|co|corp|limited|private)\b", "", re.sub(r"[^a-z0-9\s]", " ", (s or "").lower())).strip()

    dupes = []
    for i in range(len(suppliers)):
        for j in range(i + 1, len(suppliers)):
            a, b = suppliers[i], suppliers[j]
            reasons = []
            score = 0
            na, nb = _tokenize(norm(a["name"])), _tokenize(norm(b["name"]))
            if na and nb:
                jacc = len(na & nb) / len(na | nb)
                if jacc >= 0.55:
                    score += 45
                    reasons.append(f"Similar name ({int(jacc * 100)}% token overlap)")
            if a.get("contact_phone") and a.get("contact_phone") == b.get("contact_phone"):
                score += 35
                reasons.append("Identical phone number")
            if a.get("contact_email") and a.get("contact_email").lower() == (b.get("contact_email") or "").lower():
                score += 35
                reasons.append("Identical email")
            dist = haversine_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])
            if dist < 5.0 and a.get("material_category") == b.get("material_category"):
                score += 20
                reasons.append(f"Same category within {dist:.1f} km")
            if score >= 55:
                dupes.append({
                    "supplier_a": {"id": a["id"], "code": a["supplier_code"], "name": a["name"], "status": a["verification_status"]},
                    "supplier_b": {"id": b["id"], "code": b["supplier_code"], "name": b["name"], "status": b["verification_status"]},
                    "confidence": min(99, score),
                    "reasons": reasons,
                })
    dupes.sort(key=lambda x: -x["confidence"])
    return dupes
