/* LIFELINE GRAPH — Enterprise Geospatial Intelligence Map (v2)
   Features:
   - CartoDB Dark Matter basemap (Palantir / Flexport / Bloomberg command-center style)
   - Live Map Layer Switcher: Dark Intelligence | Satellite (ESRI) | Light (CartoDB Positron) | OpenStreetMap
   - Smooth curved Great-Circle / Geodesic trade route arcs with animated flow
   - Glowing status pins (Company, Active Supplier, Limited, Disrupted Pulse, Recovery Alt)
   - Regional supplier clustering toggle + Haversine radius rings
   - Live Landing Page Interactive World Map (LG_MAP.renderHeroMap)
   - Clean offline dark-ocean SVG coordinate fallback if tiles are unreachable
*/
window.LG_MAP = (function () {
  let instances = {};

  const TILE_LAYERS = {
    dark: {
      label: 'Dark',
      url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
      opts: { attribution: '&copy; OpenStreetMap &copy; CARTO', maxZoom: 19, subdomains: 'abcd' },
    },
    satellite: {
      label: 'Satellite',
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      opts: { attribution: 'Tiles &copy; Esri', maxZoom: 18 },
    },
    light: {
      label: 'Light',
      url: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
      opts: { attribution: '&copy; OpenStreetMap &copy; CARTO', maxZoom: 19, subdomains: 'abcd' },
    },
    osm: {
      label: 'Street',
      url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      opts: { attribution: '&copy; OpenStreetMap contributors', maxZoom: 18 },
    },
  };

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

  // Smooth curved great-circle-inspired Bezier arc so global routes look like real flight/shipping corridors
  function buildArcPoints(lat1, lon1, lat2, lon2, segments = 26) {
    // Handle antimeridian wrap smoothly
    let dLon = lon2 - lon1;
    if (dLon > 180) dLon -= 360;
    if (dLon < -180) dLon += 360;
    const dist = Math.hypot(lat2 - lat1, dLon);
    const lift = Math.min(18, Math.max(0.8, dist * 0.22));
    const midLat = (lat1 + lat2) / 2 + (Math.abs(dLon) > 4 ? lift : lift * 0.55);
    const midLon = lon1 + dLon / 2;
    const pts = [];
    for (let i = 0; i <= segments; i++) {
      const t = i / segments;
      const omt = 1 - t;
      const lat = omt * omt * lat1 + 2 * omt * t * midLat + t * t * lat2;
      const lon = omt * omt * lon1 + 2 * omt * t * midLon + t * t * (lon1 + dLon);
      pts.push([Math.max(-85, Math.min(85, lat)), lon]);
    }
    return pts;
  }

  function destroy(containerId) {
    if (instances[containerId] && instances[containerId].map) {
      try { instances[containerId].map.remove(); } catch {}
    }
    delete instances[containerId];
  }

  function switchLayer(containerId, layerKey) {
    const inst = instances[containerId];
    if (!inst || !inst.map || !TILE_LAYERS[layerKey]) return;
    if (inst.tileLayer) {
      try { inst.map.removeLayer(inst.tileLayer); } catch {}
    }
    const cfg = TILE_LAYERS[layerKey];
    inst.tileLayer = L.tileLayer(cfg.url, cfg.opts).addTo(inst.map);
    inst.tileLayer.bringToBack();
    const el = document.getElementById(containerId);
    if (el) {
      el.querySelectorAll('.lg-map-layer-btn').forEach((b) => {
        b.classList.toggle('active', b.dataset.layer === layerKey);
      });
    }
  }

  function addMapChrome(containerId, stats, defaultLayer = 'dark', minimal = false) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const hud = document.createElement('div');
    hud.className = 'lg-map-hud';
    hud.innerHTML = `
      ${!minimal ? `
        <div class="lg-map-stats">
          <span><strong style="color:#60A5FA;">${stats.companies}</strong> Orgs</span>
          <span><strong style="color:#22D3EE;">${stats.suppliers}</strong> Suppliers</span>
          <span><strong style="color:#34D399;">${stats.corridors}</strong> Corridors</span>
          ${stats.disrupted > 0 ? `<span><strong style="color:#FB7185;">${stats.disrupted}</strong> Disrupted</span>` : ''}
        </div>
      ` : `
        <div class="lg-map-stats">
          <span class="pulse-dot" style="width:7px;height:7px;"></span>
          <span>LIVE GLOBAL CORRIDORS · ${stats.corridors} links</span>
        </div>
      `}
      <div class="lg-map-layers">
        ${Object.entries(TILE_LAYERS).map(([k, v]) => `
          <button type="button" class="lg-map-layer-btn ${k === defaultLayer ? 'active' : ''}" data-layer="${k}"
            onclick="window.LG_MAP.switchLayer('${esc(containerId)}', '${k}')">${v.label}</button>
        `).join('')}
      </div>
    `;
    el.appendChild(hud);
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

    const visibleSuppliers = suppliers.filter((s) => {
      if (focusCompany && radiusKm && !disruptedIds.has(s.id) && !highlightAltIds.has(s.id)) {
        const d = haversineKm(focusCompany.latitude, focusCompany.longitude, s.latitude, s.longitude);
        return d <= radiusKm;
      }
      return true;
    });

    suppliers.forEach((s) => { if (s.operational_status === 'disrupted') disruptedIds.add(s.id); });

    if (typeof window.L !== 'undefined') {
      try {
        renderLeaflet(containerId, el, companies, visibleSuppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores, opts);
        return;
      } catch (err) {
        console.warn('Leaflet render failed, falling back to dark projection map:', err);
      }
    }
    renderFallbackSvgMap(containerId, el, companies, visibleSuppliers, relationships, focusCompany, highlightAltIds, disruptedIds, altScores);
  }

  function renderLeaflet(containerId, el, companies, suppliers, relationships, focusCompany, radiusKm, highlightAltIds, disruptedIds, altScores, opts) {
    el.innerHTML = '';
    el.style.position = 'relative';
    el.style.background = '#060B14';

    const map = L.map(el, {
      scrollWheelZoom: true,
      zoomControl: true,
      worldCopyJump: true,
    }).setView([20.5, 65.0], 3);

    const cfg = TILE_LAYERS[opts.layer || 'dark'];
    const tileLayer = L.tileLayer(cfg.url, cfg.opts).addTo(map);
    const bounds = [];

    if (focusCompany && radiusKm) {
      L.circle([focusCompany.latitude, focusCompany.longitude], {
        radius: radiusKm * 1000,
        color: '#3B82F6',
        weight: 1.5,
        dashArray: '6, 6',
        fillColor: '#3B82F6',
        fillOpacity: 0.09,
      }).addTo(map);
    }

    const compById = Object.fromEntries(companies.map((c) => [c.id, c]));
    const supById = Object.fromEntries(suppliers.map((s) => [s.id, s]));

    let corridorCount = 0;
    if (opts.showLines !== false) {
      relationships.forEach((r) => {
        if (focusCompany && r.company_id !== focusCompany.id) return;
        const c = compById[r.company_id];
        const s = supById[r.supplier_id];
        if (!c || !s) return;
        corridorCount++;
        const isDis = disruptedIds.has(s.id) || r.status === 'disrupted';
        const arc = buildArcPoints(c.latitude, c.longitude, s.latitude, s.longitude);
        if (isDis) {
          L.polyline(arc, { color: '#F43F5E', weight: 7, opacity: 0.18, interactive: false }).addTo(map);
          L.polyline(arc, { color: '#F43F5E', weight: 2.6, opacity: 0.95, dashArray: '7, 6', className: 'lg-flow-arc' })
            .addTo(map)
            .bindTooltip(`DISRUPTED: ${esc(c.name)} ↔ ${esc(s.name)} (${esc(r.material_name)})`, { className: 'lg-dark-tooltip' });
        } else {
          L.polyline(arc, { color: '#22D3EE', weight: 4.5, opacity: 0.07, interactive: false }).addTo(map);
          L.polyline(arc, { color: '#38BDF8', weight: 1.35, opacity: 0.52 })
            .addTo(map)
            .bindTooltip(`${esc(c.name)} ↔ ${esc(s.name)}: ${esc(r.material_name)}`, { className: 'lg-dark-tooltip' });
        }
      });
    }

    // Recovery routes to top alternative candidates (animated emerald great-circle arcs)
    if (focusCompany && highlightAltIds.size > 0) {
      highlightAltIds.forEach((sid) => {
        const s = supById[sid];
        if (!s) return;
        corridorCount++;
        const arc = buildArcPoints(focusCompany.latitude, focusCompany.longitude, s.latitude, s.longitude);
        L.polyline(arc, { color: '#10B981', weight: 8, opacity: 0.2, interactive: false }).addTo(map);
        L.polyline(arc, { color: '#34D399', weight: 2.8, opacity: 0.96, dashArray: '8, 6', className: 'lg-flow-arc' })
          .addTo(map)
          .bindTooltip(`RECOVERY PATH: ${esc(s.name)} (${altScores[sid] ?? ''}% match)`, { className: 'lg-dark-tooltip' });
      });
    }

    // Company markers (Sapphire Diamond/Square pins)
    companies.forEach((c) => {
      if (focusCompany && opts.onlyFocusCompany && c.id !== focusCompany.id) return;
      bounds.push([c.latitude, c.longitude]);
      const icon = L.divIcon({
        className: '',
        html: `<div class="lg-pin lg-pin-company" title="${esc(c.name)}"><span>C</span></div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      const popup = `
        <div class="lg-popup">
          <div class="lg-popup-kicker" style="color:#60A5FA;">ORGANIZATION · SAMPLE</div>
          <div class="lg-popup-title">${esc(c.name)}</div>
          <div class="lg-popup-meta">${esc(c.industry)} · ${esc(c.location)}</div>
          <div class="lg-popup-meta" style="margin-top:5px;">Needs: ${esc((c.required_materials || []).slice(0, 3).join(', '))}</div>
          <div class="lg-popup-actions">
            <button onclick="window.LG_APP.openCompanyDetail('${esc(c.id)}')" class="btn btn-primary btn-sm">Inspect Org</button>
          </div>
        </div>
      `;
      L.marker([c.latitude, c.longitude], { icon }).addTo(map).bindPopup(popup, { className: 'lg-dark-popup' });
    });

    // Optional regional clustering
    const clusteredIds = new Set();
    if (opts.cluster && !focusCompany) {
      const buckets = {};
      suppliers.forEach((s) => {
        const key = `${Math.round(s.latitude / 3.2) * 3.2}_${Math.round(s.longitude / 3.2) * 3.2}`;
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
          html: `<div class="lg-pin-cluster ${hasDis ? 'disrupted' : ''}">${group.length}</div>`,
          iconSize: [34, 34],
          iconAnchor: [17, 17],
        });
        const popup = `<div class="lg-popup">
          <div class="lg-popup-kicker" style="color:#22D3EE;">SUPPLIER CLUSTER (${group.length})</div>
          <div style="max-height:170px;overflow-y:auto;margin-top:5px;">
            ${group.map((g) => `<div style="font-size:11.5px;padding:4px 0;border-bottom:1px solid rgba(148,163,184,0.12);"><strong>${esc(g.name)}</strong><br/><span style="color:#94A3B8;font-size:10.5px;">${esc(g.material_category)} · ${esc(g.location)}</span></div>`).join('')}
          </div>
        </div>`;
        L.marker([avgLat, avgLon], { icon }).addTo(map).bindPopup(popup, { className: 'lg-dark-popup' });
        group.forEach((g) => clusteredIds.add(g.id));
      });
    }

    // Supplier markers
    suppliers.forEach((s) => {
      if (clusteredIds.has(s.id)) return;
      bounds.push([s.latitude, s.longitude]);
      const isDis = disruptedIds.has(s.id);
      const isAlt = highlightAltIds.has(s.id);
      const pinCls = isDis ? 'lg-pin-disrupted' : isAlt ? 'lg-pin-alt' : `lg-pin-${s.operational_status || 'active'}`;
      const sym = isDis ? '!' : isAlt ? 'A' : '';
      const size = isDis || isAlt ? 26 : 14;
      const icon = L.divIcon({
        className: '',
        html: `<div class="lg-pin ${pinCls}" title="${esc(s.name)}">${sym}</div>`,
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
      });
      const dist = focusCompany ? haversineKm(focusCompany.latitude, focusCompany.longitude, s.latitude, s.longitude) : null;
      const popup = `
        <div class="lg-popup">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="lg-popup-kicker" style="color:${isDis ? '#FB7185' : isAlt ? '#34D399' : '#22D3EE'};">
              ${isDis ? 'DISRUPTED SUPPLIER' : isAlt ? 'RECOVERY CANDIDATE' : `SUPPLIER · ${esc((s.operational_status || 'active').toUpperCase())}`}
            </span>
            ${altScores[s.id] ? `<span class="badge badge-green" style="font-size:10px;">${altScores[s.id]}%</span>` : ''}
          </div>
          <div class="lg-popup-title">${esc(s.name)}</div>
          <div class="lg-popup-meta">${esc(s.material_category)} · ${esc(s.location)}</div>
          ${dist !== null ? `<div style="font-size:11.5px;color:#60A5FA;font-weight:600;margin-top:4px;">${dist.toLocaleString()} km from ${esc(focusCompany.name)}</div>` : ''}
          <div class="lg-popup-meta" style="margin-top:4px;">
            Stated Cap: ${s.monthly_supply_capacity ?? 'Unavailable'} ${esc(s.capacity_unit || '')} · Lead: ${s.lead_time_days ?? 'N/A'}d
          </div>
          <div class="lg-popup-actions">
            <button onclick="window.LG_APP.openSupplierDetail('${esc(s.id)}')" class="btn btn-outline btn-sm">Profile & Evidence</button>
            ${isAlt ? `<button onclick="window.LG_APP.openEnquiryModal('${esc(s.id)}', '${esc(opts.materialName || '')}', '${esc(opts.disruptionId || '')}', ${altScores[s.id] || 0})" class="btn btn-success btn-sm">Enquire</button>` : ''}
          </div>
        </div>
      `;
      L.marker([s.latitude, s.longitude], { icon }).addTo(map).bindPopup(popup, { className: 'lg-dark-popup' });
    });

    if (bounds.length > 0 && !opts.keepGlobal) {
      map.fitBounds(bounds, { padding: [46, 46], maxZoom: focusCompany ? 6 : 5 });
    }
    instances[containerId] = { map, tileLayer };
    addMapChrome(containerId, {
      companies: companies.length,
      suppliers: suppliers.length,
      corridors: corridorCount,
      disrupted: disruptedIds.size,
    }, opts.layer || 'dark', false);
    setTimeout(() => map.invalidateSize(), 150);
  }

  /* Live Interactive Global Map for the Landing Page Hero (uses public demo coordinates only) */
  function renderHeroMap(containerId, preview) {
    destroy(containerId);
    const el = document.getElementById(containerId);
    if (!el) return;

    const companies = (preview && preview.companies) || [];
    const suppliers = (preview && preview.suppliers) || [];
    const links = (preview && preview.links) || [];

    if (typeof window.L === 'undefined' || (!companies.length && !suppliers.length)) {
      renderFallbackSvgMap(containerId, el, companies, suppliers, links, null, new Set(), new Set(), {});
      return;
    }

    el.innerHTML = '';
    el.style.position = 'relative';
    el.style.background = '#060B14';

    const map = L.map(el, {
      scrollWheelZoom: false,
      zoomControl: false,
      attributionControl: false,
      worldCopyJump: true,
    }).setView([24, 62], 2);

    const tileLayer = L.tileLayer(TILE_LAYERS.dark.url, TILE_LAYERS.dark.opts).addTo(map);
    const compById = Object.fromEntries(companies.map((c) => [c.id, c]));
    const supById = Object.fromEntries(suppliers.map((s) => [s.id, s]));

    // Draw crisp glowing global supply arcs (prioritize cross-regional corridors for visual clarity)
    const drawn = links.slice(0, 85);
    drawn.forEach((r, idx) => {
      const c = compById[r.company_id];
      const s = supById[r.supplier_id];
      if (!c || !s) return;
      const isDis = s.operational_status === 'disrupted' || r.status === 'disrupted';
      const isFeatured = idx % 7 === 0;
      const arc = buildArcPoints(c.latitude, c.longitude, s.latitude, s.longitude, 22);
      L.polyline(arc, {
        color: isDis ? '#F43F5E' : isFeatured ? '#34D399' : '#38BDF8',
        weight: isDis ? 2.6 : isFeatured ? 1.8 : 1.0,
        opacity: isDis ? 0.92 : isFeatured ? 0.72 : 0.3,
        dashArray: (isDis || isFeatured) ? '6, 5' : null,
        className: (isDis || isFeatured) ? 'lg-flow-arc' : '',
      }).addTo(map).bindTooltip(`${esc(c.name)} ↔ ${esc(s.name)} (${esc(r.material_name)})`, { className: 'lg-dark-tooltip' });
    });

    // Plot all real demo organizations & suppliers
    const bounds = [];
    companies.forEach((c) => {
      bounds.push([c.latitude, c.longitude]);
      L.circleMarker([c.latitude, c.longitude], {
        radius: 5,
        fillColor: '#3B82F6',
        color: '#DBEAFE',
        weight: 1.5,
        fillOpacity: 0.95,
      }).addTo(map).bindTooltip(`<strong>${esc(c.name)}</strong><br/>Org · ${esc(c.location)}`, { className: 'lg-dark-tooltip' });
    });

    suppliers.forEach((s) => {
      bounds.push([s.latitude, s.longitude]);
      const isDis = s.operational_status === 'disrupted';
      const isLim = s.operational_status === 'limited';
      L.circleMarker([s.latitude, s.longitude], {
        radius: isDis ? 7 : 3.8,
        fillColor: isDis ? '#F43F5E' : isLim ? '#F59E0B' : '#22D3EE',
        color: isDis ? '#FECDD3' : '#060B14',
        weight: isDis ? 2 : 1,
        fillOpacity: 0.92,
      }).addTo(map).bindTooltip(`<strong>${esc(s.name)}</strong><br/>${esc(s.material_category)} · ${esc(s.location)}`, { className: 'lg-dark-tooltip' });
    });

    if (bounds.length > 0) {
      map.fitBounds(bounds, { padding: [26, 26], maxZoom: 3 });
    }
    instances[containerId] = { map, tileLayer };
    addMapChrome(containerId, {
      companies: companies.length,
      suppliers: suppliers.length,
      corridors: links.length,
      disrupted: suppliers.filter((s) => s.operational_status === 'disrupted').length,
    }, 'dark', true);
    setTimeout(() => map.invalidateSize(), 200);
  }

  /* Dark-Ocean Offline SVG Fallback Map (if CDN tiles fail or offline) */
  function renderFallbackSvgMap(containerId, el, companies, suppliers, relationships, focusCompany, highlightAltIds, disruptedIds, altScores) {
    const W = 960, H = 480;
    const proj = (lat, lon) => [((lon + 180) / 360) * W, ((90 - lat) / 180) * H];
    const compById = Object.fromEntries(companies.map((c) => [c.id, c]));
    const supById = Object.fromEntries(suppliers.map((s) => [s.id, s]));

    const lines = relationships.slice(0, 90).map((r) => {
      const c = compById[r.company_id], s = supById[r.supplier_id];
      if (!c || !s) return '';
      const [x1, y1] = proj(c.latitude, c.longitude);
      const [x2, y2] = proj(s.latitude, s.longitude);
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - Math.min(48, Math.hypot(x2 - x1, y2 - y1) * 0.25);
      const isDis = disruptedIds.has(s.id);
      return `<path d="M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}" fill="none" stroke="${isDis ? '#F43F5E' : '#38BDF8'}" stroke-width="${isDis ? 2.2 : 1}" opacity="${isDis ? 0.9 : 0.35}" stroke-dasharray="${isDis ? '6,4' : ''}"/>`;
    }).join('');

    const nodes = [
      ...companies.map((c) => {
        const [x, y] = proj(c.latitude, c.longitude);
        return `<rect x="${x - 3.5}" y="${y - 3.5}" width="7" height="7" rx="1.5" fill="#3B82F6" stroke="#DBEAFE" stroke-width="0.9"><title>${esc(c.name)} — ${esc(c.location)}</title></rect>`;
      }),
      ...suppliers.map((s) => {
        const [x, y] = proj(s.latitude, s.longitude);
        const fill = disruptedIds.has(s.id) ? '#F43F5E' : highlightAltIds.has(s.id) ? '#10B981' : '#22D3EE';
        return `<circle cx="${x}" cy="${y}" r="${disruptedIds.has(s.id) ? 5.5 : 3}" fill="${fill}" opacity="0.95"><title>${esc(s.name)} — ${esc(s.location)}</title></circle>`;
      }),
    ].join('');

    el.innerHTML = `
      <div style="width:100%;height:100%;background:radial-gradient(circle at 55% 35%, #10203a, #060B14);position:relative;">
        <div style="position:absolute;top:10px;left:12px;background:rgba(13,21,36,0.9);padding:4px 10px;border-radius:6px;font-size:10.5px;font-weight:600;color:#93C5FD;border:1px solid rgba(148,163,184,0.2);">
          Offline Global Projection (live dark-mode map tiles load when online)
        </div>
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;">
          <defs><pattern id="lgGraticule" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(148,163,184,0.1)" stroke-width="0.6"/></pattern></defs>
          <rect width="${W}" height="${H}" fill="url(#lgGraticule)"/>
          ${lines}${nodes}
        </svg>
      </div>
    `;
  }

  return { render, renderHeroMap, switchLayer, destroy, haversineKm };
})();
