/* All Views & Three Connected Role Portals for LIFELINE GRAPH */
window.LG_VIEWS = (function () {
  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function statusBadge(st) {
    const s = String(st || '').toLowerCase();
    const map = {
      active: 'badge-green',
      verified: 'badge-green',
      accepted: 'badge-green',
      active_supply: 'badge-green',
      resolved: 'badge-green',
      limited: 'badge-amber',
      pending: 'badge-amber',
      reviewed: 'badge-blue',
      quoted: 'badge-blue',
      recovering: 'badge-blue',
      enquiry_sent: 'badge-blue',
      backup: 'badge-blue',
      disrupted: 'badge-red',
      critical: 'badge-red',
      very_high: 'badge-red',
      high: 'badge-amber',
      rejected: 'badge-red',
      declined: 'badge-red',
      inactive: 'badge-slate',
      open: 'badge-red',
      medium: 'badge-blue',
      low: 'badge-green',
    };
    return `<span class="badge ${map[s] || 'badge-slate'}"><span class="badge-dot"></span>${esc(s.replace(/_/g, ' '))}</span>`;
  }

  function critBadge(tier, label) {
    const cls = tier === 'very_high' ? 'badge-red' : tier === 'high' ? 'badge-amber' : tier === 'medium' ? 'badge-blue' : 'badge-green';
    return `<span class="badge ${cls}">${esc(label || tier)}</span>`;
  }

  /* ---------------- LANDING PAGE ---------------- */
  function landing() {
    return `
      <div class="landing">
        <nav class="landing-nav">
          <div class="brand-mark" onclick="window.LG_APP.navigate('landing')">
            <div class="brand-logo">${LG_ICONS('network', 20)}</div>
            <div>LIFELINE GRAPH<span class="brand-sub">Supply Chain Resilience</span></div>
          </div>
          <div class="row">
            <button class="btn btn-ghost-light btn-sm" onclick="window.LG_APP.openAuthModal('login')">Sign In</button>
            <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openAuthModal('register')">Register ${LG_ICONS('arrow-right', 14)}</button>
          </div>
        </nav>

        <section class="landing-hero">
          <div>
            <div class="hero-eyebrow"><span class="pulse-dot"></span> THE INDUSTRIAL RESILIENCE NETWORK · Enterprise Edition</div>
            <h1>Know every dependency. <span class="accent">Verify every alternative.</span> Coordinate every recovery.</h1>
            <p class="lead">
              Enterprise supply-chain intelligence platform helping manufacturers trace sub-tier exposure, simulate disruptions under explicit assumptions, qualify replacements through the Lifeline Recovery Passport, and coordinate recovery.
            </p>
            <div class="hero-ctas">
              <button class="btn btn-primary btn-lg" onclick="window.LG_APP.openAuthModal('login')">${LG_ICONS('network', 18)} Sign In to Network</button>
              <button class="btn btn-ghost-light btn-lg" onclick="window.LG_APP.openAuthModal('register')">${LG_ICONS('building', 18)} Register Your Company</button>
            </div>
            <div class="hero-metrics">
              <div class="hero-metric"><strong>57+</strong><span>Manufacturing Companies</span></div>
              <div class="hero-metric"><strong>69+</strong><span>Global Suppliers</span></div>
              <div class="hero-metric"><strong>8-Factor</strong><span>AI Match Engine</span></div>
              <div class="hero-metric"><strong>11-Step</strong><span>Recovery Flow</span></div>
            </div>
            <div class="trust-strip">
              <span class="trust-pill">${LG_ICONS('shield-check', 13)} PBKDF2-SHA256 Auth</span>
              <span class="trust-pill">${LG_ICONS('users', 13)} Strict Role Isolation</span>
              <span class="trust-pill">${LG_ICONS('sparkles', 13)} Grounded AI Analyst</span>
              <span class="trust-pill">${LG_ICONS('map', 13)} Live Geo Intelligence</span>
            </div>
          </div>

          <div class="hero-visual">
            <div class="hero-visual-header">
              <span>${LG_ICONS('activity', 14)} LIVE RESILIENCE GRAPH PREVIEW</span>
              <span class="badge badge-red">Simulated Disruption → Recovery</span>
            </div>
            <svg class="hero-svg" viewBox="0 0 480 340">
              <defs>
                <radialGradient id="gBlue" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#3b82f6" stop-opacity="0.35"/><stop offset="100%" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
                <radialGradient id="gRed" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#ef4444" stop-opacity="0.45"/><stop offset="100%" stop-color="#ef4444" stop-opacity="0"/></radialGradient>
              </defs>
              <circle cx="95" cy="170" r="78" fill="url(#gBlue)" />
              <circle cx="245" cy="88" r="68" fill="url(#gRed)" />

              <!-- Healthy lines -->
              <path d="M 95 170 Q 170 210 245 250" fill="none" stroke="#38bdf8" stroke-width="2" opacity="0.65"/>
              <path d="M 95 170 Q 185 180 245 170" fill="none" stroke="#38bdf8" stroke-width="2" opacity="0.45"/>
              <!-- Disrupted link -->
              <path d="M 95 170 Q 165 110 245 88" fill="none" stroke="#F43F5E" stroke-width="2.8" stroke-dasharray="7 5" class="hero-dash"/>
              <text x="155" y="108" fill="#FDA4AF" font-size="10.5" font-weight="700">DISRUPTED</text>
              <!-- Recovery pathway -->
              <path d="M 95 170 Q 245 25 390 120" fill="none" stroke="#34d399" stroke-width="3" stroke-dasharray="8 5" class="hero-dash"/>
              <text x="275" y="42" fill="#6ee7b7" font-size="10.5" font-weight="700">RECOVERY · 93% MATCH · 14 KM</text>
              <path d="M 245 170 Q 320 190 390 225" fill="none" stroke="#60a5fa" stroke-width="1.8" stroke-dasharray="5 5" opacity="0.6"/>

              <!-- Nodes -->
              <g>
                <rect x="65" y="140" width="60" height="60" rx="14" fill="#1e3a8a" stroke="#60a5fa" stroke-width="2.5"/>
                <text x="95" y="168" text-anchor="middle" fill="#fff" font-size="10" font-weight="800">APEX</text>
                <text x="95" y="182" text-anchor="middle" fill="#93c5fd" font-size="8.5" font-weight="600">MOTORS</text>
                <text x="95" y="218" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="600">Manufacturer</text>
              </g>
              <g>
                <circle cx="245" cy="88" r="28" fill="none" stroke="#F43F5E" stroke-width="2" class="pulse-ring"/>
                <circle cx="245" cy="88" r="27" fill="#dc2626" stroke="#fecaca" stroke-width="2.5"/>
                <text x="245" y="86" text-anchor="middle" fill="#fff" font-size="12" font-weight="800">!</text>
                <text x="245" y="100" text-anchor="middle" fill="#fee2e2" font-size="8" font-weight="700">FAILED</text>
                <text x="245" y="130" text-anchor="middle" fill="#FDA4AF" font-size="10" font-weight="600">Helios Alloy (Primary)</text>
              </g>
              <g>
                <circle cx="245" cy="175" r="21" fill="#0f766e" stroke="#5eead4" stroke-width="2"/>
                <text x="245" y="179" text-anchor="middle" fill="#fff" font-size="9" font-weight="700">WIRE</text>
                <text x="245" y="209" text-anchor="middle" fill="#cbd5e1" font-size="9.5">Indus Conductors</text>
              </g>
              <g>
                <circle cx="245" cy="255" r="21" fill="#0f766e" stroke="#5eead4" stroke-width="2"/>
                <text x="245" y="259" text-anchor="middle" fill="#fff" font-size="9" font-weight="700">SiC</text>
                <text x="245" y="289" text-anchor="middle" fill="#cbd5e1" font-size="9.5">VoltCore Semi</text>
              </g>
              <g>
                <circle cx="390" cy="120" r="30" fill="none" stroke="#34d399" stroke-width="2" class="pulse-ring"/>
                <circle cx="390" cy="120" r="29" fill="#059669" stroke="#a7f3d0" stroke-width="3"/>
                <text x="390" y="118" text-anchor="middle" fill="#fff" font-size="9.5" font-weight="800">ALT #1</text>
                <text x="390" y="131" text-anchor="middle" fill="#d1fae5" font-size="8" font-weight="700">READY</text>
                <text x="390" y="165" text-anchor="middle" fill="#6ee7b7" font-size="10" font-weight="700">Bharat ElectroSteel</text>
              </g>
              <g>
                <circle cx="390" cy="225" r="22" fill="#2563eb" stroke="#bfdbfe" stroke-width="2"/>
                <text x="390" y="229" text-anchor="middle" fill="#fff" font-size="9" font-weight="700">ALT #2</text>
                <text x="390" y="261" text-anchor="middle" fill="#93c5fd" font-size="9.5">Kaveri Metals</text>
              </g>
            </svg>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid rgba(148,163,184,0.16);font-size:11.5px;color:#cbd5e1;">
              <span>EV-Grade Silicon Electrical Steel · 120 tons/mo at risk</span>
              <button class="btn btn-success btn-sm" onclick="window.LG_APP.openAuthModal('login', 'company')">Sign In to Simulate</button>
            </div>
          </div>
        </section>

        <section class="landing-portals">
          <div style="font-size:12px;font-weight:700;letter-spacing:0.12em;color:#60a5fa;text-transform:uppercase;">Three Connected Role-Based Interfaces · Password-Protected Portals</div>
          <div class="portal-cards">
            <div class="portal-card" onclick="window.LG_APP.openAuthModal('login', 'admin')">
              <div class="portal-icon amber">${LG_ICONS('shield-check', 22)}</div>
              <h3>Administrator Portal</h3>
              <p>Register & verify companies and suppliers, approve pending requests, manage relationships, detect duplicate records, import/export data, and review audit logs.</p>
              <span class="btn btn-ghost-light btn-sm">Admin Sign In ${LG_ICONS('arrow-right', 13)}</span>
            </div>
            <div class="portal-card" onclick="window.LG_APP.openAuthModal('login', 'company')">
              <div class="portal-icon">${LG_ICONS('building', 22)}</div>
              <h3>Company Portal</h3>
              <p>Monitor critical dependencies, simulate supplier failures, run 8-factor alternative matching, inspect the disruption map, compare suppliers, and send supply enquiries.</p>
              <span class="btn btn-primary btn-sm">Company Sign In ${LG_ICONS('arrow-right', 13)}</span>
            </div>
            <div class="portal-card" onclick="window.LG_APP.openAuthModal('login', 'supplier')">
              <div class="portal-icon green">${LG_ICONS('factory', 22)}</div>
              <h3>Supplier Portal</h3>
              <p>Discover manufacturing companies needing your materials, receive urgent disruption enquiries, respond with capacity & lead-time quotes, and manage your catalog.</p>
              <span class="btn btn-success btn-sm">Supplier Sign In ${LG_ICONS('arrow-right', 13)}</span>
            </div>
          </div>
        </section>

        <section class="landing-capabilities">
          <div class="cap-inner">
            <div style="max-width:680px;">
              <span class="badge badge-blue">Enterprise Capabilities</span>
              <h2 style="font-size:28px;margin-top:10px;">Built for real operational recovery, not static supplier directories.</h2>
            </div>
            <div class="cap-grid">
              <div class="cap-card"><div class="kpi-icon">${LG_ICONS('search', 18)}</div><h4>Two-Way Discovery</h4><p>Companies find verified suppliers and suppliers discover matching manufacturing demand.</p></div>
              <div class="cap-card"><div class="kpi-icon green">${LG_ICONS('sparkles', 18)}</div><h4>Intelligent Matching</h4><p>Weighted 8-factor scoring over specs, capacity, inventory, proximity, lead time, and certs.</p></div>
              <div class="cap-card"><div class="kpi-icon red">${LG_ICONS('bar-chart', 18)}</div><h4>Criticality & Risk</h4><p>Transparent single-source exposure indices, heatmaps, and supplier criticality rankings.</p></div>
              <div class="cap-card"><div class="kpi-icon navy">${LG_ICONS('map', 18)}</div><h4>Geo Intelligence</h4><p>Live Leaflet + OpenStreetMap map with Haversine distance, radius filters, and recovery routes.</p></div>
              <div class="cap-card"><div class="kpi-icon amber">${LG_ICONS('network', 18)}</div><h4>Network Graph</h4><p>Interactive topology mapping Company → Supplier dependencies and recovery pathways.</p></div>
            </div>
          </div>
        </section>

        <footer class="landing-footer">
          <strong>LIFELINE GRAPH: SEE THE RISK. FIND THE ALTERNATIVE. KEEP THE SUPPLY CHAIN ALIVE.</strong>
          <div style="margin-top:8px;">All preloaded records are clearly identified sample demonstration data — not verified real-world entities.</div>
        </footer>
      </div>
    `;
  }

  /* ---------------- 1. OVERVIEW (ROLE-ADAPTED) ---------------- */
  function overview(data, user) {
    const st = data.overview.stats;
    const role = user.role;

    const flagship = role === 'company' ? `
      <div class="flagship-banner">
        <div>
          <div class="row" style="gap:8px;margin-bottom:6px;">
            <span class="badge badge-amber">${LG_ICONS('zap', 12)} Signature Demo Scenario</span>
            <span class="text-xs" style="color:#bfdbfe;">11-Step Supplier Failure → Recovery Workflow</span>
          </div>
          <h3>Simulate a Critical Supplier Failure on Apex Precision Motors</h3>
          <p>Trigger an outage at <strong>Helios Alloy Forgings</strong> (single-source supplier of EV-Grade Silicon Electrical Steel), inspect the blast radius, discover ranked alternatives on the map, compare them side by side, and send a live supply enquiry.</p>
        </div>
        <div class="row">
          <button class="btn btn-danger" onclick="window.LG_APP.simulateFlagshipDisruption()">${LG_ICONS('alert-triangle', 15)} Simulate Helios Failure</button>
          <button class="btn btn-ghost-light" onclick="window.LG_APP.navigate('disruptions')">View Disruptions</button>
        </div>
      </div>
    ` : '';

    const activeAlert = (data.overview.open_disruptions || []).length ? `
      <div class="alert alert-red">
        <div class="row" style="align-items:flex-start;">
          ${LG_ICONS('alert-triangle', 20)}
          <div>
            <strong>${st.active_disruptions} Active Supply Disruption(s) Detected</strong>
            <div class="text-sm" style="margin-top:2px;">
              ${data.overview.open_disruptions.map((d) => `${esc(d.supplier_name)} → affecting ${esc(d.company_name)} (${esc((d.affected_materials || []).join(', '))}) · ${esc(d.status.replace(/_/g, ' '))}`).join(' | ')}
            </div>
          </div>
        </div>
        <button class="btn btn-danger btn-sm" onclick="window.LG_APP.navigate('disruptions')">Open Recovery Console ${LG_ICONS('arrow-right', 13)}</button>
      </div>
    ` : '';

    // Role-specific top KPI strip
    let kpis = '';
    if (role === 'admin') {
      kpis = `
        <div class="kpi"><div><div class="kpi-label">Registered Companies</div><div class="kpi-value">${st.total_companies}</div><div class="kpi-sub">${st.pending_companies} pending verification</div></div><div class="kpi-icon navy">${LG_ICONS('building', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Registered Suppliers</div><div class="kpi-value">${st.total_suppliers}</div><div class="kpi-sub">${st.verified_suppliers} verified · ${st.active_suppliers} active</div></div><div class="kpi-icon green">${LG_ICONS('factory', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Inactive / High-Risk</div><div class="kpi-value">${st.inactive_suppliers} / ${st.high_risk_suppliers}</div><div class="kpi-sub">${st.disrupted_suppliers} disrupted right now</div></div><div class="kpi-icon red">${LG_ICONS('alert-triangle', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Critical Suppliers</div><div class="kpi-value">${st.critical_suppliers}</div><div class="kpi-sub">High or Very High criticality</div></div><div class="kpi-icon amber">${LG_ICONS('shield-alert', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Pending Verifications</div><div class="kpi-value">${st.pending_verifications}</div><div class="kpi-sub">${st.duplicate_candidates} duplicate alert(s)</div></div><div class="kpi-icon">${LG_ICONS('inbox', 20)}</div></div>
      `;
    } else if (role === 'supplier') {
      const mySup = data.mySupplier || {};
      const myEnq = data.myEnquiries || [];
      const pendingEnq = myEnq.filter((e) => e.status === 'pending').length;
      const myOpps = data.myOpportunities || [];
      kpis = `
        <div class="kpi"><div><div class="kpi-label">Monthly Spare Capacity</div><div class="kpi-value">${mySup.monthly_supply_capacity ?? '—'}</div><div class="kpi-sub">${esc(mySup.capacity_unit || '')} · Inventory: ${mySup.available_inventory ?? 'Unavailable'}</div></div><div class="kpi-icon green">${LG_ICONS('layers', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Incoming Requests</div><div class="kpi-value">${myEnq.length}</div><div class="kpi-sub">${pendingEnq} awaiting response</div></div><div class="kpi-icon amber">${LG_ICONS('inbox', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Business Opportunities</div><div class="kpi-value">${myOpps.length}</div><div class="kpi-sub">${myOpps.filter((o) => o.urgent_disruption).length} urgent disruption matches</div></div><div class="kpi-icon">${LG_ICONS('sparkles', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Operational Status</div><div class="kpi-value" style="font-size:20px;text-transform:capitalize;">${esc(mySup.operational_status || 'active')}</div><div class="kpi-sub">Verification: ${esc(mySup.verification_status || 'pending')}</div></div><div class="kpi-icon navy">${LG_ICONS('shield-check', 20)}</div></div>
      `;
    } else {
      const cv = data.companyDetail?.vulnerability || { vulnerability_score: st.vulnerability_score, vulnerability_level: st.vulnerability_level };
      const crels = data.companyDetail?.relationships || [];
      kpis = `
        <div class="kpi"><div><div class="kpi-label">Active Suppliers</div><div class="kpi-value">${crels.length}</div><div class="kpi-sub">${crels.filter((r) => r.dependency_pct >= 85).length} single-source dependencies</div></div><div class="kpi-icon navy">${LG_ICONS('link', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Network Vulnerability</div><div class="kpi-value">${cv.vulnerability_score}</div><div class="kpi-sub">${esc(cv.vulnerability_level)}</div></div><div class="kpi-icon ${cv.vulnerability_score >= 60 ? 'red' : 'amber'}">${LG_ICONS('activity', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Alternative Suppliers</div><div class="kpi-value">${st.active_suppliers}</div><div class="kpi-sub">Active in discovery network</div></div><div class="kpi-icon green">${LG_ICONS('sparkles', 20)}</div></div>
        <div class="kpi"><div><div class="kpi-label">Active Disruptions</div><div class="kpi-value">${st.active_disruptions}</div><div class="kpi-sub">${(data.companyDetail?.enquiries || []).length} procurement enquiries</div></div><div class="kpi-icon red">${LG_ICONS('alert-triangle', 20)}</div></div>
      `;
    }

    const dist = data.overview.criticality_distribution;
    const critDonut = LG_CHARTS.donut([
      { label: 'Very High', value: dist.very_high || 0, color: '#ef4444' },
      { label: 'High', value: dist.high || 0, color: '#f59e0b' },
      { label: 'Medium', value: dist.medium || 0, color: '#3b82f6' },
      { label: 'Low', value: dist.low || 0, color: '#10b981' },
    ], st.total_suppliers, 'Suppliers');

    // Bottom role-specific panel
    let rolePanel = '';
    if (role === 'supplier') {
      const enqs = data.myEnquiries || [];
      const opps = (data.myOpportunities || []).slice(0, 5);
      rolePanel = `
        <div class="grid-2">
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('inbox', 16)} Incoming Company Requests</span><span class="badge badge-amber">${enqs.filter((e) => e.status === 'pending').length} pending</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Company</th><th>Material</th><th>Qty</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  ${enqs.length ? enqs.map((e) => `<tr>
                    <td><strong>${esc(e.company_name)}</strong>${e.disruption_id ? ' <span class="badge badge-red">URGENT</span>' : ''}<div class="text-xs text-muted">${esc(e.company_location)}</div></td>
                    <td>${esc(e.material_name)}</td>
                    <td>${e.required_quantity} ${esc(e.unit)}</td>
                    <td>${statusBadge(e.status)}</td>
                    <td><button class="btn ${e.status === 'pending' ? 'btn-success' : 'btn-outline'} btn-sm" onclick="window.LG_APP.openRespondModal('${e.id}')">${e.status === 'pending' ? 'Respond' : 'View'}</button></td>
                  </tr>`).join('') : '<tr><td colspan="5" class="empty-state">No incoming requests yet.</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('sparkles', 16)} Matched Business Opportunities</span><button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('companies')">Find All Companies</button></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Company</th><th>Requirement</th><th>Distance</th><th>Match</th><th>Action</th></tr></thead>
                <tbody>
                  ${opps.map((o) => `<tr>
                    <td><strong>${esc(o.company_name)}</strong>${o.urgent_disruption ? ' <span class="badge badge-red">DISRUPTED</span>' : ''}<div class="text-xs text-muted">${esc(o.location)}</div></td>
                    <td>${esc(o.material_name)}<div class="text-xs text-muted">${o.required_qty ?? '—'} ${esc(o.unit || '')}</div></td>
                    <td>${Number(o.distance_km).toLocaleString()} km</td>
                    <td><span class="badge badge-green">${o.match_score}%</span></td>
                    <td><button class="btn btn-outline btn-sm" onclick="window.LG_APP.openCompanyDetail('${o.company_id}')">Inspect</button></td>
                  </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } else if (role === 'company' && data.companyDetail) {
      const crels = data.companyDetail.relationships || [];
      const enqs = data.companyDetail.enquiries || [];
      rolePanel = `
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('link', 16)} ${esc(data.companyDetail.company.name)} — Supplier Dependencies</span>
            <div class="row">
              <button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('alternatives')">Find Alternatives</button>
              <button class="btn btn-danger btn-sm" onclick="window.LG_APP.openReportDisruptionModal()">${LG_ICONS('alert-triangle', 13)} Report Supplier Failure</button>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Supplier</th><th>Material / Component</th><th>Volume</th><th>Dependency</th><th>Essentiality</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${crels.map((r) => `<tr>
                  <td><strong>${esc(r.supplier_name)}</strong><div class="text-xs text-muted">${esc(r.supplier_location)} · ${r.distance_km} km</div></td>
                  <td>${esc(r.material_name)}</td>
                  <td>${r.supply_quantity_monthly} ${esc(r.unit)}</td>
                  <td><strong>${r.dependency_pct}%</strong>${r.dependency_pct >= 85 ? ' <span class="badge badge-red">Single-Source</span>' : ''}</td>
                  <td>${statusBadge(r.essentiality)}</td>
                  <td>${statusBadge(r.supplier_status)}</td>
                  <td>
                    <button class="btn btn-outline btn-sm" onclick="window.LG_APP.findAltsFor('${r.company_id}', '${r.supplier_id}', '${esc(r.material_name)}', ${r.supply_quantity_monthly})">Find Alternatives</button>
                  </td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
        ${enqs.length ? `
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('send', 16)} Outgoing Supply Enquiries & Recovery Responses</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Supplier</th><th>Material</th><th>Requested</th><th>Status</th><th>Supplier Response</th></tr></thead>
                <tbody>
                  ${enqs.map((e) => `<tr>
                    <td><strong>${esc(e.supplier_name)}</strong></td>
                    <td>${esc(e.material_name)}</td>
                    <td>${e.required_quantity} ${esc(e.unit)}</td>
                    <td>${statusBadge(e.status)}</td>
                    <td class="text-sm">${e.supplier_response ? `${esc(e.supplier_response)} <div class="text-xs text-muted">Lead: ${e.quoted_lead_time_days}d · Cap: ${e.quoted_capacity}</div>` : '<span class="text-muted">Awaiting supplier response</span>'}</td>
                  </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        ` : ''}
      `;
    } else {
      // Admin activity panel
      const logs = data.overview.recent_activities || [];
      rolePanel = `
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('clock', 16)} Recent Network Activity & Audit Trail</span>
            <div class="row">
              <button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('settings')">Data Quality (${st.duplicate_candidates} dupes)</button>
              <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openSupplierFormModal()">${LG_ICONS('plus', 13)} Register Supplier</button>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Details</th></tr></thead>
              <tbody>
                ${logs.map((l) => `<tr>
                  <td class="text-xs text-muted" style="white-space:nowrap;">${esc(new Date(l.created_at).toLocaleString())}</td>
                  <td><strong>${esc(l.actor_name)}</strong> <span class="badge badge-slate">${esc(l.actor_role)}</span></td>
                  <td class="mono">${esc(l.action)}</td>
                  <td class="text-sm">${esc(l.details)}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      `;
    }

    return `
      <div class="stack">
        ${flagship}
        ${activeAlert}
        <div class="grid-kpi">${kpis}</div>
        <div class="grid-2">
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('shield-alert', 16)} Supplier Criticality Distribution</span><button class="btn btn-ghost btn-sm" onclick="window.LG_APP.navigate('criticality')">Analyze</button></div>
            <div class="card-body">${critDonut}</div>
          </div>
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('bar-chart', 16)} Top Critical Suppliers</span><button class="btn btn-ghost btn-sm" onclick="window.LG_APP.navigate('vulnerability')">Vulnerability</button></div>
            <div class="card-body">
              ${LG_CHARTS.horizontalBars((data.overview.top_critical_suppliers || []).map((c) => ({
                label: c.name,
                sub: `${c.dependent_companies_count} co(s)`,
                value: c.criticality_score,
                display: `${c.criticality_score}/100`,
              })))}
            </div>
          </div>
        </div>
        ${rolePanel}
      </div>
    `;
  }

  /* ---------------- 2. COMPANIES DIRECTORY & DISCOVERY ---------------- */
  function companies(data, user, filters) {
    const list = data.companies || [];
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('building', 17)} ${user.role === 'supplier' ? 'Find Companies Requiring Your Products' : 'Registered Manufacturing Companies'}</span>
            <div class="row">
              ${user.role === 'admin' ? `<button class="btn btn-primary btn-sm" onclick="window.LG_APP.openCompanyFormModal()">${LG_ICONS('plus', 14)} Register Company</button>` : ''}
            </div>
          </div>
          <div class="filter-bar">
            <div class="field" style="flex:1;min-width:200px;">
              <label>Search (name, product, location)</label>
              <input class="input" id="cf-q" value="${esc(filters.q || '')}" placeholder="e.g. Silicon Electrical Steel, Pune, EV..." />
            </div>
            <div class="field">
              <label>Industry</label>
              <select class="select" id="cf-industry">
                <option value="">All Industries</option>
                <option ${filters.industry === 'Automotive' ? 'selected' : ''}>Automotive</option>
                <option ${filters.industry === 'Aerospace' ? 'selected' : ''}>Aerospace</option>
                <option ${filters.industry === 'Renewable' ? 'selected' : ''}>Renewable</option>
                <option ${filters.industry === 'Medical' ? 'selected' : ''}>Medical</option>
                <option ${filters.industry === 'Industrial' ? 'selected' : ''}>Industrial</option>
              </select>
            </div>
            <div class="field">
              <label>Verification</label>
              <select class="select" id="cf-ver">
                <option value="">All Status</option>
                <option value="verified" ${filters.verification_status === 'verified' ? 'selected' : ''}>Verified</option>
                <option value="pending" ${filters.verification_status === 'pending' ? 'selected' : ''}>Pending</option>
                <option value="rejected" ${filters.verification_status === 'rejected' ? 'selected' : ''}>Rejected</option>
              </select>
            </div>
            <div class="field">
              <label>Max Dist (km)</label>
              <input class="input" type="number" id="cf-dist" value="${esc(filters.max_distance_km || '')}" style="width:98px;" placeholder="e.g. 600" />
            </div>
            <button class="btn btn-navy btn-sm" onclick="window.LG_APP.applyCompanyFilters()">${LG_ICONS('search', 14)} Filter</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Company</th><th>Industry</th><th>Location</th><th>Required Materials / Components</th><th>Dependencies</th><th>Verification</th><th>Actions</th></tr></thead>
              <tbody>
                ${list.length ? list.map((c) => `<tr>
                  <td>
                    <strong>${esc(c.name)}</strong> ${c.is_demo ? '<span class="badge badge-slate" style="font-size:9.5px;">SAMPLE</span>' : ''}
                    <div class="text-xs text-muted mono">${esc(c.company_code)}</div>
                  </td>
                  <td>${esc(c.industry)}</td>
                  <td>${esc(c.location)}${c.distance_km != null ? `<div class="text-xs" style="color:#1d4ed8;font-weight:600;">${c.distance_km} km away</div>` : ''}</td>
                  <td>${(c.required_materials || []).concat(c.required_components || []).slice(0, 3).map((m) => `<span class="badge badge-blue" style="margin:2px 2px 2px 0;">${esc(m)}</span>`).join('')}</td>
                  <td><strong>${c.supplier_count}</strong> suppliers<div class="text-xs text-muted">${c.single_source_count} single-source</div></td>
                  <td>${statusBadge(c.verification_status)}</td>
                  <td>
                    <div class="row" style="gap:5px;">
                      <button class="btn btn-outline btn-sm" onclick="window.LG_APP.openCompanyDetail('${c.id}')">Inspect</button>
                      ${user.role === 'admin' ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.openEditCompanyModal('${c.id}')" title="Edit">${LG_ICONS('edit', 13)}</button>` : ''}
                      ${user.role === 'admin' && c.verification_status === 'pending' ? `<button class="btn btn-success btn-sm" onclick="window.LG_APP.verifyEntity('company','${c.id}','verified')">Approve</button><button class="btn btn-danger btn-sm" onclick="window.LG_APP.verifyEntity('company','${c.id}','rejected')">Reject</button>` : ''}
                      ${user.role === 'admin' ? `<button class="btn btn-ghost btn-sm" onclick="window.LG_APP.deleteEntity('company','${c.id}','${esc(c.name)}')" title="Delete">${LG_ICONS('trash', 13)}</button>` : ''}
                    </div>
                  </td>
                </tr>`).join('') : `<tr><td colspan="7" class="empty-state">No companies match your search filters.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* ---------------- 3. SUPPLIERS DIRECTORY & DISCOVERY ---------------- */
  function suppliers(data, user, filters) {
    const list = data.suppliers || [];
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('factory', 17)} Supplier Discovery & Registry (${list.length})</span>
            <div class="row">
              ${user.role === 'admin' ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.openImportModal()">${LG_ICONS('upload', 13)} Import JSON/CSV</button>
              <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openSupplierFormModal()">${LG_ICONS('plus', 14)} Register Supplier</button>` : ''}
            </div>
          </div>
          <div class="filter-bar">
            <div class="field" style="flex:1;min-width:190px;">
              <label>Search (product, material, spec, city)</label>
              <input class="input" id="sf-q" value="${esc(filters.q || '')}" placeholder="e.g. M19, Copper, SiC, Pune..." />
            </div>
            <div class="field">
              <label>Category</label>
              <select class="select" id="sf-cat">
                <option value="">All Categories</option>
                ${['Electrical Steel', 'Copper Conductors', 'Semiconductors', 'Bearings & Motion', 'Thermal Materials', 'PCB Assemblies', 'Titanium Alloys', 'Aluminum Castings', 'Energy Storage', 'Sensors & Controls'].map((c) => `<option ${filters.category === c ? 'selected' : ''}>${c}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>Status</label>
              <select class="select" id="sf-status">
                <option value="">All Status</option>
                <option value="active" ${filters.operational_status === 'active' ? 'selected' : ''}>Active</option>
                <option value="limited" ${filters.operational_status === 'limited' ? 'selected' : ''}>Limited</option>
                <option value="disrupted" ${filters.operational_status === 'disrupted' ? 'selected' : ''}>Disrupted</option>
                <option value="inactive" ${filters.operational_status === 'inactive' ? 'selected' : ''}>Inactive</option>
              </select>
            </div>
            <div class="field">
              <label>Certification</label>
              <select class="select" id="sf-cert">
                <option value="">Any</option>
                ${['IATF 16949', 'ISO 9001', 'ISO 14001', 'AS9100', 'ISO 13485'].map((c) => `<option ${filters.certification === c ? 'selected' : ''}>${c}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>Max Lead (days)</label>
              <input class="input" type="number" id="sf-lt" value="${esc(filters.max_lead_time || '')}" style="width:92px;" placeholder="e.g. 14" />
            </div>
            <div class="field">
              <label>Max Dist (km)</label>
              <input class="input" type="number" id="sf-dist" value="${esc(filters.max_distance_km || '')}" style="width:98px;" placeholder="e.g. 500" />
            </div>
            <button class="btn btn-navy btn-sm" onclick="window.LG_APP.applySupplierFilters()">${LG_ICONS('search', 14)} Search</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Supplier</th><th>Products</th><th>Location</th><th>Capacity / Stock</th><th>Lead</th><th>Criticality</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody>
                ${list.length ? list.map((s) => `<tr>
                  <td>
                    <strong>${esc(s.name)}</strong> ${s.is_demo ? '<span class="badge badge-slate" style="font-size:9.5px;">SAMPLE</span>' : ''}
                    <div class="text-xs text-muted">${esc(s.material_category)} · <span class="mono">${esc(s.supplier_code)}</span></div>
                  </td>
                  <td style="max-width:210px;">${(s.products || []).slice(0, 2).map((p) => `<span class="badge badge-slate" style="margin:2px 2px 2px 0;font-size:10.5px;">${esc(p)}</span>`).join('')}</td>
                  <td>${esc(s.location)}<div class="text-xs text-muted">${esc(s.country)}${s.distance_km != null ? ` · <strong style="color:#1d4ed8;">${s.distance_km} km</strong>` : ''}</div></td>
                  <td>
                    <strong>${s.monthly_supply_capacity ?? '<em>N/A</em>'}</strong> ${esc(s.capacity_unit || '')}
                    <div class="text-xs text-muted">Stock: ${s.available_inventory ?? 'Unavailable'}</div>
                  </td>
                  <td>${s.lead_time_days != null ? `${s.lead_time_days}d` : '<em class="text-muted">N/A</em>'}</td>
                  <td>${critBadge(s.criticality_tier, `${s.criticality_score}`)}</td>
                  <td>
                    ${statusBadge(s.operational_status)}
                    <div class="text-xs" style="margin-top:3px;">${statusBadge(s.verification_status)}</div>
                  </td>
                  <td>
                    <div class="row" style="gap:5px;">
                      <button class="btn btn-outline btn-sm" onclick="window.LG_APP.openSupplierDetail('${s.id}')">View</button>
                      ${user.role === 'admin' ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.openEditSupplierModal('${s.id}')" title="Edit">${LG_ICONS('edit', 13)}</button>` : ''}
                      ${user.role === 'admin' && s.verification_status === 'pending' ? `<button class="btn btn-success btn-sm" onclick="window.LG_APP.verifyEntity('supplier','${s.id}','verified')">Verify</button><button class="btn btn-danger btn-sm" onclick="window.LG_APP.verifyEntity('supplier','${s.id}','rejected')">Reject</button>` : ''}
                      ${user.role === 'admin' ? `<button class="btn btn-ghost btn-sm" onclick="window.LG_APP.deleteEntity('supplier','${s.id}','${esc(s.name)}')">${LG_ICONS('trash', 13)}</button>` : ''}
                    </div>
                  </td>
                </tr>`).join('') : `<tr><td colspan="8" class="empty-state">No suppliers match the selected criteria.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* ---------------- 4. FIND ALTERNATIVES (MATCHING ENGINE) ---------------- */
  function alternatives(data, state) {
    const isComp = state.user && state.user.role === 'company';
    const companies = isComp
      ? (data.companies || []).filter((c) => c.id === state.user.entity_id)
      : (data.companies || []);
    const suppliers = data.suppliers || [];
    const mr = data.matchResult;
    const f = state.matchForm;

    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('sparkles', 17)} Intelligent Alternative Supplier Matching Engine</span>
            <button class="btn btn-outline btn-sm" onclick="window.LG_APP.openWeightsModal()">${LG_ICONS('info', 13)} Scoring Methodology</button>
          </div>
          <div class="filter-bar">
            <div class="field" style="min-width:200px;">
              <label>Affected Company</label>
              <select class="select" id="mf-company">
                ${companies.map((c) => `<option value="${c.id}" ${f.company_id === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}
              </select>
            </div>
            <div class="field" style="min-width:230px;flex:1;">
              <label>Material / Component Required</label>
              <input class="input" id="mf-material" value="${esc(f.material_name)}" list="mat-list" placeholder="e.g. EV-Grade Silicon Electrical Steel" />
              <datalist id="mat-list">
                <option value="EV-Grade Silicon Electrical Steel"></option>
                <option value="Enameled Copper Magnet Wire"></option>
                <option value="SiC Power Modules"></option>
                <option value="Precision Hybrid Bearings"></option>
                <option value="Thermal Interface Paste"></option>
                <option value="Aerospace PCB Assemblies"></option>
                <option value="Titanium Alloy Bar Ti-6Al-4V"></option>
                <option value="Aluminum Die-Cast Enclosures"></option>
                <option value="Optical Encoders & Sensors"></option>
              </datalist>
            </div>
            <div class="field">
              <label>Exclude Failed Supplier</label>
              <select class="select" id="mf-failed">
                <option value="">None</option>
                ${suppliers.map((s) => `<option value="${s.id}" ${f.failed_supplier_id === s.id ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>Required Qty</label>
              <input class="input" type="number" id="mf-qty" value="${esc(f.required_qty || 120)}" style="width:92px;" />
            </div>
            <div class="field">
              <label>Max Distance (km)</label>
              <input class="input" type="number" id="mf-dist" value="${esc(f.max_distance_km || '')}" placeholder="Any" style="width:100px;" />
            </div>
            <button class="btn btn-primary" onclick="window.LG_APP.runMatch()">${LG_ICONS('sparkles', 15)} FIND ALTERNATIVE SUPPLIERS</button>
          </div>
        </div>

        ${mr ? `
          <div class="alert alert-blue">
            <div>
              <strong>Showing ${mr.matches.length} ranked alternative(s) for ${esc(mr.company.name)}</strong> — <span>${esc(mr.material_name)} (${mr.required_qty}/mo)</span>
              <div class="text-xs" style="margin-top:2px;">Missing fields are explicitly flagged as <em>Unavailable</em> and never invented. Inactive or disrupted suppliers are penalized and labeled Not Recommended.</div>
            </div>
            <button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('map')">${LG_ICONS('map', 13)} Open Full Map</button>
          </div>
          ${LG_MATCHING.renderCards(mr.matches, { compareIds: state.compareIds, materialName: mr.material_name, requiredQty: mr.required_qty })}
          ${state.compareIds.length >= 2 ? `
            <div class="compare-bar">
              <div><strong>${state.compareIds.length} suppliers selected for comparison</strong> · Compare specs, distance, capacity, certifications & score side by side.</div>
              <div class="row">
                <button class="btn btn-ghost-light btn-sm" onclick="window.LG_APP.clearCompare()">Clear</button>
                <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openCompareModal()">${LG_ICONS('columns', 14)} Compare Side by Side</button>
              </div>
            </div>` : ''}
        ` : ''}
      </div>
    `;
  }

  /* ---------------- 5. DISRUPTIONS (SIGNATURE 11-STEP RECOVERY) ---------------- */
  function disruptions(data, state) {
    const list = data.disruptions || [];
    const rep = data.disruptionReport;

    return `
      <div class="stack">
        <div class="flagship-banner">
          <div>
            <h3>${LG_ICONS('alert-triangle', 18)} Disruption Response & Recovery Console</h3>
            <p>Report a real or simulated supplier failure. LIFELINE GRAPH evaluates affected materials, criticality, vulnerability, geographical distance, and recommends ranked recovery suppliers on a live map.</p>
          </div>
          <div class="row">
            <button class="btn btn-danger" onclick="window.LG_APP.simulateFlagshipDisruption()">${LG_ICONS('zap', 15)} Simulate Helios Failure</button>
            <button class="btn btn-outline" style="background:#fff;" onclick="window.LG_APP.openReportDisruptionModal()">${LG_ICONS('plus', 14)} Report Disruption</button>
            ${list.length && state.user?.role === 'admin' ? `<button class="btn btn-ghost-light btn-sm" onclick="window.LG_APP.resetDemoScenario()">${LG_ICONS('refresh', 13)} Reset Demo</button>` : ''}
          </div>
        </div>

        ${list.length ? `
          <div class="card">
            <div class="card-header"><span class="card-title">Recorded Disruptions (${list.length})</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>ID</th><th>Failed Supplier</th><th>Affected Company</th><th>Materials</th><th>Criticality</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  ${list.map((d) => `<tr style="${rep && rep.disruption.id === d.id ? 'background:#eff6ff;' : ''}">
                    <td class="mono">${esc(d.id)}</td>
                    <td><strong>${esc(d.supplier_name)}</strong><div class="text-xs text-muted">${esc(d.supplier_location || '')}</div></td>
                    <td>${esc(d.company_name)}</td>
                    <td>${(d.affected_materials || []).map((m) => `<span class="badge badge-red">${esc(m)}</span>`).join(' ')}</td>
                    <td>${statusBadge(d.criticality_score >= 75 ? 'very_high' : 'high')} <span class="text-xs text-muted">${d.criticality_score}</span></td>
                    <td>${statusBadge(d.status)}</td>
                    <td><button class="btn btn-primary btn-sm" onclick="window.LG_APP.loadDisruptionReport('${d.id}')">Open Report</button></td>
                  </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        ` : `<div class="card"><div class="empty-state">${LG_ICONS('shield-check', 40)}<h4>All suppliers currently healthy</h4><p>Click <strong>Simulate Helios Failure</strong> above to launch the flagship 11-step supplier failure-to-recovery demonstration.</p></div></div>`}

        ${rep ? `
          <div class="card">
            <div class="card-header">
              <span class="card-title">${LG_ICONS('activity', 17)} Disruption Recovery Report — ${esc(rep.failed_supplier.name)}</span>
              <div class="row">
                ${statusBadge(rep.disruption.status)}
                ${rep.disruption.status !== 'resolved' ? `<button class="btn btn-success btn-sm" onclick="window.LG_APP.resolveDisruption('${rep.disruption.id}', '${rep.disruption.selected_alternative_id || (rep.alternatives[0]?.supplier_id || '')}')">${LG_ICONS('check', 13)} Mark Supply Restored</button>` : ''}
              </div>
            </div>
            <div class="card-body stack">
              <div class="stepper">
                ${rep.recovery_steps.map((st, idx) => `
                  <div class="step-node ${st.done ? 'done' : idx === rep.recovery_steps.findIndex((x) => !x.done) ? 'current' : ''}">
                    <span class="step-num">${st.done ? '✓' : st.step}</span>${esc(st.label)}
                  </div>
                `).join('')}
              </div>

              <div class="alert alert-green">
                <div><strong>Recommended Next Action:</strong> ${esc(rep.recommended_next_action)}</div>
                ${rep.alternatives.length ? `<button class="btn btn-success btn-sm" onclick="document.getElementById('dis-alts').scrollIntoView({behavior:'smooth'})">FIND ALTERNATIVE SUPPLIERS</button>` : ''}
              </div>

              <div class="grid-4">
                <div class="kpi"><div><div class="kpi-label">Failed Supplier</div><div class="kpi-value" style="font-size:16px;">${esc(rep.failed_supplier.name)}</div><div class="kpi-sub">${esc(rep.failed_supplier.location)}</div></div><div class="kpi-icon red">${LG_ICONS('alert-triangle', 18)}</div></div>
                <div class="kpi"><div><div class="kpi-label">Affected Company</div><div class="kpi-value" style="font-size:16px;">${esc(rep.affected_company.name)}</div><div class="kpi-sub">${esc(rep.affected_material)} (${rep.required_qty} ${esc(rep.unit)})</div></div><div class="kpi-icon navy">${LG_ICONS('building', 18)}</div></div>
                <div class="kpi"><div><div class="kpi-label">Criticality Score</div><div class="kpi-value">${rep.criticality.criticality_score}</div><div class="kpi-sub">${esc(rep.criticality.level)}</div></div><div class="kpi-icon red">${LG_ICONS('shield-alert', 18)}</div></div>
                <div class="kpi"><div><div class="kpi-label">Company Vulnerability</div><div class="kpi-value">${rep.vulnerability.vulnerability_score}</div><div class="kpi-sub">${esc(rep.vulnerability.vulnerability_level)}</div></div><div class="kpi-icon amber">${LG_ICONS('activity', 18)}</div></div>
              </div>

              ${rep.other_affected_companies.length ? `
                <div class="alert alert-amber">
                  <div><strong>Blast Radius Warning — Shared Supplier Exposure:</strong> ${rep.other_affected_companies.length} other registered company(ies) also depend on ${esc(rep.failed_supplier.name)}: ${rep.other_affected_companies.map((c) => `<strong>${esc(c.company_name)}</strong> (${c.dependency_pct}% share)`).join(', ')}.</div>
                </div>
              ` : ''}

              <div>
                <h4 style="margin-bottom:8px;">${LG_ICONS('map-pin', 15)} Geographical Disruption & Recovery Map</h4>
                <div id="disruption-map" class="map-container compact"></div>
              </div>

              <div id="dis-alts">
                <div class="row-between" style="margin-bottom:12px;">
                  <h4>${LG_ICONS('sparkles', 16)} Ranked Alternative Suppliers (${rep.alternatives.length})</h4>
                  ${state.compareIds.length >= 2 ? `<button class="btn btn-primary btn-sm" onclick="window.LG_APP.openCompareModal()">${LG_ICONS('columns', 13)} Compare Selected (${state.compareIds.length})</button>` : `<span class="text-xs text-muted">Tick "Compare" on 2+ cards to compare side by side</span>`}
                </div>
                ${LG_MATCHING.renderCards(rep.alternatives, { compareIds: state.compareIds, materialName: rep.affected_material, disruptionId: rep.disruption.id, requiredQty: rep.required_qty })}
              </div>
              ${window.LG_ENTERPRISE && state.cache.commandCenter ? LG_ENTERPRISE.commandCenterPanel(state.cache.commandCenter, rep.disruption.id) : ''}
            </div>
          </div>
        ` : ''}
      </div>
    `;
  }

  /* ---------------- 6. CRITICALITY ANALYSIS ---------------- */
  function criticality(data) {
    const items = data.criticality?.suppliers || [];
    const meth = data.criticality?.methodology || '';
    return `
      <div class="stack">
        <div class="alert alert-blue"><div><strong>Criticality Scoring Methodology:</strong> ${esc(meth)}</div></div>
        <div class="grid-2">
          <div class="card">
            <div class="card-header"><span class="card-title">Supplier Criticality Ranking (Top 10)</span></div>
            <div class="card-body">
              ${LG_CHARTS.horizontalBars(items.slice(0, 10).map((s) => ({
                label: s.name,
                sub: s.material_category,
                value: s.criticality_score,
                display: `${s.criticality_score}`,
              })))}
            </div>
          </div>
          <div class="card">
            <div class="card-header"><span class="card-title">Distribution by Criticality Tier</span></div>
            <div class="card-body">
              ${LG_CHARTS.donut([
                { label: 'Very High', value: items.filter((i) => i.tier === 'very_high').length, color: '#ef4444' },
                { label: 'High', value: items.filter((i) => i.tier === 'high').length, color: '#f59e0b' },
                { label: 'Medium', value: items.filter((i) => i.tier === 'medium').length, color: '#3b82f6' },
                { label: 'Low', value: items.filter((i) => i.tier === 'low').length, color: '#10b981' },
              ], items.length, 'Suppliers')}
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">All Suppliers — Factor-Level Criticality Assessment</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Supplier</th><th>Score</th><th>Tier</th><th>Dependent Cos.</th><th>Active Alts</th><th>Key Influencing Factors</th></tr></thead>
              <tbody>
                ${items.map((s) => `<tr>
                  <td><strong>${esc(s.name)}</strong><div class="text-xs text-muted">${esc(s.material_category)} · ${esc(s.location)}</div></td>
                  <td><strong style="font-size:15px;">${s.criticality_score}</strong><div class="progress-bar" style="width:80px;margin-top:4px;"><div class="progress-fill" style="width:${s.criticality_score}%;background:${s.tier === 'very_high' ? '#ef4444' : s.tier === 'high' ? '#f59e0b' : s.tier === 'medium' ? '#3b82f6' : '#10b981'};"></div></div></td>
                  <td>${critBadge(s.tier, s.level)}</td>
                  <td><strong>${s.dependent_companies_count}</strong>${s.dependent_companies.length ? `<div class="text-xs text-muted">${esc(s.dependent_companies.slice(0, 2).join(', '))}</div>` : ''}</td>
                  <td>${s.active_alternatives_avg}</td>
                  <td class="text-xs">${(s.factors || []).map((f) => `<div>• ${esc(f)}</div>`).join('')}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* ---------------- 7. VULNERABILITY ANALYSIS ---------------- */
  function vulnerability(data) {
    const v = data.vulnerability || {};
    const m = v.metrics || {};
    const sv2 = v.separated_v2 || null;
    return `
      <div class="stack">
        <div class="alert alert-amber">
          <div><strong>Transparency Notice:</strong> ${esc(v.methodology_note || '')}</div>
        </div>
        ${sv2 && sv2.dimensions ? `
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('activity', 16)} 5-Dimension Separated Vulnerability Engine</span>
            <span class="badge badge-slate">Confidence: ${sv2.data_confidence_pct}% · Non-Probabilistic</span>
          </div>
          <div class="card-body stack" style="gap:10px;">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;">
              ${Object.entries(sv2.dimensions).map(([k, d]) => `
                <div class="dim-card" style="padding:12px;">
                  <div class="row-between"><span class="kpi-label">${esc(k.replace(/_/g, ' '))}</span><span class="text-xs mono text-muted">w=${Math.round((d.weight || 0) * 100)}%</span></div>
                  <div class="dim-score" style="color:${d.score >= 70 ? 'var(--critical)' : d.score >= 45 ? 'var(--warning)' : 'var(--success)'};">${d.score}/100</div>
                  ${d.label ? `<div class="text-xs" style="color:var(--warning);font-weight:600;">${esc(d.label)}</div>` : ''}
                  <div class="dim-formula">${esc(d.explanation || '')}</div>
                  <div class="text-xs text-muted" style="margin-top:4px;"><em>Mitigation:</em> ${esc(d.mitigation || '')}</div>
                </div>
              `).join('')}
            </div>
            ${(sv2.missing_information || []).length ? `<div class="text-xs text-muted"><strong>Disclosed Data Gaps:</strong> ${esc(sv2.missing_information.join(' · '))}</div>` : ''}
          </div>
        </div>
        ` : ''}
        <div class="grid-3">
          <div class="card"><div class="card-body">${LG_CHARTS.gauge(v.vulnerability_score, v.vulnerability_level, 'Structural Exposure Index')}</div></div>
          <div class="card">
            <div class="card-header"><span class="card-title">Exposure Breakdown</span></div>
            <div class="card-body">
              ${LG_CHARTS.horizontalBars([
                { label: 'Single-Source Ratio', value: m.single_source_ratio_pct || 0, display: `${m.single_source_ratio_pct || 0}%` },
                { label: 'Critical Material Share', value: m.critical_material_share_pct || 0, display: `${m.critical_material_share_pct || 0}%` },
                { label: 'Top Region Concentration', value: m.top_geo_share_pct || 0, display: `${m.top_geo_share_pct || 0}%` },
                { label: 'Alternative Scarcity', value: m.alternative_scarcity_pct || 0, display: `${m.alternative_scarcity_pct || 0}%` },
                { label: 'Disruption Exposure', value: m.active_disruption_exposure_pct || 0, display: `${m.active_disruption_exposure_pct || 0}%` },
              ])}
            </div>
          </div>
          <div class="card">
            <div class="card-header"><span class="card-title">Geographical Concentration</span></div>
            <div class="card-body">
              ${LG_CHARTS.horizontalBars((m.geo_distribution || []).slice(0, 6).map((g) => ({
                label: g.region,
                value: g.count,
                display: `${g.count} supplier(s)`,
                color: '#2563eb',
              })), Math.max(1, ...(m.geo_distribution || [{ count: 1 }]).map((g) => g.count)))}
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Company Vulnerability Heatmap</span></div>
          <div class="card-body">${LG_CHARTS.heatmap(v.heatmap || [])}</div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">${LG_ICONS('alert-triangle', 16)} High-Risk Single-Source Dependencies (${(v.high_risk_dependencies || []).length})</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Company</th><th>Supplier</th><th>Material</th><th>Dependency</th><th>Essentiality</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${(v.high_risk_dependencies || []).map((d) => `<tr>
                  <td><strong>${esc(d.company_name)}</strong></td>
                  <td>${esc(d.supplier_name)}</td>
                  <td>${esc(d.material_name)}</td>
                  <td><span class="badge badge-red">${d.dependency_pct}%</span></td>
                  <td>${statusBadge(d.essentiality)}</td>
                  <td>${statusBadge(d.supplier_status)}</td>
                  <td><button class="btn btn-outline btn-sm" onclick="window.LG_APP.findAltsFor('${d.company_id}','${d.supplier_id}','${esc(d.material_name)}',${d.supply_quantity_monthly})">Mitigate</button></td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* ---------------- 8. NETWORK GRAPH ---------------- */
  function graph(data, state) {
    const companies = data.companies || [];
    const gs = data.graphMetrics?.summary || data.graphData?.analytics_summary || null;
    const bridges = (data.graphMetrics?.top_bridges || []).filter((b) => b.is_critical_bridge).slice(0, 6);
    return `
      <div class="stack">
        ${gs ? `
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;">
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Directed Nodes</span><div class="dim-score" style="font-size:20px;">${gs.node_count}</div></div>
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Material-Flow Edges</span><div class="dim-score" style="font-size:20px;">${gs.edge_count}</div></div>
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Critical Bridges</span><div class="dim-score" style="font-size:20px;color:${gs.critical_bridge_count > 0 ? 'var(--critical)' : 'var(--success)'};">${gs.critical_bridge_count}</div></div>
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Single-Source Links</span><div class="dim-score" style="font-size:20px;color:${gs.single_source_link_count > 0 ? 'var(--warning)' : 'var(--success)'};">${gs.single_source_link_count}</div></div>
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Components</span><div class="dim-score" style="font-size:20px;">${gs.connected_components}</div></div>
          <div class="dim-card" style="padding:10px;"><span class="kpi-label">Supplier HHI</span><div class="dim-score" style="font-size:20px;">${gs.network_supplier_hhi}</div></div>
        </div>
        ` : ''}
        <div class="card">
        <div class="card-header">
          <span class="card-title">${LG_ICONS('network', 17)} Interactive Supply-Chain Dependency & Recovery Graph</span>
          <div class="row">
            <select class="select" id="gf-company" onchange="window.LG_APP.updateGraphFilter()">
              <option value="">All Companies (Full Network)</option>
              ${companies.map((c) => `<option value="${c.id}" ${state.graphCompanyId === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}
            </select>
            <label class="row text-xs font-semibold" style="gap:5px;cursor:pointer;">
              <input type="checkbox" id="gf-alts" ${state.graphShowAlts ? 'checked' : ''} onchange="window.LG_APP.updateGraphFilter()" /> Show Recovery Paths
            </label>
            <button class="btn btn-danger btn-sm" onclick="window.LG_APP.simulateFlagshipDisruption()">${LG_ICONS('zap', 13)} Simulate Disruption</button>
          </div>
        </div>
        <div id="network-graph-canvas" class="graph-container"></div>
        ${bridges.length ? `
        <div class="card-body" style="border-top:1px solid var(--border-subtle);">
          <div class="text-xs" style="font-weight:700;text-transform:uppercase;color:var(--text-muted);margin-bottom:6px;">Top Critical Bridge Nodes (Articulation / Sole-Supplier Conduits)</div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Node</th><th>Degree</th><th>Brandes Betweenness</th><th>Harmonic Closeness</th><th>Weighted Reach</th><th>Why Critical</th></tr></thead>
              <tbody>
                ${bridges.map((b) => `<tr>
                  <td><strong>${esc(b.name)}</strong> <span class="badge badge-red" style="font-size:9px;">BRIDGE</span></td>
                  <td class="mono">${b.total_degree} (${b.degree_centrality.toFixed(3)})</td>
                  <td class="mono">${b.betweenness_centrality.toFixed(4)}</td>
                  <td class="mono">${b.harmonic_closeness.toFixed(3)}</td>
                  <td class="mono">${b.weighted_downstream_reach} (${b.reachable_company_count} co.)</td>
                  <td class="text-xs text-muted">${esc(b.explanation)}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
        ` : ''}
      </div>
      </div>
    `;
  }

  /* ---------------- 9. GEOGRAPHICAL MAP ---------------- */
  function map(data, state) {
    const companies = data.companies || [];
    return `
      <div class="card">
        <div class="card-header">
          <span class="card-title">${LG_ICONS('map', 17)} Geographical Intelligence Map (Leaflet + OpenStreetMap)</span>
          <div class="row">
            <select class="select" id="map-company" onchange="window.LG_APP.updateMapFilter()">
              <option value="">All Locations</option>
              ${companies.map((c) => `<option value="${c.id}" ${state.mapCompanyId === c.id ? 'selected' : ''}>Focus: ${esc(c.name)}</option>`).join('')}
            </select>
            <select class="select" id="map-radius" onchange="window.LG_APP.updateMapFilter()">
              <option value="">Any Radius</option>
              <option value="250" ${state.mapRadius == 250 ? 'selected' : ''}>Within 250 km</option>
              <option value="600" ${state.mapRadius == 600 ? 'selected' : ''}>Within 600 km</option>
              <option value="1200" ${state.mapRadius == 1200 ? 'selected' : ''}>Within 1,200 km</option>
              <option value="2500" ${state.mapRadius == 2500 ? 'selected' : ''}>Within 2,500 km</option>
            </select>
            <label class="row text-xs font-semibold" style="gap:5px;cursor:pointer;">
              <input type="checkbox" id="map-cluster" ${state.mapCluster ? 'checked' : ''} onchange="window.LG_APP.updateMapFilter()" /> Cluster
            </label>
            <button class="btn btn-outline btn-sm" onclick="window.LG_APP.resetMapFilter()">Reset</button>
          </div>
        </div>
        <div id="geo-map-canvas" class="map-container"></div>
        <div class="card-body compact row" style="background:#f8fafc;border-top:1px solid #e2e8f0;font-size:12px;gap:18px;">
          <span class="legend-item"><span class="legend-swatch" style="background:#1e3a8a;border-radius:3px;"></span>Company (C)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#10b981;"></span>Active Supplier (S)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#f59e0b;"></span>Limited Supplier</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#ef4444;"></span>Disrupted Supplier (!)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#2563eb;"></span>Alternative Match (A)</span>
          <span class="text-muted" style="margin-left:auto;">Distances computed via Haversine great-circle formula.</span>
        </div>
      </div>
    `;
  }

  /* ---------------- 10. REPORTS & EXPORTS ---------------- */
  function reports(data, user) {
    const logs = data.auditLogs || [];
    const dq = data.dataQuality || null;
    const isAdmin = user && user.role === 'admin';
    return `
      <div class="stack">
        ${dq ? `
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('shield-check', 16)} Data Quality &amp; Provenance Governance Audit</span>
            <span class="badge ${dq.hygiene_score >= 85 ? 'badge-green' : dq.hygiene_score >= 65 ? 'badge-amber' : 'badge-red'}">Hygiene ${dq.hygiene_score}/100 · ${dq.total_issues} issue(s)</span>
          </div>
          <div class="card-body stack" style="gap:12px;">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:8px;">
              ${Object.entries(dq.summary || {}).map(([k, v]) => `
                <div class="dim-card" style="padding:10px;">
                  <span class="kpi-label">${esc(k.replace(/_/g, ' '))}</span>
                  <div class="dim-score" style="font-size:20px;color:${v > 0 ? 'var(--warning)' : 'var(--success)'};">${v}</div>
                </div>
              `).join('')}
            </div>
            <div>
              <div class="text-xs" style="font-weight:700;margin-bottom:6px;text-transform:uppercase;color:var(--text-muted);">5-Tier Record Provenance Classification</div>
              <div class="row" style="flex-wrap:wrap;gap:8px;">
                ${(dq.classification_breakdown || []).map((c) => `<span class="badge ${c.key === 'independently_verified' ? 'badge-green' : c.key === 'synthetic_demo' ? 'badge-amber' : c.key === 'inferred' ? 'badge-red' : 'badge-slate'}">${esc(c.label)}: <strong>${c.count}</strong></span>`).join('')}
              </div>
              <p class="text-xs text-muted" style="margin:6px 0 0;">${esc(dq.methodology_note || '')}</p>
            </div>
          </div>
        </div>
        ` : ''}
        <div class="grid-3">
          <div class="card"><div class="card-body stack" style="gap:10px;">
            <div class="kpi-icon navy">${LG_ICONS('factory', 20)}</div>
            <h4>Suppliers Registry Export (CSV)</h4>
            <p class="text-sm text-muted" style="margin:0;">Structured export of all registered suppliers, capacities, inventory, coordinates, lead times, and demo flags.</p>
            <button class="btn btn-primary btn-sm" onclick="window.LG_APP.downloadExport('/api/export/suppliers.csv', 'lifeline_graph_suppliers.csv')">${LG_ICONS('download', 14)} Download suppliers.csv</button>
          </div></div>
          <div class="card"><div class="card-body stack" style="gap:10px;">
            <div class="kpi-icon green">${LG_ICONS('building', 20)}</div>
            <h4>Companies Registry Export (CSV)</h4>
            <p class="text-sm text-muted" style="margin:0;">Manufacturing companies, coordinates, material requirements, and verification status.</p>
            <button class="btn btn-success btn-sm" onclick="window.LG_APP.downloadExport('/api/export/companies.csv', 'lifeline_graph_companies.csv')">${LG_ICONS('download', 14)} Download companies.csv</button>
          </div></div>
          <div class="card"><div class="card-body stack" style="gap:10px;">
            <div class="kpi-icon amber">${LG_ICONS('file-text', 20)}</div>
            <h4>Executive Resilience Report (JSON)</h4>
            <p class="text-sm text-muted" style="margin:0;">Full vulnerability assessment, criticality rankings, methodology metadata, and network counts.</p>
            <div class="row">
              <button class="btn btn-navy btn-sm" onclick="window.LG_APP.downloadExport('/api/export/report.json', 'lifeline_graph_resilience_report.json')">${LG_ICONS('download', 14)} Export JSON</button>
              <button class="btn btn-outline btn-sm" onclick="window.print()">Print Report</button>
            </div>
          </div></div>
        </div>
        ${isAdmin ? `
        <div class="card">
          <div class="card-header"><span class="card-title">${LG_ICONS('shield-check', 16)} Audit Trail & Data Governance Log</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Timestamp</th><th>Actor</th><th>Role</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead>
              <tbody>
                ${logs.map((l) => `<tr>
                  <td class="text-xs text-muted" style="white-space:nowrap;">${esc(new Date(l.created_at).toLocaleString())}</td>
                  <td><strong>${esc(l.actor_name)}</strong></td>
                  <td><span class="badge badge-slate">${esc(l.actor_role)}</span></td>
                  <td class="mono">${esc(l.action)}</td>
                  <td class="mono">${esc(l.entity_type)}:${esc(l.entity_id || '')}</td>
                  <td class="text-sm">${esc(l.details)}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
        ` : `<div class="alert alert-blue"><div><strong>Role-Scoped Access:</strong> Security audit logs are restricted to Administrators only.</div></div>`}
      </div>
    `;
  }

  /* ---------------- 11. SETTINGS & DATA QUALITY / PROFILE ---------------- */
  function settings(data, user) {
    const dupes = data.duplicates || [];
    const mySup = data.mySupplier;
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header"><span class="card-title">${LG_ICONS('users', 16)} Active Session & Account Security</span></div>
          <div class="card-body stack" style="gap:14px;">
            <div class="row-between">
              <div>
                <div style="font-size:16px;font-weight:700;">${esc(user.full_name)}</div>
                <div class="text-sm text-muted">${esc(user.email)} · Role: <strong style="text-transform:uppercase;">${esc(user.role)}</strong> ${user.is_demo ? '<span class="badge badge-amber">Sample Account</span>' : '<span class="badge badge-green">Registered</span>'}</div>
              </div>
              <button class="btn btn-danger btn-sm" onclick="window.LG_APP.logout()">${LG_ICONS('logout', 13)} Sign Out</button>
            </div>
            <form class="grid-3" style="padding-top:12px;border-top:1px solid #e2e8f0;align-items:end;" onsubmit="window.LG_APP.submitChangePassword(event)">
              <div class="field"><label>Current Password</label><input class="input" type="password" name="current_password" required autocomplete="current-password" /></div>
              <div class="field"><label>New Password (min 8 chars)</label><input class="input" type="password" name="new_password" minlength="8" required autocomplete="new-password" /></div>
              <div><button class="btn btn-navy btn-sm" type="submit">${LG_ICONS('shield-check', 14)} Update Password</button></div>
            </form>
          </div>
        </div>

        ${user.role === 'supplier' && mySup ? `
          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('edit', 16)} Supplier Profile & Live Capacity Management</span></div>
            <div class="card-body">
              <form id="sup-profile-form" class="grid-3" onsubmit="window.LG_APP.saveMySupplierProfile(event)">
                <div class="field"><label>Supplier Name</label><input class="input" name="name" value="${esc(mySup.name)}" /></div>
                <div class="field"><label>Operational Status</label>
                  <select class="select" name="operational_status">
                    <option value="active" ${mySup.operational_status === 'active' ? 'selected' : ''}>Active</option>
                    <option value="limited" ${mySup.operational_status === 'limited' ? 'selected' : ''}>Limited Capacity</option>
                    <option value="inactive" ${mySup.operational_status === 'inactive' ? 'selected' : ''}>Inactive / Maintenance</option>
                  </select>
                </div>
                <div class="field"><label>Lead Time (days)</label><input class="input" type="number" name="lead_time_days" value="${esc(mySup.lead_time_days ?? '')}" /></div>
                <div class="field"><label>Monthly Spare Capacity (${esc(mySup.capacity_unit)})</label><input class="input" type="number" name="monthly_supply_capacity" value="${esc(mySup.monthly_supply_capacity ?? '')}" /></div>
                <div class="field"><label>Available Inventory</label><input class="input" type="number" name="available_inventory" value="${esc(mySup.available_inventory ?? '')}" /></div>
                <div class="field"><label>Location</label><input class="input" name="location" value="${esc(mySup.location)}" /></div>
                <div class="field"><label>Delivery Radius (km)</label><input class="input" type="number" name="delivery_radius_km" value="${esc(mySup.delivery_radius_km ?? '')}" /></div>
                <div class="field"><label>Contact Name</label><input class="input" name="contact_name" value="${esc(mySup.contact_name || '')}" /></div>
                <div class="field"><label>Contact Email</label><input class="input" type="email" name="contact_email" value="${esc(mySup.contact_email || '')}" /></div>
                <div class="field" style="grid-column:1 / -1;"><label>Certifications (comma separated)</label><input class="input" name="certifications" value="${esc((mySup.certifications || []).join(', '))}" /></div>
                <div class="field" style="grid-column:1 / -1;"><label>Products Supplied (comma separated)</label><input class="input" name="products" value="${esc((mySup.products || []).join(', '))}" /></div>
                <div class="field" style="grid-column:1 / -1;"><label>Technical Specifications (JSON)</label><textarea class="textarea mono" name="specifications" style="min-height:70px;">${esc(JSON.stringify(mySup.specifications || {}))}</textarea></div>
                <div style="grid-column:1 / -1;display:flex;justify-content:flex-end;">
                  <button class="btn btn-primary" type="submit">Save Supplier Profile</button>
                </div>
              </form>
            </div>
          </div>
        ` : ''}

        ${user.role === 'admin' ? `
          <div class="card">
            <div class="card-header">
              <span class="card-title">${LG_ICONS('link', 16)} Supplier Relationship Management (${(data.relationships || []).length})</span>
              <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openRelationshipFormModal()">${LG_ICONS('plus', 13)} Add Relationship</button>
            </div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Company</th><th>Supplier</th><th>Material Supplied</th><th>Qty / Mo</th><th>Dependency</th><th>Alternatives</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  ${(data.relationships || []).length ? (data.relationships || []).map((r) => `<tr>
                    <td><strong>${esc(r.company_name)}</strong></td>
                    <td>${esc(r.supplier_name)}<div class="text-xs text-muted">${esc(r.supplier_location || '')}${r.distance_km != null ? ` · ${r.distance_km} km` : ''}</div></td>
                    <td>${esc(r.material_name)}</td>
                    <td>${r.supply_quantity_monthly} ${esc(r.unit)}</td>
                    <td><strong>${r.dependency_pct}%</strong>${r.dependency_pct >= 85 ? ' <span class="badge badge-red">Single-Source</span>' : ''}</td>
                    <td><span class="badge ${r.alternative_count > 0 ? 'badge-green' : 'badge-amber'}">${r.alternative_count} alt(s)</span></td>
                    <td>${statusBadge(r.status)}</td>
                    <td><button class="btn btn-ghost btn-sm" onclick="window.LG_APP.deleteRelationship('${r.id}')" title="Remove">${LG_ICONS('trash', 13)}</button></td>
                  </tr>`).join('') : '<tr><td colspan="8" class="empty-state">No relationships configured.</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('users', 16)} User &amp; Access Management (${(data.adminUsers || []).length})</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Email</th><th>Name</th><th>Role</th><th>Linked Entity</th><th>Action</th></tr></thead>
                <tbody>
                  ${(data.adminUsers || []).map((u) => `<tr>
                    <td class="mono">${esc(u.email)}</td>
                    <td><strong>${esc(u.full_name)}</strong>${u.is_demo ? ' <span class="badge badge-slate" style="font-size:9px;">DEMO</span>' : ''}</td>
                    <td><span class="badge badge-blue">${esc(u.role)}</span></td>
                    <td class="mono text-xs">${esc(u.entity_id || 'System')}</td>
                    <td><button class="btn btn-outline btn-sm" onclick="window.LG_APP.openAdminResetPwModal('${esc(u.id)}','${esc(u.email)}')">Reset Password</button></td>
                  </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><span class="card-title">${LG_ICONS('alert-triangle', 16)} Data Quality — Detected Duplicate Candidates (${dupes.length})</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Record A</th><th>Record B</th><th>Confidence</th><th>Match Reasons</th><th>Action</th></tr></thead>
                <tbody>
                  ${dupes.length ? dupes.map((d) => `<tr>
                    <td><strong>${esc(d.supplier_a.name)}</strong><div class="text-xs text-muted">${esc(d.supplier_a.code)} · ${statusBadge(d.supplier_a.status)}</div></td>
                    <td><strong>${esc(d.supplier_b.name)}</strong><div class="text-xs text-muted">${esc(d.supplier_b.code)} · ${statusBadge(d.supplier_b.status)}</div></td>
                    <td><span class="badge badge-amber">${d.confidence}%</span></td>
                    <td class="text-xs">${esc(d.reasons.join('; '))}</td>
                    <td><button class="btn btn-danger btn-sm" onclick="window.LG_APP.deleteEntity('supplier','${d.supplier_b.id}','${esc(d.supplier_b.name)}')">Remove Duplicate</button></td>
                  </tr>`).join('') : '<tr><td colspan="5" class="empty-state">No potential duplicate supplier records detected.</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>
        ` : ''}

        <div class="card">
          <div class="card-header"><span class="card-title">${LG_ICONS('info', 16)} Platform Architecture & Sample Data Notice</span></div>
          <div class="card-body text-sm text-muted">
            <p style="margin-top:0;"><strong>LIFELINE GRAPH</strong> runs with a modular Python REST API + SQLite3 database (with a drop-in <code>schema_postgres_postgis.sql</code> included for PostgreSQL + PostGIS production deployments).</p>
            <p style="margin-bottom:0;">All pre-seeded companies, suppliers, inventory figures, certifications, and historical reliability scores are <strong>sample demonstration data</strong> and are not externally verified records. Newly registered records default to <em>Pending Verification</em> and display <em>Unavailable</em> for missing fields.</p>
          </div>
        </div>
      </div>
    `;
  }

  /* ---------------- 12. AI ANALYST RECOMMENDATIONS ---------------- */
  function aiAnalyst(data, user) {
    const rep = data.aiAnalyst;
    const companies = data.companies || [];
    if (!rep) {
      return `<div class="card"><div class="empty-state">${LG_ICONS('sparkles', 32)}<h4>Loading AI Analyst report…</h4></div></div>`;
    }
    const g = rep.resilience_grade || { grade: 'C', label: 'Moderate', color: '#2563eb' };
    const prioBadge = (p) => p === 'CRITICAL' ? 'badge-red' : p === 'HIGH' ? 'badge-amber' : p === 'MEDIUM' ? 'badge-blue' : 'badge-green';
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('sparkles', 17)} AI Supply-Chain Analyst — Resilience Recommendations</span>
            <div class="row">
              ${user.role === 'admin' ? `
                <select class="select" id="ai-company-select" onchange="window.LG_APP.changeAiAnalystCompany(this.value)">
                  ${companies.map((c) => `<option value="${esc(c.id)}" ${rep.company.id === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}
                </select>
              ` : `<span class="badge badge-navy">${esc(rep.company.name)}</span>`}
              <button class="btn btn-primary btn-sm" onclick="window.LG_CHATBOT.toggle()">${LG_ICONS('sparkles', 13)} Ask AI Assistant</button>
            </div>
          </div>
          <div class="card-body">
            <div style="display:flex;gap:18px;align-items:center;flex-wrap:wrap;">
              <div class="ai-grade-badge" style="background:${esc(g.color)};">
                ${esc(g.grade)}<small>Grade</small>
              </div>
              <div style="flex:1;min-width:260px;">
                <div class="row" style="gap:8px;margin-bottom:4px;">
                  <strong style="font-size:18px;color:#0f172a;">${esc(rep.company.name)}</strong>
                  <span class="badge badge-slate">${esc(rep.company.industry)} · ${esc(rep.company.location)}</span>
                  <span class="badge ${rep.vulnerability_score >= 60 ? 'badge-red' : rep.vulnerability_score >= 40 ? 'badge-amber' : 'badge-green'}">Vulnerability ${rep.vulnerability_score}/100 (${esc(g.label)})</span>
                </div>
                <p class="text-sm" style="margin:0;color:#334155;">${esc(rep.executive_summary)}</p>
              </div>
            </div>
          </div>
        </div>

        <div class="alert alert-blue text-xs"><div><strong>Grounded AI Notice:</strong> ${esc(rep.disclaimer)}</div></div>

        <div class="stack" style="gap:12px;">
          <h3 style="margin:0;font-size:16px;">Prioritized Recommendations (${(rep.recommendations || []).length})</h3>
          ${(rep.recommendations || []).map((r) => `
            <div class="ai-rec-card prio-${esc(r.priority)}">
              <div class="row-between">
                <div class="row" style="gap:8px;">
                  <span class="badge ${prioBadge(r.priority)}">${esc(r.priority)}</span>
                  <span class="badge badge-slate">${esc(r.category)}</span>
                  <strong style="font-size:15px;color:#0f172a;">${esc(r.title)}</strong>
                </div>
                ${r.material_name ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.findAltsFor('${esc(rep.company.id)}','${esc(r.failed_supplier_id)}','${esc(r.material_name)}',${Number(r.required_qty || 100)})">Find Alternative Suppliers</button>` : ''}
              </div>
              <div class="text-sm" style="color:#334155;"><strong>Finding:</strong> ${esc(r.problem)}</div>
              <div class="text-sm" style="color:#065f46;"><strong>Recommended Action:</strong> ${esc(r.action)}</div>
              <div class="text-xs text-muted"><strong>Expected Resilience Impact:</strong> ${esc(r.impact_est)}</div>
              ${(r.top_alternatives || []).length ? `
                <div class="stack" style="gap:6px;margin-top:4px;">
                  <div class="text-xs font-semibold" style="color:#1e3a8a;">Top Matched Backup Suppliers:</div>
                  ${r.top_alternatives.map((a) => `
                    <div class="ai-alt-row">
                      <div>
                        <strong>${esc(a.name)}</strong>
                        <span class="text-xs text-muted"> · ${esc(a.location)} · ${a.distance_km} km</span>
                        ${a.verification_status === 'verified' ? '<span class="badge badge-green" style="font-size:9.5px;margin-left:4px;">Verified</span>' : '<span class="badge badge-amber" style="font-size:9.5px;margin-left:4px;">Pending</span>'}
                      </div>
                      <div class="row" style="gap:8px;">
                        <span class="badge badge-blue">${a.match_score}% match</span>
                        <span class="text-xs text-muted">Cap: ${a.spare_capacity ?? 'N/A'} ${esc(a.unit)} · Lead: ${a.lead_time_days ?? 'N/A'}d</span>
                        <button class="btn btn-success btn-sm" onclick="window.LG_APP.openEnquiryModal('${esc(a.supplier_id)}','${esc(r.material_name)}','',${a.match_score},${Number(r.required_qty || 100)})">Request Backup</button>
                      </div>
                    </div>
                  `).join('')}
                </div>
              ` : ''}
            </div>
          `).join('') || `<div class="card"><div class="empty-state">No high-priority gaps detected! Your supply network is diversified.</div></div>`}
        </div>

        <div class="grid-3">
          <div class="card"><div class="card-header"><span class="card-title">30-Day Immediate Actions</span></div><div class="card-body text-sm"><ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;">${(rep.roadmap?.days_30 || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
          <div class="card"><div class="card-header"><span class="card-title">60-Day Diversification Plan</span></div><div class="card-body text-sm"><ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;">${(rep.roadmap?.days_60 || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
          <div class="card"><div class="card-header"><span class="card-title">90-Day Resilience Target</span></div><div class="card-body text-sm"><ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;">${(rep.roadmap?.days_90 || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
        </div>
      </div>
    `;
  }

  return { landing, overview, companies, suppliers, alternatives, disruptions, criticality, vulnerability, graph, map, reports, settings, aiAnalyst, statusBadge };
})();
