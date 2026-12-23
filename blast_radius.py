"""
LIFELINE GRAPH — Supply Chain Blast-Radius Engine & Separated Vulnerability Engine v2
Signature Technical Capability:
  Traces cascading multi-tier downstream propagation across:
    1. single_supplier        (Single supplier outage)
    2. multi_supplier         (Multiple simultaneous supplier outages)
    3. geographic             (Country / city / radius regional disruption)
    4. material_shortage      (Material / component supply crunch)
    5. lead_time_disruption   (Extended lead-time delay shock)

  Visual Propagation States (derived strictly from computed graph & capacity results):
    - disrupted   (Red)    : Directly failed/offline in scenario
    - affected    (Orange) : Downstream dependent with insufficient/no active backup
    - investigate (Amber)  : Exposed via partial capacity, unverified backup, or inferred Tier-2 link
    - supported   (Green)  : Unaffected or backed by feasible active alternative(s)
    - unknown     (Grey)   : Insufficient data (missing capacity/catalog/coordinates)

  Clearly distinguishes:
    - Confirmed facts (registered relationships, operational status)
    - Estimated figures (shortfall quantities computed under explicit loss %)
    - Hypothetical assumptions (scenario outage triggers, unverified backup capacity)
"""

from collections import deque
from typing import Any, Dict, List, Optional, Set

from engine import _product_similarity, find_alternative_suppliers, haversine_km
from graph_analytics import build_directed_supply_graph


BLAST_SCENARIOS = {
    "single_supplier": "Single-Supplier Failure",
    "multi_supplier": "Multi-Supplier Simultaneous Failure",
    "geographic": "Geographic / Regional Disruption",
    "material_shortage": "Material / Component Shortage",
    "lead_time_disruption": "Lead-Time Delay Disruption",
}

DEFAULT_VULN_WEIGHTS = {
    "structural_exposure": 0.30,
    "operational_vulnerability": 0.20,
    "disruption_likelihood": 0.15,
    "business_impact": 0.20,
    "recovery_difficulty": 0.15,
}


