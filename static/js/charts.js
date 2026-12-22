/* Crisp Zero-Dependency Interactive SVG Charts for LIFELINE GRAPH */
window.LG_CHARTS = (function () {
  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function donut(segments, centerValue, centerLabel, size = 188) {
    const total = Math.max(1, segments.reduce((a, s) => a + s.value, 0));
    const r = 68;
    const cx = size / 2;
    const cy = size / 2;
    const circ = 2 * Math.PI * r;
    let offset = 0;

    const arcs = segments.map((seg) => {
      const len = (seg.value / total) * circ;
      const el = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${seg.color}" stroke-width="20"
        stroke-dasharray="${len} ${circ - len}" stroke-dashoffset="${-offset}" transform="rotate(-90 ${cx} ${cy})">
        <title>${esc(seg.label)}: ${seg.value} (${Math.round((seg.value / total) * 100)}%)</title></circle>`;
      offset += len;
      return el;
    }).join('');

    const legend = segments.map((seg) => `
      <div class="row" style="justify-content:space-between;padding:4px 0;font-size:12.5px;">
        <span class="row" style="gap:7px;">
          <span style="width:10px;height:10px;border-radius:3px;background:${seg.color};display:inline-block;"></span>
          <span>${esc(seg.label)}</span>
        </span>
        <strong>${seg.value} <span class="text-muted" style="font-weight:500;">(${Math.round((seg.value / total) * 100)}%)</span></strong>
      </div>
    `).join('');

    return `
      <div style="display:flex;align-items:center;gap:22px;flex-wrap:wrap;justify-content:center;">
        <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
          <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="rgba(148,163,184,0.14)" stroke-width="20" />
          ${arcs}
          <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="24" font-weight="800" fill="#F8FAFC">${esc(centerValue)}</text>
          <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="11" font-weight="600" fill="#94A3B8">${esc(centerLabel)}</text>
        </svg>
        <div style="min-width:170px;flex:1;">${legend}</div>
      </div>
    `;
  }

  function gauge(score, label, subtitle) {
    const val = Math.max(0, Math.min(100, Number(score) || 0));
    const color = val >= 70 ? '#ef4444' : val >= 52 ? '#f59e0b' : val >= 34 ? '#3b82f6' : '#10b981';
    const r = 74;
    const halfCirc = Math.PI * r;
    const dash = (val / 100) * halfCirc;
    return `
      <div style="text-align:center;">
        <svg width="200" height="122" viewBox="0 0 200 122">
          <path d="M 26 104 A ${r} ${r} 0 0 1 174 104" fill="none" stroke="rgba(148,163,184,0.18)" stroke-width="18" stroke-linecap="round"/>
          <path d="M 26 104 A ${r} ${r} 0 0 1 174 104" fill="none" stroke="${color}" stroke-width="18" stroke-linecap="round"
            stroke-dasharray="${dash} ${halfCirc}" />
          <text x="100" y="88" text-anchor="middle" font-size="30" font-weight="800" fill="#F8FAFC">${val.toFixed(1)}</text>
          <text x="100" y="108" text-anchor="middle" font-size="11" font-weight="600" fill="#94A3B8">out of 100</text>
        </svg>
        <div style="font-weight:700;color:${color};font-size:14px;margin-top:-2px;">${esc(label)}</div>
        ${subtitle ? `<div class="text-xs text-muted" style="margin-top:3px;">${esc(subtitle)}</div>` : ''}
      </div>
    `;
  }

  function horizontalBars(items, maxVal = 100) {
    if (!items || !items.length) return `<div class="empty-state text-sm">No data available</div>`;
    return `<div style="display:flex;flex-direction:column;gap:11px;">` + items.map((it) => {
      const pct = Math.max(0, Math.min(100, (Number(it.value) / Math.max(1, maxVal)) * 100));
      const color = it.color || (it.value >= 75 ? '#ef4444' : it.value >= 55 ? '#f59e0b' : it.value >= 35 ? '#3b82f6' : '#10b981');
      return `
        <div>
          <div class="row-between text-sm" style="margin-bottom:4px;">
            <span class="font-semibold" style="color:#E2E8F0;">${esc(it.label)}${it.sub ? ` <span class="text-muted text-xs" style="font-weight:400;">· ${esc(it.sub)}</span>` : ''}</span>
            <span class="font-bold" style="color:${color};">${esc(it.display ?? it.value)}</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" style="width:${pct}%;background:${color};"></div>
          </div>
        </div>
      `;
    }).join('') + `</div>`;
  }

  function heatColor(v) {
    const n = Number(v) || 0;
    if (n >= 80) return { bg: '#dc2626', fg: '#ffffff' };
    if (n >= 60) return { bg: '#f97316', fg: '#ffffff' };
    if (n >= 40) return { bg: '#fbbf24', fg: '#451a03' };
    if (n >= 20) return { bg: '#dbeafe', fg: '#1e3a8a' };
    return { bg: '#dcfce7', fg: '#14532d' };
  }

  function heatmap(rows) {
    if (!rows || !rows.length) return `<div class="empty-state text-sm">No vulnerability heatmap data</div>`;
    return `
      <div class="table-wrap">
        <table class="heatmap-table">
          <thead>
            <tr>
              <th>Company</th>
              <th>Single-Source</th>
              <th>Critical Mat.</th>
              <th>Geo Cluster</th>
              <th>Disruption</th>
              <th>Switch Friction</th>
              <th>Index</th>
            </tr>
          </thead>
          <tbody>
            ${rows.map((r) => {
              const cells = [r.single_source, r.critical_materials, r.geo_concentration, r.disruption_exposure, r.switching_friction, r.overall]
                .map((v) => {
                  const c = heatColor(v);
                  return `<td class="heatmap-cell" style="background:${c.bg};color:${c.fg};">${v}%</td>`;
                }).join('');
              return `<tr>
                <td style="padding:8px;white-space:nowrap;"><strong>${esc(r.company_name)}</strong><div class="text-xs text-muted">${esc(r.industry)}</div></td>
                ${cells}
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    `;
  }

  return { donut, gauge, horizontalBars, heatmap };
})();
