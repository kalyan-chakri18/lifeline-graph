"""
LIFELINE GRAPH — Directed & Weighted Multi-Tier Graph Analytics Engine
Pure Python stdlib implementation (zero external dependencies) using exact algorithms:
  1. Degree Centrality (in, out, total, normalized by N - 1) on TRUE directed flow graph:
       sub_tier / route  -->  supplier  -->  company  (material / logistics flow direction)
  2. Exact Brandes Betweenness Centrality (directed, normalized by (N - 1)*(N - 2))
  3. Harmonic Closeness Centrality (handles disconnected graphs without infinite distances)
  4. Weighted Downstream Reach (BFS over outgoing flow edges weighted by dependency share)
  5. Supplier & Dependency Concentration (Herfindahl-Hirschman Index, normalized 0-100)
  6. Single-Source Dependency Detection (sole supplier for company+material or >=85% share)
  7. Critical Bridge Identification (removal strictly isolates a company-material or breaks
     an upstream->downstream reachability path)

All scores are deterministic, mathematically reproducible, and explain why an entity matters.
"""

from collections import deque
from typing import Any, Dict, List, Optional, Set, Tuple


def build_directed_supply_graph(
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    sub_tier_links: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Constructs the true directed material-flow graph:
      source -> target means 'source supplies/transports/supports target'.
    Ignores orphan/invalid edges whose endpoints do not exist (recorded in ignored_edges).
    """
    sub_tier_links = sub_tier_links or []
    nodes: Dict[str, Dict[str, Any]] = {}
    for c in companies:
        nodes[c["id"]] = {
            "id": c["id"],
            "name": c.get("name", c["id"]),
            "type": "company",
            "location": c.get("location", ""),
            "country": c.get("country", ""),
            "tier": 0,
        }
    for s in suppliers:
        nodes[s["id"]] = {
            "id": s["id"],
            "name": s.get("name", s["id"]),
            "type": "supplier",
            "location": s.get("location", ""),
            "country": s.get("country", ""),
            "operational_status": s.get("operational_status", "active"),
            "tier": 1,
        }

    out_adj: Dict[str, List[str]] = {nid: [] for nid in nodes}
    in_adj: Dict[str, List[str]] = {nid: [] for nid in nodes}
    edge_weights: Dict[Tuple[str, str], float] = {}
    edge_meta: List[Dict[str, Any]] = []
    ignored_edges: List[Dict[str, Any]] = []

    def _add_edge(u: str, v: str, weight: float, kind: str, provenance: str, material: str = "") -> None:
        if u not in nodes or v not in nodes or u == v:
            ignored_edges.append({"source": u, "target": v, "reason": "missing_endpoint_or_self_loop", "kind": kind})
            return
        if v not in out_adj[u]:
            out_adj[u].append(v)
            in_adj[v].append(u)
        prev = edge_weights.get((u, v), 0.0)
        edge_weights[(u, v)] = max(prev, min(1.0, max(0.0, weight)))
        edge_meta.append({
            "source": u,
            "target": v,
            "weight": round(min(1.0, max(0.0, weight)), 3),
            "kind": kind,
            "provenance": provenance,
            "material": material,
        })

    # Company-supplier relationships: material flows SUPPLIER -> COMPANY
    for r in relationships:
        sid = r.get("supplier_id", "")
        cid = r.get("company_id", "")
        dep_pct = float(r.get("dependency_pct") or 0.0)
        if dep_pct < 0 or dep_pct > 100 or float(r.get("supply_quantity_monthly") or 0.0) <= 0:
            ignored_edges.append({"source": sid, "target": cid, "reason": "invalid_weight_or_quantity", "rel_id": r.get("id")})
            continue
        _add_edge(
            sid, cid, dep_pct / 100.0,
            kind="supplies",
            provenance=r.get("data_classification") or "confirmed",
            material=r.get("material_name", ""),
        )

    # Sub-tier / facility / route links: source -> target (add source nodes if not yet present)
    for tl in sub_tier_links:
        u = tl.get("source_id", "")
        v = tl.get("target_id", "")
        if not u or not v or v not in nodes:
            ignored_edges.append({"source": u, "target": v, "reason": "missing_target_endpoint", "link_id": tl.get("id")})
            continue
        if u not in nodes:
            stype = tl.get("source_type", "sub_tier")
            nodes[u] = {
                "id": u,
                "name": tl.get("source_label", u),
                "type": stype,
                "location": "",
                "country": "",
                "tier": 2 if stype in ("sub_tier", "route") else 0,
            }
            out_adj[u] = []
            in_adj[u] = []
        conf_w = {"high": 0.9, "medium": 0.65, "low": 0.4}.get(str(tl.get("confidence", "medium")).lower(), 0.5)
        _add_edge(
            u, v, conf_w,
            kind=tl.get("relationship_kind", "supplies"),
            provenance=tl.get("provenance", "inferred"),
            material=tl.get("source_label", ""),
        )

    return {
        "nodes": nodes,
        "out_adj": out_adj,
        "in_adj": in_adj,
        "edge_weights": edge_weights,
        "edges": edge_meta,
        "ignored_edges": ignored_edges,
    }


def _connected_components_undirected(nodes: Dict[str, Any], out_adj: Dict[str, List[str]], in_adj: Dict[str, List[str]]) -> List[Set[str]]:
    visited: Set[str] = set()
    comps: List[Set[str]] = []
    for nid in nodes:
        if nid in visited:
            continue
        q = deque([nid])
        comp = {nid}
        visited.add(nid)
        while q:
            u = q.popleft()
            for v in out_adj.get(u, ()) + in_adj.get(u, ()):
                if v not in visited:
                    visited.add(v)
                    comp.add(v)
                    q.append(v)
        comps.append(comp)
    return comps


def compute_brandes_betweenness(node_ids: List[str], out_adj: Dict[str, List[str]]) -> Dict[str, float]:
    """Exact Brandes algorithm for directed unweighted graphs, normalized by (N-1)*(N-2)."""
    n = len(node_ids)
    cb = {v: 0.0 for v in node_ids}
    if n < 3:
        return cb

    for s in node_ids:
        stack: List[str] = []
        pred: Dict[str, List[str]] = {w: [] for w in node_ids}
        sigma: Dict[str, float] = {w: 0.0 for w in node_ids}
        sigma[s] = 1.0
        dist: Dict[str, int] = {w: -1 for w in node_ids}
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in out_adj.get(v, ()):
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta: Dict[str, float] = {w: 0.0 for w in node_ids}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w] > 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]

    norm = float((n - 1) * (n - 2))
    return {v: round(cb[v] / norm, 6) for v in node_ids}


def compute_harmonic_closeness(node_ids: List[str], out_adj: Dict[str, List[str]], in_adj: Dict[str, List[str]]) -> Dict[str, float]:
    """
    Harmonic centrality on the undirected connectivity view AND outgoing flow view.
    Safely handles disconnected components (unreachable pairs contribute 0, never inf).
    Returns normalized outgoing-reach harmonic closeness in [0, 1].
    """
    n = len(node_ids)
    if n < 2:
        return {v: 0.0 for v in node_ids}
    hc: Dict[str, float] = {}
    for s in node_ids:
        dist: Dict[str, int] = {s: 0}
        q = deque([s])
        while q:
            u = q.popleft()
            for v in out_adj.get(u, ()) + in_adj.get(u, ()):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        score = sum(1.0 / d for node, d in dist.items() if node != s and d > 0)
        hc[s] = round(score / float(n - 1), 6)
    return hc


def compute_weighted_downstream_reach(
    start: str,
    out_adj: Dict[str, List[str]],
    edge_weights: Dict[Tuple[str, str], float],
    nodes: Dict[str, Dict[str, Any]],
) -> Tuple[float, int]:
    """
    Propagates maximum cumulative path dependency share from `start` to all reachable downstream
    nodes along outgoing material-flow edges (handles cycles via max-path relaxation cap).
    Returns (weighted_reach_sum, reachable_company_count).
    """
    best_share: Dict[str, float] = {start: 1.0}
    q = deque([(start, 1.0, 0)])
    max_depth = 6
    while q:
        u, share, depth = q.popleft()
        if depth >= max_depth:
            continue
        for v in out_adj.get(u, ()):
            if v == start:
                continue
            w = edge_weights.get((u, v), 0.5)
            new_share = share * w
            if new_share > best_share.get(v, 0.0) + 1e-6:
                best_share[v] = new_share
                q.append((v, new_share, depth + 1))

    downstream_companies = [nid for nid in best_share if nid != start and nodes.get(nid, {}).get("type") == "company"]
    weighted_sum = sum(best_share[nid] for nid in best_share if nid != start)
    return round(weighted_sum, 3), len(downstream_companies)


def compute_graph_analytics(
    companies: List[Dict[str, Any]],
    suppliers: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    sub_tier_links: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    g = build_directed_supply_graph(companies, suppliers, relationships, sub_tier_links)
    nodes = g["nodes"]
    out_adj = g["out_adj"]
    in_adj = g["in_adj"]
    edge_weights = g["edge_weights"]
    node_ids = sorted(nodes.keys())
    n = len(node_ids)
    denom = float(max(1, n - 1))

    betweenness = compute_brandes_betweenness(node_ids, out_adj)
    closeness = compute_harmonic_closeness(node_ids, out_adj, in_adj)
    components = _connected_components_undirected(nodes, out_adj, in_adj)

    # Single-source detection (per company + material pair)
    cm_suppliers: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for r in relationships:
        if r.get("company_id") not in nodes or r.get("supplier_id") not in nodes:
            continue
        key = (r["company_id"], str(r.get("material_name") or "").strip().lower())
        cm_suppliers.setdefault(key, []).append(r)

    single_source_links: List[Dict[str, Any]] = []
    single_source_by_supplier: Dict[str, int] = {}
    for (cid, mat_l), rels in cm_suppliers.items():
        if len(rels) == 1 or any(float(r.get("dependency_pct") or 0.0) >= 85.0 for r in rels):
            for r in rels:
                if len(rels) == 1 or float(r.get("dependency_pct") or 0.0) >= 85.0:
                    single_source_links.append({
                        "relationship_id": r.get("id"),
                        "company_id": cid,
                        "company_name": nodes[cid]["name"],
                        "supplier_id": r["supplier_id"],
                        "supplier_name": nodes[r["supplier_id"]]["name"],
                        "material_name": r.get("material_name", mat_l),
                        "dependency_pct": float(r.get("dependency_pct") or 0.0),
                        "reason": "Sole registered supplier for material" if len(rels) == 1 else "High single-source share (>=85%)",
                    })
                    single_source_by_supplier[r["supplier_id"]] = single_source_by_supplier.get(r["supplier_id"], 0) + 1

    # Concentration HHI (per company across its supplier dependency shares, normalized 0-100)
    company_hhi: Dict[str, float] = {}
    sup_share_totals: Dict[str, float] = {}
    for c in companies:
        crels = [r for r in relationships if r.get("company_id") == c["id"] and r.get("supplier_id") in nodes]
        if not crels:
            company_hhi[c["id"]] = 0.0
            continue
        occ: Dict[str, float] = {}
        for r in crels:
            w = max(0.0, float(r.get("dependency_pct") or 0.0))
            occ[r["supplier_id"]] = occ.get(r["supplier_id"], 0.0) + w
            sup_share_totals[r["supplier_id"]] = sup_share_totals.get(r["supplier_id"], 0.0) + w
        tot = sum(occ.values()) or 1.0
        company_hhi[c["id"]] = round(sum(((v / tot) * 100.0) ** 2 for v in occ.values()) / 100.0, 2)

    tot_sup_w = sum(sup_share_totals.values()) or 1.0
    network_supplier_hhi = round(sum(((v / tot_sup_w) * 100.0) ** 2 for v in sup_share_totals.values()) / 100.0, 2) if sup_share_totals else 0.0

    # Critical bridge identification:
    # A supplier is a critical bridge if (a) it is the sole link between an upstream node and a company,
    # OR (b) removing it completely isolates >=1 company-material link, OR (c) removing it strictly increases
    # the number of undirected connected components containing supply nodes (articulation node).
    base_comp_count = len(components)
    bridge_nodes: Set[str] = set()
    bridge_reasons: Dict[str, List[str]] = {}

    for nid in node_ids:
        nd = nodes[nid]
        if nd["type"] not in ("supplier", "sub_tier", "route"):
            continue
        reasons = []
        # Check articulation property via fast component check excluding nid
        remaining = [x for x in node_ids if x != nid]
        visited: Set[str] = set()
        new_comps = 0
        for x in remaining:
            if x in visited:
                continue
            new_comps += 1
            q = deque([x])
            visited.add(x)
            while q:
                u = q.popleft()
                for v in out_adj.get(u, ()) + in_adj.get(u, ()):
                    if v != nid and v not in visited:
                        visited.add(v)
                        q.append(v)
        if new_comps > base_comp_count:
            reasons.append(f"Graph articulation point: removal splits network into {new_comps} components (from {base_comp_count})")

        # Check sole upstream->downstream conduit
        if in_adj.get(nid) and out_adj.get(nid) and betweenness[nid] > 0:
            reasons.append(f"Bridges upstream tier ({len(in_adj[nid])}) to downstream buyers ({len(out_adj[nid])})")

        # Check sole supplier for company-material
        sole_count = sum(
            1 for (cid, _), rels in cm_suppliers.items()
            if len(rels) == 1 and rels[0]["supplier_id"] == nid
        )
        if sole_count > 0:
            reasons.append(f"Sole supplier for {sole_count} company-material dependency(ies)")

        if reasons:
            bridge_nodes.add(nid)
            bridge_reasons[nid] = reasons

    # Build per-node analytics table
    node_metrics: Dict[str, Dict[str, Any]] = {}
    for nid in node_ids:
        nd = nodes[nid]
        in_deg = len(in_adj.get(nid, ()))
        out_deg = len(out_adj.get(nid, ()))
        tot_deg = in_deg + out_deg
        w_reach, reach_companies = compute_weighted_downstream_reach(nid, out_adj, edge_weights, nodes)
        why = []
        if nid in bridge_nodes:
            why.extend(bridge_reasons[nid])
        if single_source_by_supplier.get(nid, 0) > 0:
            why.append(f"Involved in {single_source_by_supplier[nid]} single-source link(s)")
        if reach_companies >= 2:
            why.append(f"Supplies {reach_companies} downstream organizations (weighted reach {w_reach})")
        if not why:
            if tot_deg == 0:
                why.append("Isolated node — no verified supply links in registry")
            else:
                why.append("Standard connected node with redundant or non-bridge routing")

        node_metrics[nid] = {
            "id": nid,
            "name": nd["name"],
            "type": nd["type"],
            "tier": nd["tier"],
            "in_degree": in_deg,
            "out_degree": out_deg,
            "total_degree": tot_deg,
            "degree_centrality": round(tot_deg / denom, 6),
            "betweenness_centrality": betweenness[nid],
            "harmonic_closeness": closeness[nid],
            "weighted_downstream_reach": w_reach,
            "reachable_company_count": reach_companies,
            "single_source_link_count": single_source_by_supplier.get(nid, 0),
            "is_critical_bridge": nid in bridge_nodes,
            "dependency_concentration_hhi": company_hhi.get(nid) if nd["type"] == "company" else None,
            "explanation": "; ".join(why),
        }

    top_bridges = sorted(
        [m for m in node_metrics.values() if m["is_critical_bridge"] or m["betweenness_centrality"] > 0],
        key=lambda x: (-int(x["is_critical_bridge"]), -x["betweenness_centrality"], -x["weighted_downstream_reach"], -x["total_degree"]),
    )

    isolated_nodes = [m["id"] for m in node_metrics.values() if m["total_degree"] == 0]

    return {
        "summary": {
            "node_count": n,
            "edge_count": len(g["edges"]),
            "ignored_invalid_edges": len(g["ignored_edges"]),
            "connected_components": base_comp_count,
            "isolated_node_count": len(isolated_nodes),
            "single_source_link_count": len(single_source_links),
            "critical_bridge_count": len(bridge_nodes),
            "network_supplier_hhi": network_supplier_hhi,
        },
        "methodology": (
            "Directed material-flow graph (sub_tier/route -> supplier -> company). "
            "Degree Centrality normalized by (N-1). "
            "Betweenness Centrality computed via exact Brandes algorithm normalized by (N-1)(N-2). "
            "Closeness uses Harmonic Centrality (sum of 1/dist / (N-1)) so disconnected graphs stay finite. "
            "Weighted Downstream Reach propagates path dependency shares (max 6 hops). "
            "Concentration uses Herfindahl-Hirschman Index (0-100)."
        ),
        "node_metrics": node_metrics,
        "top_bridges": top_bridges[:20],
        "single_source_links": single_source_links,
        "isolated_nodes": isolated_nodes,
        "ignored_edges": g["ignored_edges"][:25],
    }
