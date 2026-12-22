"""
LIFELINE GRAPH — Enterprise Analytics, Disruption Simulator & Recovery Passport Engine
Strictly separates:
  - Structural criticality
  - Operational exposure
  - Geographic exposure
  - Data confidence
  - Supplier financial risk (explicitly marked 'Unavailable' when no verified feed exists)
Never fabricates savings, financial losses, or unverified claims.
"""

from typing import Any, Dict, List, Optional
from engine import compute_supplier_criticality, find_alternative_suppliers, haversine_km


SCENARIO_TYPES = {
    "supplier_unavailable": "Supplier Unavailable (100% outage)",
    "facility_unavailable": "Manufacturing Facility Outage",
    "transport_disruption": "Transport Route / Port Disruption",
    "component_shortage": "Upstream Component Shortage",
    "capacity_reduction": "Partial Capacity Reduction",
    "delayed_delivery": "Extended Delivery Delay",
}


def compute_dependency_intelligence(
    entity_type: str,
    entity_id: str,
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    sub_tier_links: List[Dict[str, Any]],
    evidence_rows: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Produces transparent, separated dependency & risk dimensions with explicit provenance."""
    comp_map = {c["id"]: c for c in companies}
    sup_map = {s["id"]: s for s in suppliers}

    if entity_type == "supplier":
        sup = sup_map.get(entity_id)
        if not sup:
            return {"error": "Supplier not found"}
        crit = compute_supplier_criticality(sup, relationships, suppliers, comp_map)
        down_rels = [r for r in relationships if r["supplier_id"] == entity_id]
        up_links = [l for l in sub_tier_links if l["target_id"] == entity_id]
        evs = [e for e in evidence_rows if e["supplier_id"] == entity_id]
        verified_evs = [e for e in evs if e["verification_status"] == "verified"]

        # Data completeness (6 core fields)
        core_fields = [
            sup.get("products"),
            sup.get("specifications"),
            sup.get("monthly_supply_capacity"),
            sup.get("available_inventory"),
            sup.get("lead_time_days"),
            sup.get("certifications"),
        ]
        present = sum(1 for v in core_fields if v not in (None, "", [], {}))
        completeness_pct = round((present / len(core_fields)) * 100)

        # Operational exposure (status + single-source share)
        op_map = {"active": 15, "limited": 55, "disrupted": 95, "inactive": 100}
        op_base = op_map.get(sup.get("operational_status", "active"), 50)
        ss_share = sum(1 for r in down_rels if float(r.get("dependency_pct") or 0) >= 85) / max(1, len(down_rels)) * 100 if down_rels else 0
        operational_exposure = round(op_base * 0.55 + ss_share * 0.45, 1)

        # Geographic concentration among dependent companies
        dep_countries = {comp_map[r["company_id"]]["country"] for r in down_rels if r["company_id"] in comp_map}
        geo_exposure = 80.0 if len(dep_countries) == 1 and down_rels else (45.0 if dep_countries else 20.0)

        last_ver = max((e["verified_at"] for e in verified_evs if e.get("verified_at")), default=None)

        return {
            "entity_type": "supplier",
            "entity_id": sup["id"],
            "name": sup["name"],
            "location": sup["location"],
            "verification_status": sup["verification_status"],
            "operational_status": sup["operational_status"],
            "downstream_count": len(down_rels),
            "downstream_dependencies": [
                {
                    "company_id": r["company_id"],
                    "company_name": comp_map.get(r["company_id"], {}).get("name", r["company_id"]),
                    "material_name": r["material_name"],
                    "quantity_monthly": r["supply_quantity_monthly"],
                    "unit": r["unit"],
                    "dependency_pct": r["dependency_pct"],
                    "essentiality": r["essentiality"],
                    "provenance": "confirmed",
                }
                for r in down_rels
            ],
            "upstream_dependencies": up_links,
            "active_alternatives_avg": crit["active_alternatives_avg"],
            "dimensions": {
                "structural_criticality": {
                    "score": crit["criticality_score"],
                    "label": crit["level"],
                    "formula": "25% dependent companies + 25% single-source share + 20% alt scarcity + 20% essentiality + 10% switching difficulty",
                },
                "operational_exposure": {
                    "score": operational_exposure,
                    "label": "Elevated" if operational_exposure >= 60 else ("Moderate" if operational_exposure >= 35 else "Controlled"),
                    "formula": "55% operational status penalty + 45% single-source link share",
                },
                "financial_risk": {
                    "score": None,
                    "label": "Unavailable",
                    "formula": "No verified credit/financial feed connected. Displayed honestly instead of estimating.",
                },
                "geographic_exposure": {
                    "score": geo_exposure,
                    "label": "Single-region" if geo_exposure >= 75 else ("Multi-region" if geo_exposure >= 40 else "Low concentration"),
                    "formula": "Based on distinct countries of dependent companies in registry",
                },
                "data_confidence": {
                    "score": completeness_pct,
                    "label": f"{present}/{len(core_fields)} core fields · {len(verified_evs)}/{len(evs)} evidence items verified",
                    "formula": "Percentage of core operational attributes present + verified evidence count",
                },
            },
            "last_verification_date": last_ver,
            "data_completeness_pct": completeness_pct,
            "evidence_count": len(evs),
            "verified_evidence_count": len(verified_evs),
        }

    # Company-level dependency summary
    comp = comp_map.get(entity_id)
    if not comp:
        return {"error": "Company not found"}
    crels = [r for r in relationships if r["company_id"] == entity_id]
    ss_rels = [r for r in crels if float(r.get("dependency_pct") or 0) >= 85]
    sup_countries = {sup_map[r["supplier_id"]]["country"] for r in crels if r["supplier_id"] in sup_map}
    return {
        "entity_type": "company",
        "entity_id": comp["id"],
        "name": comp["name"],
        "location": comp["location"],
        "verification_status": comp["verification_status"],
        "upstream_count": len(crels),
        "single_source_count": len(ss_rels),
        "upstream_dependencies": [
            {
                "supplier_id": r["supplier_id"],
                "supplier_name": sup_map.get(r["supplier_id"], {}).get("name", r["supplier_id"]),
                "supplier_status": sup_map.get(r["supplier_id"], {}).get("operational_status", "unknown"),
                "material_name": r["material_name"],
                "quantity_monthly": r["supply_quantity_monthly"],
                "unit": r["unit"],
                "dependency_pct": r["dependency_pct"],
                "essentiality": r["essentiality"],
                "provenance": "confirmed",
            }
            for r in crels
        ],
        "dimensions": {
            "structural_criticality": {
                "score": round((len(ss_rels) / max(1, len(crels))) * 100, 1) if crels else 0.0,
                "label": f"{len(ss_rels)} of {len(crels)} links single-source (>=85%)",
                "formula": "Ratio of single-source supplier links to total links",
            },
            "operational_exposure": {
                "score": round(
                    sum(1 for r in crels if sup_map.get(r["supplier_id"], {}).get("operational_status") in ("disrupted", "inactive", "limited"))
                    / max(1, len(crels)) * 100, 1
                ) if crels else 0.0,
                "label": "Fraction of links with limited/inactive/disrupted status",
                "formula": "Count of non-active linked suppliers / total links",
            },
            "financial_risk": {
                "score": None,
                "label": "Unavailable",
                "formula": "No verified supplier financial feed connected.",
            },
            "geographic_exposure": {
                "score": 82.0 if len(sup_countries) == 1 and crels else (45.0 if len(sup_countries) == 2 else 22.0),
                "label": f"{len(sup_countries)} sourcing country/ies",
                "formula": "Based on distinct sourcing countries across linked suppliers",
            },
            "data_confidence": {
                "score": round(
                    sum(
                        1 for r in crels
                        if sup_map.get(r["supplier_id"], {}).get("monthly_supply_capacity") is not None
                        and sup_map.get(r["supplier_id"], {}).get("lead_time_days") is not None
                    ) / max(1, len(crels)) * 100
                ) if crels else 0,
                "label": "Linked suppliers with capacity & lead time populated",
                "formula": "Share of linked suppliers with complete capacity & lead-time records",
            },
        },
    }


def run_disruption_simulation(
    company: Dict[str, Any],
    scenario_type: str,
    target_supplier_id: str,
    severity_pct: float,
    delay_days: int,
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    sub_tier_links: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Reproducible, assumption-explicit disruption impact simulation (before vs. after)."""
    if scenario_type not in SCENARIO_TYPES:
        scenario_type = "supplier_unavailable"
    severity_pct = max(5.0, min(100.0, float(severity_pct or 100.0)))
    delay_days = max(0, min(180, int(delay_days or 0)))

    comp_map = {c["id"]: c for c in companies}
    sup_map = {s["id"]: s for s in suppliers}
    target_sup = sup_map.get(target_supplier_id)
    if not target_sup:
        raise ValueError("Target supplier not found")

    if scenario_type == "supplier_unavailable" or scenario_type == "facility_unavailable":
        effective_loss_pct = 100.0
    elif scenario_type == "delayed_delivery":
        effective_loss_pct = min(100.0, max(20.0, delay_days * 3.0))
    else:
        effective_loss_pct = severity_pct

    # Direct relationships affected for this company (plus count across network for shared risk visibility)
    company_rels = [r for r in relationships if r["company_id"] == company["id"] and r["supplier_id"] == target_supplier_id]
    all_target_rels = [r for r in relationships if r["supplier_id"] == target_supplier_id]
    other_org_count = len({r["company_id"] for r in all_target_rels if r["company_id"] != company["id"]})

    # Also check shared sub-tier inferred risk
    inferred_shared = [
        l["target_id"] for l in sub_tier_links
        if l["source_id"] in {x["source_id"] for x in sub_tier_links if x["target_id"] == target_supplier_id}
        and l["target_id"] != target_supplier_id
    ]

    affected_components = []
    total_unmet_qty = 0.0
    total_demand_qty = 0.0
    for r in company_rels:
        qty = float(r["supply_quantity_monthly"] or 0)
        lost = round(qty * (effective_loss_pct / 100.0), 1)
        total_demand_qty += qty
        total_unmet_qty += lost
        alts = find_alternative_suppliers(company, r["material_name"], lost, suppliers, exclude_supplier_ids={target_supplier_id})
        active_alts = [a for a in alts if a["supplier"]["operational_status"] == "active"]
        cov = round(sum(float(a["supplier"]["monthly_supply_capacity"] or 0) for a in active_alts[:2]), 1)
        affected_components.append({
            "material_name": r["material_name"],
            "unit": r["unit"],
            "baseline_monthly_qty": qty,
            "projected_shortfall_qty": lost,
            "dependency_pct": r["dependency_pct"],
            "essentiality": r["essentiality"],
            "active_alternative_count": len(active_alts),
            "top_two_stated_capacity": cov,
            "residual_unmet_after_top2": round(max(0.0, lost - cov), 1),
            "top_candidates": [
                {
                    "supplier_id": a["supplier_id"],
                    "name": a["name"],
                    "location": a["location"],
                    "distance_km": a["distance_km"],
                    "stated_capacity": a["supplier"].get("monthly_supply_capacity"),
                    "lead_time_days": a["supplier"].get("lead_time_days"),
                    "verification_status": a["supplier"].get("verification_status"),
                    "capacity_confirmed": False,
                }
                for a in active_alts[:3]
            ],
        })

    # If company has no direct link to chosen supplier, simulate hypothetical exposure on supplier's primary product
    if not affected_components:
        mat = (target_sup.get("products") or ["Primary Material"])[0]
        est_qty = 100.0
        alts = find_alternative_suppliers(company, mat, est_qty, suppliers, exclude_supplier_ids={target_supplier_id})
        active_alts = [a for a in alts if a["supplier"]["operational_status"] == "active"]
        affected_components.append({
            "material_name": mat,
            "unit": target_sup.get("capacity_unit", "units/mo"),
            "baseline_monthly_qty": est_qty,
            "projected_shortfall_qty": round(est_qty * (effective_loss_pct / 100.0), 1),
            "dependency_pct": 0,
            "essentiality": "hypothetical",
            "active_alternative_count": len(active_alts),
            "top_two_stated_capacity": round(sum(float(a["supplier"]["monthly_supply_capacity"] or 0) for a in active_alts[:2]), 1),
            "residual_unmet_after_top2": round(max(0.0, est_qty * (effective_loss_pct / 100.0) - sum(float(a["supplier"]["monthly_supply_capacity"] or 0) for a in active_alts[:2])), 1),
            "top_candidates": [
                {
                    "supplier_id": a["supplier_id"],
                    "name": a["name"],
                    "location": a["location"],
                    "distance_km": a["distance_km"],
                    "stated_capacity": a["supplier"].get("monthly_supply_capacity"),
                    "lead_time_days": a["supplier"].get("lead_time_days"),
                    "verification_status": a["supplier"].get("verification_status"),
                    "capacity_confirmed": False,
                }
                for a in active_alts[:3]
            ],
        })
        total_demand_qty = est_qty
        total_unmet_qty = round(est_qty * (effective_loss_pct / 100.0), 1)

    baseline_fulfillment = 100.0
    disrupted_fulfillment = round(max(0.0, ((total_demand_qty - total_unmet_qty) / max(1.0, total_demand_qty)) * 100.0), 1)
    tot_residual = sum(c["residual_unmet_after_top2"] for c in affected_components)
    recovered_fulfillment = round(max(0.0, ((total_demand_qty - tot_residual) / max(1.0, total_demand_qty)) * 100.0), 1)

    assumptions = [
        "HYPOTHETICAL SCENARIO — does not represent a confirmed real-world outage.",
        f"Modeled supply loss factor: {effective_loss_pct:.0f}% (delay modeled: {delay_days} days).",
        "Stated supplier spare capacity is treated as UNVERIFIED until confirmed in the Lifeline Recovery Passport.",
        "Financial impact / lost revenue is NOT estimated because order unit pricing data is not stored in this registry.",
    ]
    if inferred_shared:
        assumptions.append(f"Warning: {len(inferred_shared)} other supplier(s) share an INFERRED upstream Tier-2 link — verify before relying on them as independent backups.")

    return {
        "scenario_type": scenario_type,
        "scenario_label": SCENARIO_TYPES[scenario_type],
        "target_supplier": {
            "id": target_sup["id"],
            "name": target_sup["name"],
            "location": target_sup["location"],
            "material_category": target_sup["material_category"],
        },
        "company": {"id": company["id"], "name": company["name"]},
        "other_organizations_sharing_supplier": other_org_count,
        "inferred_shared_upstream_suppliers": inferred_shared,
        "before_after": {
            "baseline_supply_fulfillment_pct": baseline_fulfillment,
            "disrupted_supply_fulfillment_pct": disrupted_fulfillment,
            "potential_post_backup_fulfillment_pct": recovered_fulfillment,
            "total_monthly_demand_qty": round(total_demand_qty, 1),
            "projected_monthly_shortfall_qty": round(total_unmet_qty, 1),
            "residual_shortfall_after_top2_stated": round(tot_residual, 1),
        },
        "affected_components": affected_components,
        "assumptions": assumptions,
        "is_synthetic": True,
    }
