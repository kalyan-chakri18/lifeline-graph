/* Alternative Supplier Matching Cards, Side-by-Side Comparison & Enquiry UI */
window.LG_MATCHING = (function () {
  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function scoreClass(score, opStatus) {
    if (opStatus === 'inactive' || opStatus === 'disrupted') return 'score-low';
    if (score >= 80) return 'score-high';
    if (score >= 65) return 'score-med';
    if (score >= 48) return 'score-warn';
    return 'score-low';
  }

  function renderCards(matches, opts = {}) {
    if (!matches || !matches.length) {
      return `<div class="empty-state">${LG_ICONS('search', 32)}<h4>No matching alternative suppliers found</h4><p>Try expanding the maximum distance radius or relaxing certification filters.</p></div>`;
    }
    const compareSet = new Set(opts.compareIds || []);
    const material = opts.materialName || '';
    const disId = opts.disruptionId || '';
    const reqQty = opts.requiredQty || 100;

    return `<div class="match-grid">` + matches.map((m, idx) => {
      const s = m.supplier;
      const isInactive = s.operational_status === 'inactive' || s.operational_status === 'disrupted';
      const sc = scoreClass(m.match_score, s.operational_status);
      const checked = compareSet.has(s.id) ? 'checked' : '';
      const valOrNA = (v, suffix = '') => (v === null || v === undefined || v === '') ? `<span class="text-muted" style="font-style:italic;">Unavailable</span>` : `<strong>${esc(v)}${esc(suffix)}</strong>`;
      return `
        <div class="match-card ${idx === 0 && !isInactive ? 'top-rank' : ''} ${isInactive ? 'inactive-card' : ''}">
          <div class="rank-ribbon ${sc}">
            ${m.match_score.toFixed(0)}<small>Match</small>
          </div>
          <div style="padding-right:68px;">
            <div class="row" style="gap:6px;margin-bottom:5px;">
              <span class="badge ${idx === 0 && !isInactive ? 'badge-green' : isInactive ? 'badge-red' : 'badge-blue'}">#${idx + 1} · ${esc(m.suitability)}</span>
              ${s.verification_status === 'verified' ? `<span class="badge badge-slate">${LG_ICONS('shield-check', 11)} Verified</span>` : `<span class="badge badge-amber">Pending Audit</span>`}
            </div>
            <h3 style="font-size:16px;color:#0f172a;">${esc(s.name)}</h3>
            <div class="text-xs text-muted">${LG_ICONS('map-pin', 12)} ${esc(s.location)} · <strong style="color:#1d4ed8;">${Number(m.distance_km).toLocaleString()} km away</strong></div>
          </div>

          <div class="row" style="gap:6px;">
            ${(s.products || []).slice(0, 3).map((p) => `<span class="badge badge-slate" style="font-size:10.5px;">${esc(p)}</span>`).join('')}
          </div>

          <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:9px;padding:10px;font-size:12px;">
            <div><span class="text-muted">Spare Capacity</span><br/>${valOrNA(s.monthly_supply_capacity, ` ${s.capacity_unit || ''}`)}</div>
            <div><span class="text-muted">Inventory</span><br/>${valOrNA(s.available_inventory, ` ${(s.capacity_unit || '').replace('/mo', '')}`)}</div>
            <div><span class="text-muted">Lead Time</span><br/>${valOrNA(s.lead_time_days, ' days')}</div>
            <div><span class="text-muted">Reliability</span><br/>${valOrNA(s.reliability_score, '%')}</div>
          </div>

          <div class="text-xs">
            <div class="font-semibold" style="color:#065f46;margin-bottom:4px;">Why recommended:</div>
            <ul style="margin:0;padding-left:16px;color:#334155;display:flex;flex-direction:column;gap:2px;">
              ${(m.reasons || []).map((r) => `<li>${esc(r)}</li>`).join('') || '<li>Partial capability match</li>'}
            </ul>
            ${(m.warnings || []).length ? `
              <div style="margin-top:6px;color:#b45309;font-weight:600;">
                ${m.warnings.map((w) => `<div>⚠ ${esc(w)}</div>`).join('')}
              </div>` : ''}
            ${(m.unavailable_fields || []).length ? `
              <div class="text-muted" style="margin-top:5px;">Missing data (not estimated): <em>${esc(m.unavailable_fields.join(', '))}</em></div>` : ''}
          </div>

          <div class="row-between" style="margin-top:auto;padding-top:10px;border-top:1px solid #f1f5f9;">
            <label class="row text-xs font-semibold" style="gap:6px;cursor:pointer;color:#334155;">
              <input type="checkbox" ${checked} onchange="window.LG_APP.toggleCompare('${s.id}')" /> Compare
            </label>
            <div class="row" style="gap:6px;">
              <button class="btn btn-outline btn-sm" onclick="window.LG_APP.openSupplierDetail('${s.id}')">Details</button>
              <button class="btn ${isInactive ? 'btn-outline' : 'btn-success'} btn-sm" ${isInactive ? 'disabled' : ''}
                onclick="window.LG_APP.openEnquiryModal('${s.id}', '${esc(material)}', '${esc(disId)}', ${m.match_score}, ${reqQty})">
                ${LG_ICONS('send', 13)} Request Supply
              </button>
            </div>
          </div>
        </div>
      `;
    }).join('') + `</div>`;
  }

  function renderComparisonTable(items) {
    if (!items || !items.length) return '<p class="text-muted">Select suppliers to compare.</p>';
    const val = (v, suffix = '') => (v === null || v === undefined || v === '') ? '<em class="text-muted">Unavailable</em>' : `${esc(v)}${esc(suffix)}`;
    const rows = [
      ['Overall Match Score', (m) => `<span class="badge ${m.match_score >= 80 ? 'badge-green' : m.match_score >= 60 ? 'badge-blue' : 'badge-amber'}" style="font-size:13px;">${m.match_score}%</span>`],
      ['Suitability Tier', (m) => `<strong>${esc(m.suitability)}</strong>`],
      ['Operational Status', (m) => `<span class="badge ${m.supplier.operational_status === 'active' ? 'badge-green' : m.supplier.operational_status === 'limited' ? 'badge-amber' : 'badge-red'}">${esc(m.supplier.operational_status)}</span>`],
      ['Location', (m) => esc(m.supplier.location)],
      ['Distance', (m) => `<strong>${Number(m.distance_km).toLocaleString()} km</strong>`],
      ['Monthly Spare Capacity', (m) => val(m.supplier.monthly_supply_capacity, ` ${m.supplier.capacity_unit || ''}`)],
      ['Capacity Coverage', (m) => m.capacity_coverage_pct !== null ? `${m.capacity_coverage_pct}%` : '<em class="text-muted">Unavailable</em>'],
      ['Available Inventory', (m) => val(m.supplier.available_inventory, ` ${(m.supplier.capacity_unit || '').replace('/mo', '')}`)],
      ['Delivery Lead Time', (m) => val(m.supplier.lead_time_days, ' days')],
      ['Historical Reliability', (m) => val(m.supplier.reliability_score, '%')],
      ['Certifications', (m) => (m.supplier.certifications || []).length ? (m.supplier.certifications || []).map((c) => `<span class="badge badge-slate">${esc(c)}</span>`).join(' ') : '<em class="text-muted">Unavailable</em>'],
      ['Specifications', (m) => Object.entries(m.supplier.specifications || {}).map(([k, v]) => `<div class="text-xs"><strong>${esc(k)}:</strong> ${esc(v)}</div>`).join('') || '<em class="text-muted">Unavailable</em>'],
      ['Data Completeness', (m) => `${m.data_completeness_pct}%`],
    ];
    return `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Attribute</th>
              ${items.map((m) => `<th>${esc(m.name)}</th>`).join('')}
            </tr>
          </thead>
          <tbody>
            ${rows.map(([label, fn]) => `<tr><td class="font-semibold" style="background:#f8fafc;">${label}</td>${items.map((m) => `<td>${fn(m)}</td>`).join('')}</tr>`).join('')}
          </tbody>
        </table>
      </div>
    `;
  }

  return { renderCards, renderComparisonTable };
})();