def run_blast_radius_simulation(
    scenario_type: str,
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    sub_tier_links: Optional[List[Dict[str, Any]]] = None,
    target_supplier_ids: Optional[List[str]] = None,
    geo_country: Optional[str] = None,
    geo_lat: Optional[float] = None,
    geo_lon: Optional[float] = None,
    geo_radius_km: float = 350.0,
    target_material: Optional[str] = None,
    lead_time_threshold_days: int = 18,
    severity_pct: float = 100.0,
    delay_days: int = 21,
) -> Dict[str, Any]:
    sub_tier_links = sub_tier_links or []
    if scenario_type not in BLAST_SCENARIOS:
        scenario_type = "single_supplier"
    severity_pct = max(5.0, min(100.0, float(severity_pct or 100.0)))
    delay_days = max(0, min(180, int(delay_days or 0)))

    comp_map = {c["id"]: c for c in companies}
    sup_map = {s["id"]: s for s in suppliers}
    g = build_directed_supply_graph(companies, suppliers, relationships, sub_tier_links)
    out_adj = g["out_adj"]
    nodes = g["nodes"]

    # 1. Identify directly disrupted seed nodes based on scenario type
    seed_ids: Set[str] = set()
    trigger_summary = ""
    target_supplier_ids = [sid for sid in (target_supplier_ids or []) if sid in sup_map or sid in nodes]

    if scenario_type == "single_supplier":
        if target_supplier_ids:
            seed_ids.add(target_supplier_ids[0])
            trigger_summary = f"Hypothetical outage of {nodes[target_supplier_ids[0]]['name']} ({severity_pct:.0f}% supply loss)."
    elif scenario_type == "multi_supplier":
        seed_ids.update(target_supplier_ids)
        trigger_summary = f"Simultaneous hypothetical outage of {len(seed_ids)} supplier(s) ({severity_pct:.0f}% loss)."
    elif scenario_type == "geographic":
        country_l = (geo_country or "").strip().lower()
        for s in suppliers:
            in_country = bool(country_l) and country_l in (s.get("country", "").lower() + " " + s.get("location", "").lower())
            in_radius = False
            if geo_lat is not None and geo_lon is not None and s.get("latitude") is not None and s.get("longitude") is not None:
                in_radius = haversine_km(float(geo_lat), float(geo_lon), float(s["latitude"]), float(s["longitude"])) <= float(geo_radius_km)
            if in_country or in_radius:
                seed_ids.add(s["id"])
        trigger_summary = (
            f"Regional disruption affecting {len(seed_ids)} supplier(s)"
            + (f" matching '{geo_country}'" if country_l else f" within {geo_radius_km:.0f} km of ({geo_lat}, {geo_lon})")
            + f" ({severity_pct:.0f}% loss)."
        )
    elif scenario_type == "material_shortage":
        mat_l = (target_material or "").strip()
        for s in suppliers:
            ps, _ = _product_similarity(mat_l, s)
            if ps >= 60.0 or (mat_l and mat_l.lower() in (s.get("material_category", "").lower())):
                seed_ids.add(s["id"])
        trigger_summary = f"Material shortage on '{mat_l}' impacting {len(seed_ids)} supplier(s) ({severity_pct:.0f}% availability cut)."
    elif scenario_type == "lead_time_disruption":
        for s in suppliers:
            lt = s.get("lead_time_days")
            if lt is not None and int(lt) >= int(lead_time_threshold_days):
                seed_ids.add(s["id"])
        trigger_summary = f"Lead-time shock: +{delay_days}d delay affecting {len(seed_ids)} supplier(s) with baseline lead time >= {lead_time_threshold_days}d."

    # 2. Propagate downstream via BFS across directed material-flow edges
    hop_depth: Dict[str, int] = {sid: 0 for sid in seed_ids}
    paths: Dict[str, List[str]] = {sid: [sid] for sid in seed_ids}
    q = deque(sorted(seed_ids))
    while q:
        u = q.popleft()
        if hop_depth[u] >= 5:
            continue
        for v in out_adj.get(u, ()):
            if v not in hop_depth:
                hop_depth[v] = hop_depth[u] + 1
                paths[v] = paths[u] + [v]
                q.append(v)

    # Check inferred shared upstream links (e.g. shared Tier-2 feedstock)
    inferred_shared_upstream: Set[str] = set()
    seed_upstream_sources = {
        tl["source_id"] for tl in sub_tier_links
        if tl.get("target_id") in seed_ids and tl.get("provenance") == "inferred"
    }
    for tl in sub_tier_links:
        if tl.get("source_id") in seed_upstream_sources and tl.get("target_id") not in seed_ids:
            inferred_shared_upstream.add(tl["target_id"])

    # 3. Classify every node into honest propagation state
    node_states: Dict[str, Dict[str, Any]] = {}
    affected_companies_detail: List[Dict[str, Any]] = []
    affected_materials_set: Set[str] = set()
    total_demand = 0.0
    total_shortfall = 0.0
    total_residual = 0.0
    confirmed_links_hit = 0

    for nid, nd in nodes.items():
        if nid in seed_ids:
            node_states[nid] = {
                "id": nid,
                "name": nd["name"],
                "type": nd["type"],
                "state": "disrupted",
                "color": "red",
                "hop_depth": 0,
                "path": paths[nid],
                "reason": "Directly disrupted by scenario trigger",
                "data_basis": "hypothetical",
            }
        elif nd["type"] == "company" and nid in hop_depth:
            crels = [r for r in relationships if r.get("company_id") == nid and r.get("supplier_id") in seed_ids]
            if not crels:
                # Reached via multi-tier path
                node_states[nid] = {
                    "id": nid,
                    "name": nd["name"],
                    "type": nd["type"],
                    "state": "investigate",
                    "color": "amber",
                    "hop_depth": hop_depth[nid],
                    "path": paths[nid],
                    "reason": "Indirectly downstream of disrupted node(s) — verify Tier-2 exposure",
                    "data_basis": "inferred",
                }
                continue

            comp = comp_map[nid]
            comp_demand = 0.0
            comp_shortfall = 0.0
            comp_residual = 0.0
            any_unknown = False
            any_unverified_backup = False
            alt_options = []
            hit_mats = []
            remaining_alt_cap: Dict[str, float] = {}

            for r in crels:
                confirmed_links_hit += 1
                mat = r.get("material_name", "Unknown")
                hit_mats.append(mat)
                affected_materials_set.add(mat)
                qty = float(r.get("supply_quantity_monthly") or 0.0)
                if qty <= 0:
                    any_unknown = True
                    continue
                eff_loss = severity_pct if scenario_type != "lead_time_disruption" else min(100.0, max(25.0, delay_days * 3.0))
                shortfall = round(qty * (eff_loss / 100.0), 1)
                comp_demand += qty
                comp_shortfall += shortfall

                alts = find_alternative_suppliers(comp, mat, shortfall, suppliers, exclude_supplier_ids=seed_ids)
                active_alts = [a for a in alts if a["supplier"].get("operational_status") == "active"]
                known_cap = 0.0
                unknown_cap = False
                for a in active_alts[:3]:
                    aid = a["supplier_id"]
                    cap = a["supplier"].get("monthly_supply_capacity")
                    if cap is None:
                        unknown_cap = True
                    else:
                        if aid not in remaining_alt_cap:
                            remaining_alt_cap[aid] = float(cap)
                        alloc = min(remaining_alt_cap[aid], max(0.0, shortfall - known_cap))
                        remaining_alt_cap[aid] -= alloc
                        known_cap += alloc
                    if a["supplier"].get("verification_status") != "verified":
                        any_unverified_backup = True
                if unknown_cap and not active_alts:
                    any_unknown = True
                residual = round(max(0.0, shortfall - known_cap), 1)
                comp_residual += residual
                alt_options.append({
                    "material_name": mat,
                    "unit": r.get("unit", "units/mo"),
                    "baseline_qty": qty,
                    "estimated_shortfall": shortfall,
                    "active_alternatives_found": len(active_alts),
                    "top3_stated_capacity": round(known_cap, 1),
                    "residual_unmet_qty": residual,
                    "best_alternative": {
                        "supplier_id": active_alts[0]["supplier_id"],
                        "name": active_alts[0]["name"],
                        "distance_km": active_alts[0]["distance_km"],
                        "match_score": active_alts[0]["match_score"],
                        "verification_status": active_alts[0]["supplier"].get("verification_status"),
                    } if active_alts else None,
                })

            total_demand += comp_demand
            total_shortfall += comp_shortfall
            total_residual += comp_residual

            if any_unknown and comp_shortfall == 0:
                st, color, reason = "unknown", "grey", "Missing relationship quantity or capacity data"
            elif comp_residual > 0:
                st, color, reason = "affected", "orange", f"Insufficient active backup capacity — estimated residual shortfall {comp_residual:.1f} units/mo"
            elif any_unverified_backup:
                st, color, reason = "investigate", "amber", "Stated backup capacity covers shortfall but remains UNVERIFIED"
            else:
                st, color, reason = "supported", "green", "Feasible verified active alternative(s) cover projected shortfall"

            node_states[nid] = {
                "id": nid,
                "name": nd["name"],
                "type": nd["type"],
                "state": st,
                "color": color,
                "hop_depth": hop_depth[nid],
                "path": paths[nid],
                "reason": reason,
                "data_basis": "estimated",
            }
            affected_companies_detail.append({
                "company_id": nid,
                "company_name": comp["name"],
                "location": comp.get("location", ""),
                "state": st,
                "color": color,
                "hop_depth": hop_depth[nid],
                "affected_materials": sorted(set(hit_mats)),
                "baseline_qty": round(comp_demand, 1),
                "estimated_shortfall": round(comp_shortfall, 1),
                "residual_unmet_qty": round(comp_residual, 1),
                "recovery_options": alt_options,
                "reason": reason,
            })
        elif nid in inferred_shared_upstream:
            node_states[nid] = {
                "id": nid,
                "name": nd["name"],
                "type": nd["type"],
                "state": "investigate",
                "color": "amber",
                "hop_depth": 1,
                "path": [nid],
                "reason": "Shares INFERRED Tier-2 upstream source with disrupted supplier — verify independence",
                "data_basis": "inferred",
            }
        elif nid in hop_depth:
            node_states[nid] = {
                "id": nid,
                "name": nd["name"],
                "type": nd["type"],
                "state": "affected",
                "color": "orange",
                "hop_depth": hop_depth[nid],
                "path": paths[nid],
                "reason": "Downstream intermediate node in propagation path",
                "data_basis": "confirmed",
            }
        else:
            # Unaffected or missing data check
            if nd["type"] == "supplier":
                s = sup_map.get(nid, {})
                if s.get("monthly_supply_capacity") is None and not s.get("products"):
                    node_states[nid] = {"id": nid, "name": nd["name"], "type": nd["type"], "state": "unknown", "color": "grey", "hop_depth": None, "path": [], "reason": "Missing capacity and product catalog", "data_basis": "unknown"}
                else:
                    node_states[nid] = {"id": nid, "name": nd["name"], "type": nd["type"], "state": "supported", "color": "green", "hop_depth": None, "path": [], "reason": "Outside blast radius", "data_basis": "confirmed"}
            else:
                node_states[nid] = {"id": nid, "name": nd["name"], "type": nd["type"], "state": "supported", "color": "green", "hop_depth": None, "path": [], "reason": "Not dependent on disrupted node(s)", "data_basis": "confirmed"}

    state_counts = {"disrupted": 0, "affected": 0, "investigate": 0, "supported": 0, "unknown": 0}
    for ns in node_states.values():
        state_counts[ns["state"]] = state_counts.get(ns["state"], 0) + 1

    baseline_fulfillment = 100.0 if total_demand > 0 else None
    disrupted_fulfillment = round(max(0.0, (total_demand - total_shortfall) / total_demand * 100.0), 1) if total_demand > 0 else None
    post_backup_fulfillment = round(max(0.0, (total_demand - total_residual) / total_demand * 100.0), 1) if total_demand > 0 else None

    return {
        "scenario_type": scenario_type,
        "scenario_label": BLAST_SCENARIOS[scenario_type],
        "trigger_summary": trigger_summary,
        "is_hypothetical": True,
        "parameters": {
            "target_supplier_ids": sorted(list(seed_ids)),
            "geo_country": geo_country,
            "geo_radius_km": geo_radius_km if geo_lat is not None else None,
            "target_material": target_material,
            "lead_time_threshold_days": lead_time_threshold_days if scenario_type == "lead_time_disruption" else None,
            "severity_pct": severity_pct,
            "delay_days": delay_days,
        },
        "state_counts": state_counts,
        "legend": {
            "disrupted": {"color": "red", "label": "Directly Disrupted"},
            "affected": {"color": "orange", "label": "Affected (Insufficient Backup)"},
            "investigate": {"color": "amber", "label": "Investigate (Unverified / Partial / Inferred)"},
            "supported": {"color": "green", "label": "Unaffected or Supported by Active Alternative"},
            "unknown": {"color": "grey", "label": "Unknown / Insufficient Evidence"},
        },
        "before_after": {
            "baseline_fulfillment_pct": baseline_fulfillment,
            "disrupted_fulfillment_pct": disrupted_fulfillment,
            "post_backup_fulfillment_pct": post_backup_fulfillment,
            "total_affected_demand_qty": round(total_demand, 1),
            "estimated_shortfall_qty": round(total_shortfall, 1),
            "residual_unmet_qty": round(total_residual, 1),
        },
        "evidence_separation": {
            "confirmed": [
                f"{confirmed_links_hit} registered company-supplier link(s) traced from the database.",
                f"{len(seed_ids)} seed node(s) matched the scenario trigger.",
            ],
            "estimated": [
                f"Estimated shortfall: {round(total_shortfall, 1)} units/mo across {len(affected_materials_set)} material(s) (computed using modeled loss %).",
                f"Residual unmet after top-3 stated backups: {round(total_residual, 1)} units/mo.",
            ],
            "hypothetical": [
                "Scenario trigger does NOT represent a verified real-world outage.",
                "Stated alternative supplier capacity is UNVERIFIED until confirmed in the Lifeline Recovery Passport.",
                "Financial/revenue losses are NOT computed because unit pricing data is not stored in this registry.",
            ],
        },
        "affected_materials": sorted(list(affected_materials_set)),
        "affected_companies": sorted(affected_companies_detail, key=lambda x: ({"affected": 0, "investigate": 1, "unknown": 2, "supported": 3}.get(x["state"], 4), -x["estimated_shortfall"])),
        "node_states": node_states,
        "inferred_shared_upstream_suppliers": sorted(list(inferred_shared_upstream)),
    }


