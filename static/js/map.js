/* Interactive Geographical Map (Leaflet + OpenStreetMap with Automatic SVG Fallback) */
window.LG_MAP = (function () {
  let instances = {};

  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function haversineKm(lat1, lon1, lat2, lon2) {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLon / 2) ** 2;
    return Math.round(2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)) * 10) / 10;
  }

  function destroy(containerId) {
    if (instances[containerId] && instances[containerId].map) {
      try { instances[containerId].map.remove(); } catch {}
    }
    delete instances[containerId];
  }

  function render(containerId, data, opts = {}) {
    destroy(containerId);
    const el = document.getElementById(containerId);
    if (!el) return;

    const focusCompany = opts.focusCompany || null;
    const radiusKm = opts.radiusKm ? Number(opts.radiusKm) : null;
    const highlightAltIds = new Set(opts.alternativeIds || []);
    const disruptedIds = new Set(opts.disruptedSupplierIds || []);
    const altScores = opts.alternativeScores || {};
    const companies = data.companies || [];
    const suppliers = data.suppliers || [];
    const relationships = data.relationships || [];

    // Filter suppliers by radius if focus company and radius specified
    const visibleSuppliers = suppliers.filter((s) => {
      if (focusCompany && radiusKm && !disruptedIds.has(s.id) && !highlightAltIds.has(s.id)) {
        const d = haversineKm(focusCompany.latitude, focusCompany.longitude, s.latitude, s.longitude);
        return d <= radiusKm;
      }
      return true;
    });

    // Mark disrupted from supplier status too
    suppliers.forEach((s) => { if (s.operational_status === 'disrupted') disruptedIds.add(s.id); });

    if (typeof window.L !== 'undefined') {
      try {
        renderLeaflet(containerId, el, companies, visibleSuppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores, opts);
        return;
      } catch (err) {
        console.warn('Leaflet render failed, falling back to built-in geo map:', err);
      }
    }
    renderFallbackSvgMap(containerId, el, companies, visibleSuppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores, opts);
  }

  function renderLeaflet(containerId, el, companies, suppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores, opts) {
    el.innerHTML = '';
    const map = L.map(el, { scrollWheelZoom: true, zoomControl: true }).setView([20.5, 76.5], 5);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 18,
    }).addTo(map);

    const bounds = [];

    if (focusCompany && radiusKm) {
      L.circle([focusCompany.latitude, focusCompany.longitude], {
        radius: radiusKm * 1000,
        color: '#2563eb',
        weight: 2,
        dashArray: '6, 6',
        fillColor: '#3b82f6',
        fillOpacity: 0.08,
      }).addTo(map);
    }

    const compById = Object.fromEntries(companies.map((c) => [c.id, c]));
    const supById = Object.fromEntries(suppliers.map((s) => [s.id, s]));

    // Draw relationship lines
    if (opts.showLines !== false) {
      relationships.forEach((r) => {
        if (focusCompany && r.company_id !== focusCompany.id) return;
        const c = compById[r.company_id];
        const s = supById[r.supplier_id];
        if (!c || !s) return;
        const isDis = disruptedIds.has(s.id) || r.status === 'disrupted';
        L.polyline([[c.latitude, c.longitude], [s.latitude, s.longitude]], {
          color: isDis ? '#ef4444' : '#64748b',
          weight: isDis ? 3 : 1.6,
          opacity: isDis ? 0.9 : 0.45,
          dashArray: isDis ? '6, 6' : null,
        }).addTo(map).bindTooltip(`${c.name} ↔ ${s.name}: ${r.material_name}`);
      });
    }

    // Draw recovery route lines to recommended alternatives
    if (focusCompany && highlightAltIds.size > 0) {
      highlightAltIds.forEach((sid) => {
        const s = supById[sid];
        if (!s) return;
        L.polyline([[focusCompany.latitude, focusCompany.longitude], [s.latitude, s.longitude]], {
          color: '#10b981',
          weight: 3,
          dashArray: '8, 6',
          opacity: 0.92,
        }).addTo(map).bindTooltip(`Recovery option: ${s.name} (${altScores[sid] ?? ''}% match)`);
      });
    }

    // Company markers
    companies.forEach((c) => {
      if (focusCompany && opts.onlyFocusCompany && c.id !== focusCompany.id) return;
      bounds.push([c.latitude, c.longitude]);
      const icon = L.divIcon({
        className: '',
        html: `<div class="lg-marker company" title="${esc(c.name)}">C</div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      });
      const popup = `
        <div style="min-width:220px;font-family:Inter,sans-serif;">
          <div style="font-size:10px;font-weight:700;color:#2563eb;text-transform:uppercase;">Company · Sample Data</div>
          <div style="font-size:14px;font-weight:700;color:#0f172a;margin:2px 0;">${esc(c.name)}</div>
          <div style="font-size:12px;color:#475569;">${esc(c.industry)} · ${esc(c.location)}</div>
          <div style="font-size:11.5px;color:#64748b;margin-top:6px;">Needs: ${esc((c.required_materials || []).slice(0, 3).join(', '))}</div>
          <div style="margin-top:10px;">
            <button onclick="window.LG_APP.openCompanyDetail('${c.id}')" style="background:#1e3a8a;color:#fff;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11.5px;font-weight:600;">Inspect Company</button>
          </div>
        </div>
      `;
      L.marker([c.latitude, c.longitude], { icon }).addTo(map).bindPopup(popup);
    });

    // Group nearby suppliers into lightweight regional clusters if opts.cluster is enabled
    const clusteredIds = new Set();
    if (opts.cluster && !focusCompany) {
      const buckets = {};
      suppliers.forEach((s) => {
        const key = `${Math.round(s.latitude / 2.2) * 2.2}_${Math.round(s.longitude / 2.2) * 2.2}`;
        if (!buckets[key]) buckets[key] = [];
        buckets[key].push(s);
      });
      Object.values(buckets).forEach((group) => {
        if (group.length <= 1) return;
        const avgLat = group.reduce((a, g) => a + g.latitude, 0) / group.length;
        const avgLon = group.reduce((a, g) => a + g.longitude, 0) / group.length;
        bounds.push([avgLat, avgLon]);
        const hasDis = group.some((g) => disruptedIds.has(g.id));
        const icon = L.divIcon({
          className: '',
          html: `<div class="lg-marker ${hasDis ? 'supplier-disrupted' : 'supplier-alt'}" style="width:36px;height:36px;font-size:12px;" title="${group.length} suppliers in cluster">${group.length}</div>`,
          iconSize: [36, 36],
          iconAnchor: [18, 18],
        });
        const popup = `<div style="min-width:220px;font-family:Inter,sans-serif;">
          <div style="font-size:10px;font-weight:700;color:#2563eb;text-transform:uppercase;">Supplier Cluster (${group.length})</div>
          ${group.map((g) => `<div style="font-size:12px;padding:3px 0;border-bottom:1px solid #f1f5f9;"><strong>${esc(g.name)}</strong><br/><span style="color:#64748b;font-size:11px;">${esc(g.material_category)} · ${esc(g.location)}</span></div>`).join('')}
        </div>`;
        L.marker([avgLat, avgLon], { icon }).addTo(map).bindPopup(popup);
        group.forEach((g) => clusteredIds.add(g.id));
      });
    }

    // Supplier markers
    suppliers.forEach((s) => {
      if (clusteredIds.has(s.id)) return;
      bounds.push([s.latitude, s.longitude]);
      const isDis = disruptedIds.has(s.id);
      const isAlt = highlightAltIds.has(s.id);
      const cls = isDis ? 'supplier-disrupted' : isAlt ? 'supplier-alt' : `supplier-${s.operational_status || 'active'}`;
      const sym = isDis ? '!' : isAlt ? 'A' : 'S';
      const icon = L.divIcon({
        className: '',
        html: `<div class="lg-marker ${cls}" title="${esc(s.name)}">${sym}</div>`,
        iconSize: isAlt ? [32, 32] : [28, 28],
        iconAnchor: isAlt ? [16, 16] : [14, 14],
      });
      const dist = focusCompany ? haversineKm(focusCompany.latitude, focusCompany.longitude, s.latitude, s.longitude) : null;
      const popup = `
        <div style="min-width:240px;font-family:Inter,sans-serif;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:10px;font-weight:700;color:${isDis ? '#dc2626' : isAlt ? '#2563eb' : '#059669'};text-transform:uppercase;">
              ${isDis ? 'Disrupted Supplier' : isAlt ? 'Recommended Alternative' : `Supplier · ${s.operational_status}`}
            </span>
            ${altScores[s.id] ? `<span style="font-size:11px;font-weight:800;color:#047857;background:#d1fae5;padding:1px 6px;border-radius:99px;">${altScores[s.id]}%</span>` : ''}
          </div>
          <div style="font-size:14px;font-weight:700;color:#0f172a;margin:3px 0;">${esc(s.name)}</div>
          <div style="font-size:12px;color:#475569;">${esc(s.material_category)} · ${esc(s.location)}</div>
          ${dist !== null ? `<div style="font-size:12px;color:#1d4ed8;font-weight:600;margin-top:4px;">${dist.toLocaleString()} km from ${esc(focusCompany.name)}</div>` : ''}
          <div style="font-size:11.5px;color:#64748b;margin-top:4px;">
            Capacity: ${s.monthly_supply_capacity ?? 'Unavailable'} ${esc(s.capacity_unit || '')} · Lead: ${s.lead_time_days ?? 'Unavailable'} days
          </div>
          <div style="margin-top:10px;display:flex;gap:6px;">
            <button onclick="window.LG_APP.openSupplierDetail('${s.id}')" style="background:#0f172a;color:#fff;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11.5px;font-weight:600;">View Profile</button>
            ${isAlt ? `<button onclick="window.LG_APP.openEnquiryModal('${s.id}', '${esc(opts.materialName || '')}', '${esc(opts.disruptionId || '')}', ${altScores[s.id] || 0})" style="background:#059669;color:#fff;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11.5px;font-weight:600;">Send Enquiry</button>` : ''}
          </div>
        </div>
      `;
      L.marker([s.latitude, s.longitude], { icon }).addTo(map).bindPopup(popup);
    });

    if (bounds.length > 0 && !opts.keepGlobal) {
      map.fitBounds(bounds, { padding: [46, 46], maxZoom: focusCompany ? 7 : 6 });
    }
    setTimeout(() => map.invalidateSize(), 120);
    instances[containerId] = { map };
  }

  /* Built-in offline coordinate projection map so map works 100% even without internet/tiles */
  function renderFallbackSvgMap(containerId, el, companies, suppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores) {
    const W = 900, H = 480;
    const allPts = [...companies, ...suppliers];
    let minLon = Math.min(...allPts.map((p) => p.longitude), 65) - 6;
    let maxLon = Math.max(...allPts.map((p) => p.longitude), 88) + 6;
    let minLat = Math.min(...allPts.map((p) => p.latitude), 8) - 5;
    let maxLat = Math.max(...allPts.map((p) => p.latitude), 28) + 5;
    const proj = (lat, lon) => [
      ((lon - minLon) / Math.max(1, maxLon - minLon)) * (W - 60) + 30,
      H - (((lat - minLat) / Math.max(1, maxLat - minLat)) * (H - 60) + 30),
    ];

    const compById = Object.fromEntries(companies.map((c) => [c.id, c]));
    const supById = Object.fromEntries(suppliers.map((s) => [s.id, s]));

    const lines = relationships.map((r) => {
      const c = compById[r.company_id], s = supById[r.supplier_id];
      if (!c || !s) return '';
      const [x1, y1] = proj(c.latitude, c.longitude);
      const [x2, y2] = proj(s.latitude, s.longitude);
      const isDis = disruptedIds.has(s.id);
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${isDis ? '#ef4444' : '#94a3b8'}" stroke-width="${isDis ? 2.5 : 1.2}" stroke-dasharray="${isDis ? '6,5' : ''}" opacity="${isDis ? 0.9 : 0.45}"/>`;
    }).join('');

    const altLines = focusCompany ? [...highlightAltIds].map((sid) => {
      const s = supById[sid];
      if (!s) return '';
      const [x1, y1] = proj(focusCompany.latitude, focusCompany.longitude);
      const [x2, y2] = proj(s.latitude, s.longitude);
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#10b981" stroke-width="2.6" stroke-dasharray="7,5"/>`;
    }).join('') : '';

    const nodes = [
      ...companies.map((c) => {
        const [x, y] = proj(c.latitude, c.longitude);
        return `<g style="cursor:pointer" onclick="window.LG_APP.openCompanyDetail('${c.id}')">
          <rect x="${x - 8}" y="${y - 8}" width="16" height="16" rx="4" fill="#1e3a8a" stroke="#fff" stroke-width="2"/>
          <text x="${x}" y="${y - 12}" text-anchor="middle" font-size="10" font-weight="700" fill="#0f172a">${esc(c.name.split(' ')[0])}</text>
        </g>`;
      }),
      ...suppliers.map((s) => {
        const [x, y] = proj(s.latitude, s.longitude);
        const isDis = disruptedIds.has(s.id);
        const isAlt = highlightAltIds.has(s.id);
        const fill = isDis ? '#ef4444' : isAlt ? '#2563eb' : s.operational_status === 'limited' ? '#f59e0b' : s.operational_status === 'inactive' ? '#64748b' : '#10b981';
        return `<g style="cursor:pointer" onclick="window.LG_APP.openSupplierDetail('${s.id}')">
          <circle cx="${x}" cy="${y}" r="${isAlt || isDis ? 10 : 7}" fill="${fill}" stroke="#fff" stroke-width="2"/>
          <title>${esc(s.name)} — ${esc(s.location)} ${altScores[s.id] ? `(${altScores[s.id]}% match)` : ''}</title>
          <text x="${x}" y="${y + 19}" text-anchor="middle" font-size="9.5" fill="#334155">${esc(s.name.split(' ')[0])}</text>
        </g>`;
      }),
    ].join('');

    el.innerHTML = `
      <div style="width:100%;height:100%;background:linear-gradient(180deg,#e0f2fe,#f1f5f9);position:relative;">
        <div style="position:absolute;top:10px;left:12px;background:rgba(255,255,255,0.92);padding:5px 10px;border-radius:8px;font-size:11px;font-weight:600;color:#1e3a8a;border:1px solid #bfdbfe;">
          Offline Coordinate Projection Map (connect to internet for live OpenStreetMap tiles)
        </div>
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;">
          <defs><pattern id="gridp" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="#cbd5e1" stroke-width="0.6" opacity="0.5"/></pattern></defs>
          <rect width="${W}" height="${H}" fill="url(#gridp)"/>
          ${lines}${altLines}${nodes}
        </svg>
      </div>
    `;
  }

  return { render, destroy, haversineKm };
})();
