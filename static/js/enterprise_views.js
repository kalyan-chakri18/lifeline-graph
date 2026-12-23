/* Enterprise Views: Dependency Explorer, Disruption Simulator, Recovery Passport, Capacity Exchange & Command Center */
window.LG_ENTERPRISE = (function () {
  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function passportStatusBadge(st) {
    const s = String(st || '').toLowerCase();
    const cls =
      s === 'buyer_approved' || s === 'technical_fit_confirmed' || s === 'capacity_confirmed' || s === 'verified' ? 'badge-green' :
      s === 'not_suitable' || s === 'rejected' || s === 'expired' ? 'badge-red' :
      s === 'capacity_unverified' || s === 'documentation_pending' || s === 'commercial_review_pending' || s === 'technical_fit_pending' || s === 'pending' || s === 'unverified' ? 'badge-amber' :
      'badge-blue';
    return `<span class="badge ${cls}">${esc(s.replace(/_/g, ' '))}</span>`;
  }

  /* -------- 1. DEPENDENCY EXPLORER (5 Separated Risk Dimensions) -------- */
  function dependencyExplorer(cache, user, state) {
    const suppliers = cache.suppliers || [];
    const companies = cache.companies || [];
    const dep = cache.dependencyIntel;
    const isComp = user.role === 'company';
    const selType = state.depType || (isComp ? 'supplier' : 'supplier');
    const selId = state.depId || (suppliers[0]?.id || '');

    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('layers', 16)} Dependency Explorer — Separated Risk & Exposure Dimensions</span>
            <span class="badge badge-slate">No opaque blended scores</span>
          </div>
          <div class="filter-bar">
            <div class="field">
              <label>Entity Type</label>
              <select class="select" id="dep-type" onchange="window.LG_APP.changeDepTarget()">
                <option value="supplier" ${selType === 'supplier' ? 'selected' : ''}>Supplier</option>
                ${user.role !== 'supplier' ? `<option value="company" ${selType === 'company' ? 'selected' : ''}>Organization / Company</option>` : ''}
              </select>
            </div>
            <div class="field" style="flex:1;min-width:240px;">
              <label>Select Entity</label>
              <select class="select" id="dep-id" onchange="window.LG_APP.changeDepTarget()">
                ${selType === 'company'
                  ? (isComp ? companies.filter((c) => c.id === user.entity_id) : companies).map((c) => `<option value="${esc(c.id)}" ${selId === c.id ? 'selected' : ''}>${esc(c.name)} (${esc(c.location)})</option>`).join('')
                  : suppliers.map((s) => `<option value="${esc(s.id)}" ${selId === s.id ? 'selected' : ''}>${esc(s.name)} — ${esc(s.material_category)}</option>`).join('')}
              </select>
            </div>
          </div>
        </div>

        ${dep ? `
          <div class="card">
            <div class="card-header">
              <div>
                <span class="inline-code">${esc(dep.entity_type.toUpperCase())} : ${esc(dep.entity_id)}</span>
                <span class="card-title" style="margin-left:8px;">${esc(dep.name)}</span>
                <span class="text-xs text-muted" style="margin-left:8px;">${esc(dep.location || '')}</span>
              </div>
              <div class="row">
                ${dep.operational_status ? LG_VIEWS.statusBadge(dep.operational_status) : ''}
                ${LG_VIEWS.statusBadge(dep.verification_status)}
              </div>
            </div>
            <div class="card-body stack">
              <div class="dim-grid">
                ${Object.entries(dep.dimensions || {}).map(([key, d]) => `
                  <div class="dim-card">
                    <span class="kpi-label">${esc(key.replace(/_/g, ' '))}</span>
                    <div class="dim-score" style="color:${d.score === null ? 'var(--text-muted)' : d.score >= 70 ? 'var(--critical)' : d.score >= 45 ? 'var(--warning)' : 'var(--success)'};">
                      ${d.score === null ? 'Unavailable' : `${d.score}/100`}
                    </div>
                    <div class="text-xs" style="font-weight:600;color:var(--text-primary);">${esc(d.label)}</div>
                    <div class="dim-formula">${esc(d.formula)}</div>
                  </div>
                `).join('')}
              </div>

              ${dep.downstream_dependencies ? `
                <div>
                  <h4 style="font-size:13px;margin-bottom:8px;">Confirmed Downstream Dependencies (${dep.downstream_dependencies.length})</h4>
                  <div class="table-wrap">
                    <table class="data-table">
                      <thead><tr><th>Organization</th><th>Material</th><th>Volume / Mo</th><th>Dependency</th><th>Essentiality</th><th>Provenance</th></tr></thead>
                      <tbody>
                        ${dep.downstream_dependencies.length ? dep.downstream_dependencies.map((r) => `<tr>
                          <td><strong>${esc(r.company_name)}</strong></td>
                          <td>${esc(r.material_name)}</td>
                          <td class="mono">${r.quantity_monthly} ${esc(r.unit)}</td>
                          <td><strong>${r.dependency_pct}%</strong></td>
                          <td>${LG_VIEWS.statusBadge(r.essentiality)}</td>
                          <td><span class="badge badge-green">confirmed</span></td>
                        </tr>`).join('') : '<tr><td colspan="6" class="empty-state">No registered downstream company dependencies.</td></tr>'}
                      </tbody>
                    </table>
                  </div>
                </div>
              ` : ''}

              ${dep.upstream_dependencies ? `
                <div>
                  <h4 style="font-size:13px;margin-bottom:8px;">Upstream Dependencies & Sub-Tier Links (${dep.upstream_dependencies.length})</h4>
                  <div class="table-wrap">
                    <table class="data-table">
                      <thead><tr><th>Source</th><th>Relationship</th><th>Provenance</th><th>Confidence / Notes</th></tr></thead>
                      <tbody>
                        ${dep.upstream_dependencies.length ? dep.upstream_dependencies.map((u) => `<tr>
                          <td><strong>${esc(u.supplier_name || u.source_label)}</strong></td>
                          <td>${esc(u.material_name || u.relationship_kind)}</td>
                          <td>${u.provenance === 'confirmed' ? '<span class="badge badge-green">confirmed</span>' : '<span class="badge badge-amber">inferred (unconfirmed)</span>'}</td>
                          <td class="text-xs text-muted">${esc(u.source_note || `${u.dependency_pct}% share · ${u.supplier_status || ''}`)}</td>
                        </tr>`).join('') : '<tr><td colspan="4" class="empty-state">No upstream links recorded yet.</td></tr>'}
                      </tbody>
                    </table>
                  </div>
                </div>
              ` : ''}
            </div>
          </div>
        ` : `<div class="card"><div class="empty-state">Select a supplier or organization above to inspect separated dependency dimensions.</div></div>`}
      </div>
    `;
  }

  /* -------- 2. DISRUPTION SIMULATOR (6 Scenarios, Before/After, Reproducible) -------- */
  function simulator(cache, user) {
    const suppliers = cache.suppliers || [];
    const companies = cache.companies || [];
    const sims = cache.simulations || [];
    const scenTypes = cache.scenarioTypes || {
      supplier_unavailable: 'Supplier Unavailable (100% outage)',
      facility_unavailable: 'Manufacturing Facility Outage',
      transport_disruption: 'Transport Route / Port Disruption',
      component_shortage: 'Upstream Component Shortage',
      capacity_reduction: 'Partial Capacity Reduction',
      delayed_delivery: 'Extended Delivery Delay',
    };
    const latest = cache.latestSimulation;
    const br = cache.blastRadius;

    return `
      <div class="stack">
        <div class="flagship-banner">
          <div>
            <h3>Supply Chain Blast-Radius &amp; Disruption Simulator</h3>
            <p>Trace cascading multi-tier downstream propagation across single-supplier, multi-supplier, geographic, material-shortage, and lead-time shock scenarios. Every result explicitly separates Confirmed, Estimated, and Hypothetical facts.</p>
          </div>
          <span class="badge badge-amber">Hypothetical Scenario Engine</span>
        </div>

        <div class="card">
          <div class="card-header"><span class="card-title">${LG_ICONS('zap', 16)} Blast-Radius Cascading Engine (5 Scenario Modes)</span><span class="badge badge-blue">Propagation States: Red / Orange / Amber / Green / Grey</span></div>
          <form class="filter-bar" onsubmit="window.LG_APP.submitBlastRadius(event)">
            <div class="field" style="min-width:210px;">
              <label>Blast-Radius Mode</label>
              <select class="select" name="scenario_type">
                <option value="single_supplier">Single-Supplier Failure</option>
                <option value="multi_supplier">Multi-Supplier Simultaneous Failure</option>
                <option value="geographic">Geographic / Country Outage</option>
                <option value="material_shortage">Material / Component Shortage</option>
                <option value="lead_time_disruption">Lead-Time Delay Disruption</option>
              </select>
            </div>
            <div class="field" style="min-width:200px;flex:1;">
              <label>Primary Supplier (Single / Multi)</label>
              <select class="select" name="target_supplier_id">${suppliers.map((s) => `<option value="${esc(s.id)}">${esc(s.name)} (${esc(s.country)})</option>`).join('')}</select>
            </div>
            <div class="field" style="min-width:140px;">
              <label>Country (Geo Mode)</label>
              <input class="input" name="geo_country" placeholder="e.g. India" />
            </div>
            <div class="field" style="min-width:160px;">
              <label>Material (Shortage Mode)</label>
              <input class="input" name="target_material" placeholder="e.g. Silicon Steel" />
            </div>
            <div class="field"><label>Severity (%)</label><input class="input" type="number" name="severity_pct" min="5" max="100" value="100" style="width:76px;" /></div>
            <button class="btn btn-danger" type="submit">Run Blast-Radius</button>
          </form>
          ${br ? `
            <div class="card-body stack" style="border-top:1px solid var(--border-subtle);">
              <div class="row-between">
                <strong>${esc(br.scenario_label)}: <span class="text-muted">${esc(br.trigger_summary)}</span></strong>
                ${br.saved_simulation_id ? `<span class="badge badge-slate">Saved ${esc(br.saved_simulation_id)}</span>` : ''}
              </div>
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;">
                <div class="dim-card" style="border-left:4px solid #ef4444;"><span class="kpi-label">Disrupted (Red)</span><div class="dim-score" style="color:#ef4444;">${br.state_counts.disrupted}</div></div>
                <div class="dim-card" style="border-left:4px solid #f97316;"><span class="kpi-label">Affected (Orange)</span><div class="dim-score" style="color:#f97316;">${br.state_counts.affected}</div></div>
                <div class="dim-card" style="border-left:4px solid #f59e0b;"><span class="kpi-label">Investigate (Amber)</span><div class="dim-score" style="color:#f59e0b;">${br.state_counts.investigate}</div></div>
                <div class="dim-card" style="border-left:4px solid #10b981;"><span class="kpi-label">Supported (Green)</span><div class="dim-score" style="color:#10b981;">${br.state_counts.supported}</div></div>
                <div class="dim-card" style="border-left:4px solid #64748b;"><span class="kpi-label">Unknown (Grey)</span><div class="dim-score" style="color:#94a3b8;">${br.state_counts.unknown}</div></div>
              </div>
              <div class="grid-3">
                <div class="alert alert-green text-xs"><div><strong>Confirmed Facts:</strong><ul style="margin:4px 0 0;padding-left:16px;">${(br.evidence_separation.confirmed || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
                <div class="alert alert-blue text-xs"><div><strong>Estimated Impact:</strong><ul style="margin:4px 0 0;padding-left:16px;">${(br.evidence_separation.estimated || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
                <div class="alert alert-amber text-xs"><div><strong>Hypothetical Assumptions:</strong><ul style="margin:4px 0 0;padding-left:16px;">${(br.evidence_separation.hypothetical || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
              </div>
              ${br.affected_companies?.length ? `
                <div class="table-wrap">
                  <table class="data-table">
                    <thead><tr><th>Downstream Organization</th><th>State</th><th>Affected Materials</th><th>Shortfall</th><th>Residual Unmet</th><th>Explanation</th></tr></thead>
                    <tbody>
                      ${br.affected_companies.slice(0, 15).map((ac) => `<tr>
                        <td><strong>${esc(ac.company_name)}</strong><div class="text-xs text-muted">${esc(ac.location)}</div></td>
                        <td><span class="badge ${ac.color === 'orange' ? 'badge-red' : ac.color === 'amber' ? 'badge-amber' : ac.color === 'green' ? 'badge-green' : 'badge-slate'}">${esc(ac.state)}</span></td>
                        <td class="text-xs">${esc(ac.affected_materials.join(', '))}</td>
                        <td class="mono" style="color:var(--critical);">${ac.estimated_shortfall}</td>
                        <td class="mono">${ac.residual_unmet_qty}</td>
                        <td class="text-xs text-muted">${esc(ac.reason)}</td>
                      </tr>`).join('')}
                    </tbody>
                  </table>
                </div>
              ` : '<div class="text-xs text-muted">No downstream organizations inside the triggered blast radius.</div>'}
            </div>
          ` : ''}
        </div>

        <div class="card">
          <div class="card-header"><span class="card-title">Single-Organization Before/After Scenario Simulator</span></div>
          <form class="filter-bar" onsubmit="window.LG_APP.submitSimulation(event)">
            ${user.role === 'admin' ? `
              <div class="field"><label>Organization</label><select class="select" name="company_id">${companies.map((c) => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></div>
            ` : ''}
            <div class="field" style="min-width:220px;flex:1;">
              <label>Scenario Type</label>
              <select class="select" name="scenario_type">${Object.entries(scenTypes).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join('')}</select>
            </div>
            <div class="field" style="min-width:220px;flex:1;">
              <label>Target Supplier</label>
              <select class="select" name="target_supplier_id">${suppliers.map((s) => `<option value="${esc(s.id)}">${esc(s.name)} (${esc(s.material_category)})</option>`).join('')}</select>
            </div>
            <div class="field"><label>Severity (%)</label><input class="input" type="number" name="severity_pct" min="5" max="100" value="100" style="width:90px;" /></div>
            <div class="field"><label>Delay (days)</label><input class="input" type="number" name="delay_days" min="0" max="180" value="14" style="width:90px;" /></div>
            <button class="btn btn-primary" type="submit">Run Simulation</button>
          </form>
        </div>

        ${latest ? `
          <div class="card">
            <div class="card-header">
              <div>
                <span class="badge badge-amber">HYPOTHETICAL · ${esc(latest.id)}</span>
                <span class="card-title" style="margin-left:8px;">${esc(latest.title)}</span>
              </div>
              <button class="btn btn-danger btn-sm" onclick="window.LG_APP.promoteSimulation('${esc(latest.id)}')">Promote to Recovery Case</button>
            </div>
            <div class="card-body stack">
              <div class="grid-3">
                <div class="dim-card"><span class="kpi-label">Baseline Fulfillment</span><div class="dim-score" style="color:var(--success);">${latest.impact.before_after.baseline_supply_fulfillment_pct}%</div><div class="dim-formula">Pre-disruption monthly demand (${latest.impact.before_after.total_monthly_demand_qty} units)</div></div>
                <div class="dim-card"><span class="kpi-label">Disrupted Fulfillment</span><div class="dim-score" style="color:var(--critical);">${latest.impact.before_after.disrupted_supply_fulfillment_pct}%</div><div class="dim-formula">Projected shortfall: ${latest.impact.before_after.projected_monthly_shortfall_qty} units/mo</div></div>
                <div class="dim-card"><span class="kpi-label">Post-Backup Potential (Unverified)</span><div class="dim-score" style="color:var(--accent);">${latest.impact.before_after.potential_post_backup_fulfillment_pct}%</div><div class="dim-formula">Using top 2 candidates' stated (unconfirmed) capacity</div></div>
              </div>
              <div class="alert alert-amber text-xs">
                <div><strong>Explicit Assumptions:</strong><ul style="margin:4px 0 0;padding-left:18px;">${(latest.impact.assumptions || []).map((a) => `<li>${esc(a)}</li>`).join('')}</ul></div>
              </div>
              <div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>Material / Component</th><th>Baseline Qty</th><th>Shortfall</th><th>Active Alts</th><th>Residual Unmet</th><th>Top Candidate (Unverified Cap)</th></tr></thead>
                  <tbody>
                    ${(latest.impact.affected_components || []).map((ac) => `<tr>
                      <td><strong>${esc(ac.material_name)}</strong></td>
                      <td class="mono">${ac.baseline_monthly_qty} ${esc(ac.unit)}</td>
                      <td class="mono" style="color:var(--critical);">-${ac.projected_shortfall_qty}</td>
                      <td>${ac.active_alternative_count}</td>
                      <td class="mono">${ac.residual_unmet_after_top2}</td>
                      <td>${ac.top_candidates[0] ? `<strong>${esc(ac.top_candidates[0].name)}</strong> (${ac.top_candidates[0].distance_km} km) <button class="btn btn-outline btn-sm" style="margin-left:6px;" onclick="window.LG_APP.createPassport('${esc(ac.top_candidates[0].supplier_id)}','${esc(ac.material_name)}','${esc(latest.impact.target_supplier.id)}','')">Open Passport</button>` : '<span class="text-muted">None found</span>'}</td>
                    </tr>`).join('')}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        ` : ''}

        <div class="card">
          <div class="card-header"><span class="card-title">Saved Simulation Runs (${sims.length})</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>ID</th><th>Title</th><th>Type</th><th>Disrupted</th><th>Post-Backup</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${sims.length ? sims.map((s) => `<tr>
                  <td class="mono">${esc(s.id)}</td>
                  <td><strong>${esc(s.title)}</strong><div class="text-xs text-muted">${esc(new Date(s.created_at).toLocaleString())}</div></td>
                  <td><span class="badge badge-slate">${esc(s.scenario_type.replace(/_/g, ' '))}</span></td>
                  <td class="mono" style="color:var(--critical);">${s.impact?.before_after?.disrupted_supply_fulfillment_pct ?? '—'}%</td>
                  <td class="mono" style="color:var(--accent);">${s.impact?.before_after?.potential_post_backup_fulfillment_pct ?? '—'}%</td>
                  <td>${s.saved_as_disruption_id ? `<span class="badge badge-green">Case ${esc(s.saved_as_disruption_id)}</span>` : '<span class="badge badge-amber">Hypothetical</span>'}</td>
                  <td>${!s.saved_as_disruption_id ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.promoteSimulation('${esc(s.id)}')">Promote</button>` : `<button class="btn btn-ghost btn-sm" onclick="window.LG_APP.navigate('disruptions')">View Case</button>`}</td>
                </tr>`).join('') : '<tr><td colspan="7" class="empty-state">No simulations saved yet. Run a scenario above to build reproducible before/after impact analyses.</td></tr>'}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* -------- 3. LIFELINE RECOVERY PASSPORT (10-Point Verification Workflow) -------- */
  function recoveryPassports(cache, user) {
    const passports = cache.passports || [];
    const suppliers = cache.suppliers || [];
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('shield-check', 16)} Lifeline Recovery Passports (${passports.length})</span>
            ${user.role !== 'supplier' ? `<button class="btn btn-primary btn-sm" onclick="window.LG_APP.openCreatePassportModal()">${LG_ICONS('plus', 13)} New Recovery Passport</button>` : ''}
          </div>
          <div class="card-body">
            <p class="text-xs text-muted" style="margin:0;">Every candidate replacement supplier is evaluated independently across 10 verification gates — never reduced to a single opaque score. Buyer approval requires documented technical fit, certifications, and confirmed available capacity.</p>
          </div>
        </div>

        ${passports.length ? passports.map((p) => `
          <div class="card">
            <div class="card-header">
              <div>
                <span class="inline-code">${esc(p.id)}</span>
                <strong style="margin-left:8px;">${esc(p.candidate_supplier_name)}</strong>
                <span class="text-xs text-muted"> for ${esc(p.material_name)}${p.failed_supplier_name ? ` (replacing ${esc(p.failed_supplier_name)})` : ''}</span>
              </div>
              <div class="row">
                ${passportStatusBadge(p.overall_status)}
                <button class="btn btn-outline btn-sm" onclick="window.LG_APP.openUpdatePassportModal('${esc(p.id)}')">Update Gates</button>
              </div>
            </div>
            <div class="card-body stack" style="gap:10px;">
              <div class="passport-grid">
                <div class="passport-cell"><label>Technical Specs</label>${passportStatusBadge(p.tech_spec_status)}</div>
                <div class="passport-cell"><label>Quality Req.</label>${passportStatusBadge(p.quality_status)}</div>
                <div class="passport-cell"><label>Certifications</label>${passportStatusBadge(p.certification_status)}</div>
                <div class="passport-cell"><label>Prod. Capacity</label>${passportStatusBadge(p.production_capacity_status)}</div>
                <div class="passport-cell"><label>Avail. Capacity</label>${passportStatusBadge(p.available_capacity_status)}${p.confirmed_capacity != null ? `<div class="text-xs mono" style="margin-top:3px;">${p.confirmed_capacity} ${esc(p.unit)}</div>` : ''}</div>
                <div class="passport-cell"><label>Lead Time</label>${passportStatusBadge(p.lead_time_status)}${p.quoted_lead_time_days != null ? `<div class="text-xs mono" style="margin-top:3px;">${p.quoted_lead_time_days}d</div>` : ''}</div>
                <div class="passport-cell"><label>MOQ</label>${passportStatusBadge(p.moq_status)}${p.moq_value != null ? `<div class="text-xs mono" style="margin-top:3px;">${p.moq_value}</div>` : ''}</div>
                <div class="passport-cell"><label>Commercial</label>${passportStatusBadge(p.commercial_status)}</div>
                <div class="passport-cell"><label>Logistics</label>${passportStatusBadge(p.logistics_status)}</div>
                <div class="passport-cell"><label>Buyer Approval</label>${passportStatusBadge(p.buyer_approval_status)}</div>
              </div>
              ${p.rationale ? `<div class="text-xs text-muted"><strong>Assessment Rationale:</strong> ${esc(p.rationale)}</div>` : ''}
              ${p.commercial_terms ? `<div class="text-xs text-muted"><strong>Commercial Terms:</strong> ${esc(p.commercial_terms)}</div>` : ''}
              <div class="text-xs text-muted">Last history: ${esc((p.approval_history || []).slice(-1)[0]?.action || 'Created')} · Reviewer: ${esc(p.reviewed_by || 'Pending')}</div>
            </div>
          </div>
        `).join('') : `<div class="card"><div class="empty-state">${LG_ICONS('shield-check', 32)}<h4>No Recovery Passports opened yet</h4><p>Open a Recovery Passport from the Disruption Simulator, Supplier Directory, or click <strong>New Recovery Passport</strong> above to begin 10-point replacement verification.</p></div></div>`}
      </div>
    `;
  }

  /* -------- 4. CAPACITY EXCHANGE (Controlled B2B Offers) -------- */
  function capacityExchange(cache, user) {
    const offers = cache.capacityOffers || [];
    return `
      <div class="stack">
        <div class="card">
          <div class="card-header">
            <span class="card-title">${LG_ICONS('layers', 16)} Capacity Exchange — Controlled B2B Availability (${offers.length})</span>
            ${(user.role === 'supplier' || user.role === 'admin') ? `<button class="btn btn-primary btn-sm" onclick="window.LG_APP.openPublishCapacityModal()">${LG_ICONS('plus', 13)} Publish Available Capacity</button>` : ''}
          </div>
          <div class="card-body">
            <div class="alert alert-blue text-xs"><div><strong>Verification Rule:</strong> Self-declared stated capacity is explicitly labeled <span class="badge badge-amber">unverified</span> and is never treated as reserved capacity until formally confirmed by both buyer and supplier.</div></div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Supplier</th><th>Component / Material</th><th>Stated Cap.</th><th>Confirmed Avail.</th><th>MOQ</th><th>Lead</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${offers.length ? offers.map((o) => `<tr>
                  <td><strong>${esc(o.supplier_name)}</strong>${o.is_demo ? ' <span class="badge badge-slate" style="font-size:9px;">DEMO</span>' : ''}<div class="text-xs text-muted">${esc(o.location)}</div></td>
                  <td>${esc(o.component_name)}<div class="text-xs text-muted">${esc(o.notes || '')}</div></td>
                  <td class="mono">${o.stated_capacity ?? '—'} ${esc(o.unit)}</td>
                  <td class="mono">${o.confirmed_available_capacity != null ? `<strong style="color:var(--success);">${o.confirmed_available_capacity} ${esc(o.unit)}</strong>` : '<span class="text-muted">Unconfirmed</span>'}</td>
                  <td class="mono">${o.moq ?? '—'}</td>
                  <td class="mono">${o.lead_time_days != null ? `${o.lead_time_days}d` : '—'}</td>
                  <td>${passportStatusBadge(o.verification_status)}</td>
                  <td>
                    ${user.role !== 'supplier' ? `<button class="btn btn-outline btn-sm" onclick="window.LG_APP.createPassport('${esc(o.supplier_id)}','${esc(o.component_name)}','','')">Open Passport</button>` : ''}
                    ${(user.role === 'admin' || user.entity_id === o.supplier_id) ? `<button class="btn btn-ghost btn-sm" onclick="window.LG_APP.deleteCapacityOffer('${esc(o.id)}')">${LG_ICONS('trash', 13)}</button>` : ''}
                  </td>
                </tr>`).join('') : '<tr><td colspan="8" class="empty-state">No capacity offers published yet.</td></tr>'}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  /* -------- 5. COMMAND CENTER PANEL (Tasks + Strategies inside Disruption) -------- */
  function commandCenterPanel(cc, disruptionId) {
    if (!cc) return '';
    const tasks = cc.tasks || [];
    const strategies = cc.strategies || [];
    const timeline = cc.timeline || [];
    const pct = cc.progress_pct ?? 0;
    const done = tasks.filter((t) => t.status === 'done').length;
    return `
      <div class="stack" style="margin-top:16px;padding-top:16px;border-top:1px solid var(--border-subtle);">
        ${timeline.length ? `
          <div class="card">
            <div class="card-header">
              <span class="card-title">${LG_ICONS('shield-check', 16)} 9-Stage Operational Recovery Timeline</span>
              <span class="badge ${pct >= 100 ? 'badge-green' : pct >= 44 ? 'badge-blue' : 'badge-amber'}">${pct}% Complete</span>
            </div>
            <div class="card-body">
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;">
                ${timeline.map((st) => `
                  <div class="dim-card" style="border-left:4px solid ${st.status === 'completed' ? '#10b981' : st.status === 'in_progress' ? '#3b82f6' : '#334155'};padding:10px 12px;">
                    <div class="row-between">
                      <span class="text-xs mono" style="color:var(--text-muted);">STAGE ${st.stage}/9</span>
                      <span class="badge ${st.status === 'completed' ? 'badge-green' : st.status === 'in_progress' ? 'badge-blue' : 'badge-slate'}" style="font-size:10px;">${esc(st.status.replace('_', ' '))}</span>
                    </div>
                    <div style="font-weight:700;font-size:12.5px;margin:4px 0;">${esc(st.title)}</div>
                    <div class="text-xs text-muted">Owner: ${esc(st.owner || 'TBD')}</div>
                    <div class="text-xs" style="margin-top:3px;">${esc(st.evidence || '')}</div>
                    <div class="text-xs text-muted" style="margin-top:2px;"><em>Next:</em> ${esc(st.next_action || '')}</div>
                  </div>
                `).join('')}
              </div>
            </div>
          </div>
        ` : ''}
        <div class="grid-2">
          <div class="card">
            <div class="card-header">
              <span class="card-title">Recovery Action Checklist (${done}/${tasks.length} complete)</span>
              <button class="btn btn-primary btn-sm" onclick="window.LG_APP.openAddTaskModal('${esc(disruptionId)}')">+ Add Task</button>
            </div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Task</th><th>Priority</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  ${tasks.length ? tasks.map((t) => `<tr>
                    <td><strong>${esc(t.title)}</strong><div class="text-xs text-muted">${esc(t.owner_name || 'Unassigned')}</div></td>
                    <td>${LG_VIEWS.statusBadge(t.priority)}</td>
                    <td>${passportStatusBadge(t.status)}</td>
                    <td>
                      <select class="select" style="padding:3px 6px;font-size:11px;" onchange="window.LG_APP.updateTaskStatus('${esc(t.id)}','${esc(disruptionId)}',this.value)">
                        <option value="todo" ${t.status === 'todo' ? 'selected' : ''}>To Do</option>
                        <option value="in_progress" ${t.status === 'in_progress' ? 'selected' : ''}>In Progress</option>
                        <option value="blocked" ${t.status === 'blocked' ? 'selected' : ''}>Blocked</option>
                        <option value="done" ${t.status === 'done' ? 'selected' : ''}>Done</option>
                      </select>
                    </td>
                  </tr>`).join('') : '<tr><td colspan="4" class="empty-state">No tasks yet. Add an action item to coordinate recovery.</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><span class="card-title">Recovery Strategy Comparison</span></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Strategy</th><th>Assumptions / Constraints</th><th>Est. Time / Cost</th></tr></thead>
                <tbody>
                  ${strategies.map((s) => `<tr>
                    <td><strong>${esc(s.title)}</strong><div class="text-xs text-muted">${esc(s.description)}</div></td>
                    <td class="text-xs"><div><strong>Assume:</strong> ${esc(s.assumptions)}</div><div class="text-muted"><strong>Constraint:</strong> ${esc(s.constraints)}</div></td>
                    <td class="text-xs mono">${s.estimated_time_days ? `${s.estimated_time_days}d` : 'TBD'}<div class="text-muted">${esc(s.estimated_cost_note)}</div></td>
                  </tr>`).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  return { dependencyExplorer, simulator, recoveryPassports, capacityExchange, commandCenterPanel, passportStatusBadge };
})();