def compute_separated_vulnerability(
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    disruptions: List[Dict[str, Any]],
    custom_weights: Optional[Dict[str, float]] = None,
    company_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Transparent 5-dimension vulnerability framework with configurable weights.
    Honesty guarantee: `disruption_likelihood` explicitly marks statistical probability as
    Unavailable (no historical failure training data); provides a clearly labeled heuristic proxy.
    """
    # Normalize custom weights safely
    weights = dict(DEFAULT_VULN_WEIGHTS)
    if custom_weights:
        for k in weights:
            if k in custom_weights and custom_weights[k] is not None:
                weights[k] = max(0.0, float(custom_weights[k]))
        w_sum = sum(weights.values())
        if w_sum > 0:
            weights = {k: round(v / w_sum, 4) for k, v in weights.items()}
        else:
            weights = dict(DEFAULT_VULN_WEIGHTS)

    sup_map = {s["id"]: s for s in suppliers}
    scoped_rels = [r for r in relationships if (not company_id or r.get("company_id") == company_id)]
    total_rels = len(scoped_rels)
    scoped_dis = [d for d in disruptions if d.get("status") != "resolved" and (not company_id or d.get("company_id") == company_id)]

    missing_fields = []
    if total_rels == 0:
        return {
            "scope": company_id or "network",
            "overall_score": None,
            "risk_category": "Insufficient Data",
            "weights": weights,
            "default_weights": DEFAULT_VULN_WEIGHTS,
            "data_confidence_pct": 0.0,
            "missing_information": ["No registered company-supplier relationships in scope."],
            "dimensions": {},
            "methodology_note": "No links exist in scope; returning null instead of inventing a score.",
        }

    # A. Structural exposure (single-source + HHI concentration + geo concentration)
    ss_count = sum(1 for r in scoped_rels if float(r.get("dependency_pct") or 0) >= 85)
    ss_ratio = ss_count / total_rels * 100.0
    sup_occ: Dict[str, float] = {}
    geo_counts: Dict[str, int] = {}
    for r in scoped_rels:
        sup_occ[r["supplier_id"]] = sup_occ.get(r["supplier_id"], 0.0) + float(r.get("dependency_pct") or 0.0)
        s = sup_map.get(r["supplier_id"])
        if s:
            key = s.get("country") or "Unknown"
            geo_counts[key] = geo_counts.get(key, 0) + 1
    tot_w = sum(sup_occ.values()) or 1.0
    hhi = sum(((w / tot_w) * 100.0) ** 2 for w in sup_occ.values()) / 100.0
    top_geo = (max(geo_counts.values()) / sum(geo_counts.values()) * 100.0) if geo_counts else 0.0
    structural = round(ss_ratio * 0.50 + hhi * 0.25 + top_geo * 0.25, 1)

    # B. Operational vulnerability (disrupted/inactive/limited suppliers + missing capacity/lead-time)
    non_active = sum(
        1 for r in scoped_rels
        if sup_map.get(r["supplier_id"], {}).get("operational_status") in ("disrupted", "inactive", "limited")
    )
    missing_cap = sum(1 for r in scoped_rels if sup_map.get(r["supplier_id"], {}).get("monthly_supply_capacity") is None)
    missing_lt = sum(1 for r in scoped_rels if sup_map.get(r["supplier_id"], {}).get("lead_time_days") is None)
    if missing_cap:
        missing_fields.append(f"{missing_cap} linked supplier record(s) missing monthly capacity")
    if missing_lt:
        missing_fields.append(f"{missing_lt} linked supplier record(s) missing lead time")
    operational = round(min(100.0, (non_active / total_rels) * 100.0 * 0.8 + (len(scoped_dis) / max(1, total_rels)) * 100.0 * 0.2), 1)

    # C. Disruption likelihood — HONESTY: no historical training data, heuristic proxy only!
    unverified_cnt = sum(1 for r in scoped_rels if sup_map.get(r["supplier_id"], {}).get("verification_status") != "verified")
    heuristic_likelihood = round(min(100.0, (unverified_cnt / total_rels) * 45.0 + (non_active / total_rels) * 55.0), 1)
    missing_fields.append("Historical multi-year failure dataset unavailable — statistical disruption probability is NOT computed.")

    # D. Business impact (critical & high essentiality share)
    ess_w = {"critical": 100.0, "high": 72.0, "medium": 42.0, "low": 15.0}
    impact = round(sum(ess_w.get(r.get("essentiality", "medium"), 42.0) for r in scoped_rels) / total_rels, 1)

    # E. Recovery difficulty (switching difficulty + lack of active alternatives)
    sw_w = {"high": 92.0, "medium": 52.0, "low": 20.0}
    avg_sw = sum(sw_w.get(r.get("switching_difficulty", "medium"), 52.0) for r in scoped_rels) / total_rels
    no_alt = 0
    for r in scoped_rels:
        alts = sum(
            1 for s in suppliers
            if s["id"] != r["supplier_id"] and s.get("operational_status") == "active"
            and _product_similarity(r.get("material_name", ""), s)[0] >= 60.0
        )
        if alts == 0:
            no_alt += 1
    recovery_diff = round(avg_sw * 0.55 + (no_alt / total_rels * 100.0) * 0.45, 1)

    # Confidence calculation (% of core operational attributes present)
    expected_attrs = total_rels * 2
    present_attrs = expected_attrs - missing_cap - missing_lt
    confidence_pct = round(max(0.0, (present_attrs / max(1, expected_attrs)) * 100.0), 1)

    overall = round(
        structural * weights["structural_exposure"]
        + operational * weights["operational_vulnerability"]
        + heuristic_likelihood * weights["disruption_likelihood"]
        + impact * weights["business_impact"]
        + recovery_diff * weights["recovery_difficulty"],
        1,
    )
    risk_cat = (
        "Critical Exposure" if overall >= 70 else
        "High Vulnerability" if overall >= 52 else
        "Moderate Vulnerability" if overall >= 34 else
        "Low Vulnerability"
    )

    return {
        "scope": company_id or "network",
        "overall_score": overall,
        "risk_category": risk_cat,
        "is_statistical_probability": False,
        "weights": weights,
        "default_weights": DEFAULT_VULN_WEIGHTS,
        "data_confidence_pct": confidence_pct,
        "missing_information": missing_fields,
        "dimensions": {
            "structural_exposure": {
                "score": structural,
                "weight": weights["structural_exposure"],
                "inputs": {"single_source_ratio_pct": round(ss_ratio, 1), "supplier_hhi": round(hhi, 1), "top_country_share_pct": round(top_geo, 1)},
                "explanation": "50% single-source dependency ratio + 25% supplier concentration HHI + 25% top-country geographic share.",
                "mitigation": "Dual-source >=85% links across geographically distinct countries.",
            },
            "operational_vulnerability": {
                "score": operational,
                "weight": weights["operational_vulnerability"],
                "inputs": {"non_active_supplier_links": non_active, "open_disruptions": len(scoped_dis), "total_links": total_rels},
                "explanation": "80% non-active/limited/disrupted link share + 20% open disruption ratio.",
                "mitigation": "Monitor supplier status weekly and maintain pre-qualified buffer stock.",
            },
            "disruption_likelihood": {
                "score": heuristic_likelihood,
                "statistical_probability": None,
                "label": "Heuristic Proxy Only (Probability Unavailable)",
                "weight": weights["disruption_likelihood"],
                "inputs": {"unverified_supplier_links": unverified_cnt, "non_active_supplier_links": non_active},
                "explanation": "Deterministic proxy (45% unverified link share + 55% current non-active share). NOT a calibrated failure probability.",
                "mitigation": "Connect historical OTD/failure logs to train and calibrate a statistical model.",
            },
            "business_impact": {
                "score": impact,
                "weight": weights["business_impact"],
                "inputs": {"critical_links": sum(1 for r in scoped_rels if r.get("essentiality") == "critical"), "total_links": total_rels},
                "explanation": "Weighted average essentiality across linked materials (critical=100, high=72, medium=42, low=15).",
                "mitigation": "Protect critical-essentiality lines with Recovery Passports and safety stock.",
            },
            "recovery_difficulty": {
                "score": recovery_diff,
                "weight": weights["recovery_difficulty"],
                "inputs": {"avg_switching_friction": round(avg_sw, 1), "links_with_zero_active_alternatives": no_alt},
                "explanation": "55% average switching difficulty + 45% share of links with zero active alternative suppliers.",
                "mitigation": "Pre-approve backup suppliers via the 10-gate Recovery Passport before disruption occurs.",
            },
        },
        "methodology_note": (
            "Transparent 5-dimension deterministic exposure index (0-100). Weights are configurable and normalized to sum to 1.0. "
            "Missing data is explicitly surfaced and NEVER treated as zero risk or statistical certainty."
        ),
    }
