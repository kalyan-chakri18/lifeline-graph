"""
LIFELINE GRAPH — Controlled Mathematical Algorithm & Edge-Case Test Suite
Tests exact graph science, vulnerability, blast-radius, matching, and data-quality invariants
on small deterministic fixtures (zero randomness, zero external dependencies).

Run:
    python tests/test_algorithms.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blast_radius import compute_separated_vulnerability, run_blast_radius_simulation
from data_quality import compute_data_quality_report
from engine import find_alternative_suppliers
from graph_analytics import compute_graph_analytics


def _comp(cid, name, country="India", lat=18.5, lon=73.8, mats=None):
    return {
        "id": cid, "company_code": f"CMP-{cid}", "name": name, "industry": "EV",
        "location": f"City, {country}", "country": country, "latitude": lat, "longitude": lon,
        "required_materials": mats if mats is not None else ["Steel"], "required_components": [],
        "monthly_requirements": {}, "contact_email": f"{cid.lower()}@demo.test", "is_demo": True,
    }


def _sup(sid, name, products=None, cap=100, inv=50, lt=7, status="active", ver="verified", country="India", lat=19.0, lon=72.9, certs=None, committed=None, reserved=None):
    return {
        "id": sid, "supplier_code": f"SUP-{sid}", "name": name, "industry": "Metals",
        "products": products if products is not None else ["Steel"], "material_category": "Metals",
        "specifications": {"grade": "M19"}, "production_capacity": cap * 1.5 if cap is not None else None,
        "monthly_supply_capacity": cap, "available_inventory": inv,
        "committed_capacity": committed, "reserved_capacity": reserved,
        "capacity_unit": "tons/mo", "location": f"Hub, {country}", "country": country,
        "latitude": lat, "longitude": lon, "delivery_radius_km": 2000,
        "certifications": certs if certs is not None else ["ISO 9001"],
        "lead_time_days": lt, "reliability_score": 90.0, "contact_email": f"{sid.lower()}@demo.test",
        "operational_status": status, "verification_status": ver, "is_demo": True,
    }


def _rel(rid, cid, sid, mat="Steel", qty=100, dep=100, ess="critical", sw="high", unit="tons/mo"):
    return {
        "id": rid, "company_id": cid, "supplier_id": sid, "material_name": mat,
        "supply_quantity_monthly": qty, "unit": unit, "dependency_pct": dep,
        "essentiality": ess, "switching_difficulty": sw, "status": "active",
    }


class TestGraphAnalytics(unittest.TestCase):
    def test_single_source_and_exact_brandes_chain(self):
        # Directed chain: SUB-1 -> SUP-1 -> COMP-1 (N=3)
        # Only shortest path length 2 is SUB-1 -> COMP-1 passing through SUP-1!
        # Exact normalized Brandes betweenness(SUP-1) = 1 / ((3-1)*(3-2)) = 0.5
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "BridgeSup")]
        rels = [_rel("R1", "C1", "S1", dep=100)]
        sub_links = [{"id": "ST1", "source_id": "T2", "source_type": "sub_tier", "source_label": "Ore Mill", "target_id": "S1", "relationship_kind": "supplies", "provenance": "confirmed", "confidence": "high"}]

        res = compute_graph_analytics(companies, suppliers, rels, sub_links)
        self.assertEqual(res["summary"]["node_count"], 3)
        self.assertEqual(res["summary"]["edge_count"], 2)
        self.assertEqual(res["summary"]["single_source_link_count"], 1)
        self.assertAlmostEqual(res["node_metrics"]["S1"]["betweenness_centrality"], 0.5, places=4)
        self.assertAlmostEqual(res["node_metrics"]["C1"]["betweenness_centrality"], 0.0, places=4)
        self.assertTrue(res["node_metrics"]["S1"]["is_critical_bridge"])
        self.assertAlmostEqual(res["node_metrics"]["S1"]["weighted_downstream_reach"], 1.0, places=3)

    def test_multi_source_not_single_source(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "Sup1"), _sup("S2", "Sup2")]
        rels = [_rel("R1", "C1", "S1", dep=50), _rel("R2", "C1", "S2", dep=50)]
        res = compute_graph_analytics(companies, suppliers, rels)
        self.assertEqual(res["summary"]["single_source_link_count"], 0)
        self.assertEqual(res["node_metrics"]["C1"]["dependency_concentration_hhi"], 50.0)

    def test_disconnected_graph_finite_harmonic(self):
        companies = [_comp("C1", "A"), _comp("C2", "Isolated")]
        suppliers = [_sup("S1", "Sup1"), _sup("S2", "OrphanSup", products=[])]
        rels = [_rel("R1", "C1", "S1", dep=100)]
        res = compute_graph_analytics(companies, suppliers, rels)
        self.assertEqual(res["summary"]["connected_components"], 3)
        self.assertEqual(res["summary"]["isolated_node_count"], 2)
        self.assertEqual(res["node_metrics"]["C2"]["harmonic_closeness"], 0.0)
        self.assertGreater(res["node_metrics"]["S1"]["harmonic_closeness"], 0.0)

    def test_invalid_orphan_edges_ignored(self):
        companies = [_comp("C1", "A")]
        suppliers = [_sup("S1", "Sup1")]
        rels = [
            _rel("R1", "C1", "S1", qty=50, dep=100),
            _rel("BAD1", "GHOST_C", "S1", qty=50, dep=50),
            _rel("BAD2", "C1", "S1", qty=-10, dep=50),
            _rel("BAD3", "C1", "S1", qty=50, dep=150),
        ]
        res = compute_graph_analytics(companies, suppliers, rels)
        self.assertEqual(res["summary"]["edge_count"], 1)
        self.assertEqual(res["summary"]["ignored_invalid_edges"], 3)


class TestBlastRadiusAndVulnerability(unittest.TestCase):
    def test_sufficient_verified_backup_marks_supported_green(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "Primary", cap=100), _sup("S2", "VerifiedBackup", cap=200, ver="verified", status="active")]
        rels = [_rel("R1", "C1", "S1", qty=100, dep=100)]
        res = run_blast_radius_simulation("single_supplier", companies, suppliers, rels, target_supplier_ids=["S1"])
        self.assertEqual(res["node_states"]["S1"]["state"], "disrupted")
        self.assertEqual(res["node_states"]["C1"]["state"], "supported")
        self.assertEqual(res["node_states"]["C1"]["color"], "green")
        self.assertEqual(res["before_after"]["residual_unmet_qty"], 0.0)

    def test_insufficient_capacity_marks_affected_orange(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "Primary", cap=100), _sup("S2", "SmallBackup", cap=40, ver="verified", status="active")]
        rels = [_rel("R1", "C1", "S1", qty=100, dep=100)]
        res = run_blast_radius_simulation("single_supplier", companies, suppliers, rels, target_supplier_ids=["S1"])
        self.assertEqual(res["node_states"]["C1"]["state"], "affected")
        self.assertEqual(res["node_states"]["C1"]["color"], "orange")
        self.assertAlmostEqual(res["before_after"]["residual_unmet_qty"], 60.0, places=1)

    def test_unverified_backup_marks_investigate_amber(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "Primary", cap=100), _sup("S2", "UnverifiedBackup", cap=200, ver="pending", status="active")]
        rels = [_rel("R1", "C1", "S1", qty=100, dep=100)]
        res = run_blast_radius_simulation("single_supplier", companies, suppliers, rels, target_supplier_ids=["S1"])
        self.assertEqual(res["node_states"]["C1"]["state"], "investigate")
        self.assertEqual(res["node_states"]["C1"]["color"], "amber")

    def test_multi_supplier_and_geographic_modes(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [
            _sup("S1", "IndSup1", country="India", cap=100),
            _sup("S2", "IndSup2", country="India", cap=100),
            _sup("S3", "DeSup", country="Germany", cap=50),
        ]
        rels = [_rel("R1", "C1", "S1", qty=100, dep=60), _rel("R2", "C1", "S2", qty=60, dep=40)]
        geo_res = run_blast_radius_simulation("geographic", companies, suppliers, rels, geo_country="India")
        self.assertEqual(geo_res["state_counts"]["disrupted"], 2)
        self.assertEqual(geo_res["node_states"]["C1"]["state"], "affected")
        self.assertAlmostEqual(geo_res["before_after"]["residual_unmet_qty"], 110.0, places=1)

        multi_res = run_blast_radius_simulation("multi_supplier", companies, suppliers, rels, target_supplier_ids=["S1", "S2"])
        self.assertEqual(multi_res["state_counts"]["disrupted"], 2)

    def test_missing_data_vulnerability_honesty(self):
        companies = [_comp("C1", "Alpha")]
        suppliers = [_sup("S1", "Incomplete", cap=None, lt=None, ver="pending")]
        rels = [_rel("R1", "C1", "S1", qty=100, dep=100)]
        v = compute_separated_vulnerability(companies, suppliers, rels, [], custom_weights={"structural_exposure": 10})
        self.assertFalse(v["is_statistical_probability"])
        self.assertIsNone(v["dimensions"]["disruption_likelihood"]["statistical_probability"])
        self.assertEqual(v["data_confidence_pct"], 0.0)
        self.assertAlmostEqual(sum(v["weights"].values()), 1.0, places=3)


class TestMatchingAndDataQuality(unittest.TestCase):
    def test_mandatory_constraint_rejection_and_eligibility_ladder(self):
        comp = _comp("C1", "Alpha")
        sups = [
            _sup("S_INACT", "DeadSup", status="inactive", certs=["IATF 16949"]),
            _sup("S_NOCERT", "NoCertSup", status="active", certs=["ISO 9001"]),
            _sup("S_OK", "QualifiedSup", status="active", certs=["IATF 16949", "ISO 9001"], committed=30, reserved=120),
        ]
        # Without enforce_constraints, all appear with honest eligibility_status
        all_m = find_alternative_suppliers(comp, "Steel", 100, sups, required_certs=["IATF 16949"], enforce_constraints=False)
        by_id = {m["supplier_id"]: m for m in all_m}
        self.assertEqual(by_id["S_INACT"]["eligibility_status"], "rejected")
        self.assertEqual(by_id["S_NOCERT"]["eligibility_status"], "rejected")
        self.assertEqual(by_id["S_OK"]["eligibility_status"], "approved")
        self.assertEqual(by_id["S_OK"]["capacity_breakdown"]["reserved_capacity"], 120)

        # With enforce_constraints=True, incompatible candidates are strictly rejected
        strict = find_alternative_suppliers(comp, "Steel", 100, sups, required_certs=["IATF 16949"], enforce_constraints=True)
        self.assertEqual([m["supplier_id"] for m in strict], ["S_OK"])

    def test_data_quality_catches_all_violation_types(self):
        companies = [_comp("C1", "Alpha", mats=[])]
        suppliers = [_sup("S1", "Alpha Steel", products=[], cap=50, committed=80)]
        rels = [
            _rel("R1", "C1", "S1", qty=-5, dep=120, unit="kg/mo"),
            _rel("R2", "MISSING_C", "S1", qty=10, dep=50, unit="tons/mo"),
        ]
        evidence = [{"id": "E1", "supplier_id": "S1", "claim_type": "certification", "claim_text": "ISO", "expiry_date": "2020-01-01"}]
        sub = [{"id": "ST1", "provenance": "inferred"}]

        dq = compute_data_quality_report(companies, suppliers, rels, evidence, sub)
        self.assertEqual(dq["summary"]["invalid_relationships"], 2)
        self.assertEqual(dq["summary"]["inconsistent_units"], 1)
        self.assertEqual(dq["summary"]["missing_materials"], 2)
        self.assertEqual(dq["summary"]["conflicting_records"], 1)
        self.assertEqual(dq["summary"]["expired_certifications"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
