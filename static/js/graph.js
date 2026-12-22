/* Interactive Drag / Zoom / Pan Supply-Chain Network Graph */
window.LG_GRAPH = (function () {
  let activeListeners = null;

  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function cleanup() {
    if (activeListeners) {
      window.removeEventListener('mousemove', activeListeners.move);
      window.removeEventListener('mouseup', activeListeners.up);
      activeListeners = null;
    }
  }

  function render(containerId, graphData, onNodeSelect) {
    const el = document.getElementById(containerId);
    if (!el) return;

    const nodes = (graphData.nodes || []).map((n) => Object.assign({}, n));
    const edges = (graphData.edges || []).map((e) => Object.assign({}, e));

    const companies = nodes.filter((n) => n.type === 'company');
    const suppliers = nodes.filter((n) => n.type === 'supplier' && !n.is_recovery_candidate);
    const alts = nodes.filter((n) => n.is_recovery_candidate);

    const maxCol = Math.max(companies.length, suppliers.length, alts.length, 4);
    const W = 1120;
    const H = Math.max(600, maxCol * 54 + 120);
    const topPad = 76;
    const bottomPad = 68;
    const usableH = H - topPad - bottomPad;

    // Deterministic clean 3-column enterprise layout with generous vertical spacing
    const compX = 210;
    const supX = alts.length ? 570 : 720;
    const altX = 910;

    companies.forEach((c, i) => {
      c.x = compX;
      c.y = companies.length === 1 ? topPad + usableH / 2 : topPad + (i / (companies.length - 1)) * usableH;
    });
    suppliers.forEach((s, i) => {
      s.x = supX;
      s.y = suppliers.length === 1 ? topPad + usableH / 2 : topPad + (i / (suppliers.length - 1)) * usableH;
    });
    alts.forEach((a, i) => {
      a.x = altX;
      a.y = alts.length === 1 ? topPad + usableH / 2 : topPad + (i / (alts.length - 1)) * usableH;
    });

    const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]));
    let view = { x: 0, y: 0, k: 1 };
    let draggingNode = null;
    let panning = null;
    let selectedId = null;

    function nodeColor(n) {
      if (n.type === 'company') return '#1e3a8a';
      if (n.status === 'disrupted') return '#ef4444';
      if (n.is_recovery_candidate) return '#2563eb';
      if (n.status === 'inactive') return '#64748b';
      if (n.status === 'limited') return '#f59e0b';
      if (n.criticality_tier === 'very_high') return '#dc2626';
      return '#10b981';
    }

    function draw() {
      const edgeSvg = edges.map((e) => {
        const s = nodeById[e.source];
        const t = nodeById[e.target];
        if (!s || !t) return '';
        const isDis = e.status === 'disrupted';
        const isAlt = e.kind === 'alternative';
        const isSelRec = e.status === 'selected_recovery';
        const mx = (s.x + t.x) / 2;
        const my = (s.y + t.y) / 2 + (isAlt ? -38 : 0);
        const stroke = isDis ? '#F43F5E' : isSelRec ? '#10B981' : isAlt ? '#3B82F6' : e.kind === 'inferred' ? '#F59E0B' : e.kind === 'confirmed' ? '#22D3EE' : e.kind === 'backup' ? '#38BDF8' : '#475569';
        const sw = isDis || isSelRec ? 3.0 : isAlt ? 2.2 : e.kind === 'inferred' ? 1.8 : 1.45;
        const dash = isDis || isAlt || e.kind === 'inferred' ? 'stroke-dasharray="7 5"' : '';
        const anim = isDis || isSelRec || isAlt ? 'class="hero-dash"' : '';
        const dimmed = selectedId && e.source !== selectedId && e.target !== selectedId ? '0.14' : '0.88';
        return `<g opacity="${dimmed}">
          <path d="M ${s.x} ${s.y} Q ${mx} ${my} ${t.x} ${t.y}" fill="none" stroke="${stroke}" stroke-width="${sw}" ${dash} ${anim}/>
          ${(isDis || isAlt || isSelRec || (selectedId && (e.source === selectedId || e.target === selectedId)))
            ? `<text x="${mx}" y="${my - 5}" text-anchor="middle" font-size="10.2" font-weight="700" fill="${stroke}" style="paint-order:stroke;stroke:#060B14;stroke-width:3.5px;">${esc(e.label)}</text>` : ''}
        </g>`;
      }).join('');

      const nodeSvg = nodes.map((n) => {
        const fill = nodeColor(n);
        const isSelected = selectedId === n.id;
        const isDis = n.status === 'disrupted';
        const r = n.type === 'company' ? 18 : (isDis || n.is_recovery_candidate ? 17 : 14);
        const label = n.label.length > 25 ? n.label.slice(0, 24) + '…' : n.label;
        const shape = n.type === 'company'
          ? `<rect x="${n.x - 18}" y="${n.y - 18}" width="36" height="36" rx="9" fill="${fill}" stroke="${isSelected ? '#60a5fa' : '#fff'}" stroke-width="${isSelected ? 3.5 : 2.2}"/>`
          : `<circle cx="${n.x}" cy="${n.y}" r="${r}" fill="${fill}" stroke="${isSelected ? '#0f172a' : '#fff'}" stroke-width="${isSelected ? 3.5 : 2.2}"/>`;
        const ring = isDis ? `<circle cx="${n.x}" cy="${n.y}" r="${r + 6}" fill="none" stroke="#ef4444" stroke-width="2" opacity="0.6" stroke-dasharray="4 4"/>` : '';
        const sym = n.type === 'company' ? 'CMP' : isDis ? '!' : n.is_recovery_candidate ? 'ALT' : 'SUP';
        // Place labels to the side so adjacent vertical nodes never collide!
        let textSvg = '';
        if (n.type === 'company') {
          textSvg = `
            <text x="${n.x - 26}" y="${n.y - 2}" text-anchor="end" font-size="11.2" font-weight="700" fill="#F1F5F9" style="paint-order:stroke;stroke:#060B14;stroke-width:3.5px;">${esc(label)}</text>
            ${n.location ? `<text x="${n.x - 26}" y="${n.y + 12}" text-anchor="end" font-size="9.5" fill="#94A3B8">${esc(n.location.split(',')[0])}</text>` : ''}
          `;
        } else {
          textSvg = `
            <text x="${n.x + r + 9}" y="${n.y - 1}" text-anchor="start" font-size="11" font-weight="700" fill="#E2E8F0" style="paint-order:stroke;stroke:#060B14;stroke-width:3.5px;">${esc(label)}</text>
            ${n.location ? `<text x="${n.x + r + 9}" y="${n.y + 12}" text-anchor="start" font-size="9.3" fill="#94A3B8">${esc(n.location.split(',')[0])}</text>` : ''}
          `;
        }
        return `<g data-node-id="${esc(n.id)}" style="cursor:pointer;">
          ${ring}${shape}
          <text x="${n.x}" y="${n.y + 3.5}" text-anchor="middle" font-size="8.8" font-weight="800" fill="#fff">${sym}</text>
          ${textSvg}
        </g>`;
      }).join('');

      el.innerHTML = `
        <div class="graph-controls">
          <button class="btn btn-outline btn-sm" id="${containerId}-zin" title="Zoom In">+</button>
          <button class="btn btn-outline btn-sm" id="${containerId}-zout" title="Zoom Out">−</button>
          <button class="btn btn-outline btn-sm" id="${containerId}-reset">Reset View</button>
        </div>
        <svg class="graph-svg" id="${containerId}-svg" viewBox="0 0 ${W} ${H}">
          <g id="${containerId}-vp" transform="translate(${view.x},${view.y}) scale(${view.k})">
            <text x="${compX}" y="48" text-anchor="middle" font-size="10.5" font-weight="800" fill="#94A3B8" letter-spacing="1.2">MANUFACTURING ORGANIZATIONS</text>
            <text x="${supX}" y="48" text-anchor="middle" font-size="10.5" font-weight="800" fill="#94A3B8" letter-spacing="1.2">SUPPLIERS &amp; SUB-TIERS</text>
            ${alts.length ? `<text x="${altX}" y="48" text-anchor="middle" font-size="10.5" font-weight="800" fill="#22D3EE" letter-spacing="1.2">RECOVERY ALTERNATIVES</text>` : ''}
            ${edgeSvg}
            ${nodeSvg}
          </g>
        </svg>
        <div class="graph-legend">
          <span class="legend-item"><span class="legend-swatch" style="background:#1e3a8a;border-radius:3px;"></span>Company</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#10b981;"></span>Active Supplier</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#dc2626;"></span>Critical / Disrupted</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#f59e0b;"></span>Limited</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#64748b;"></span>Inactive</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#2563eb;"></span>Alternative Match</span>
        </div>
        <div id="${containerId}-inspector"></div>
      `;

      const svg = document.getElementById(`${containerId}-svg`);
      svg.addEventListener('mousedown', (ev) => {
        const ng = ev.target.closest('[data-node-id]');
        if (ng) {
          const id = ng.getAttribute('data-node-id');
          draggingNode = { node: nodeById[id], sx: ev.clientX, sy: ev.clientY, ox: nodeById[id].x, oy: nodeById[id].y, moved: false };
          ev.stopPropagation();
        } else {
          panning = { sx: ev.clientX, sy: ev.clientY, ox: view.x, oy: view.y };
        }
      });

      cleanup();
      const onMove = (ev) => {
        if (!document.getElementById(containerId)) { cleanup(); return; }
        if (draggingNode) {
          const dx = (ev.clientX - draggingNode.sx) / view.k;
          const dy = (ev.clientY - draggingNode.sy) / view.k;
          if (Math.abs(dx) > 3 || Math.abs(dy) > 3) draggingNode.moved = true;
          draggingNode.node.x = draggingNode.ox + dx;
          draggingNode.node.y = draggingNode.oy + dy;
          draw();
        } else if (panning) {
          view.x = panning.ox + (ev.clientX - panning.sx);
          view.y = panning.oy + (ev.clientY - panning.sy);
          const vp = document.getElementById(`${containerId}-vp`);
          if (vp) vp.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
        }
      };
      const onUp = () => {
        if (!document.getElementById(containerId)) { cleanup(); return; }
        if (draggingNode && !draggingNode.moved) {
          selectedId = draggingNode.node.id;
          const node = draggingNode.node;
          draggingNode = null;
          draw();
          if (onNodeSelect) onNodeSelect(node, `${containerId}-inspector`);
          return;
        }
        draggingNode = null;
        panning = null;
      };
      activeListeners = { move: onMove, up: onUp };
      window.addEventListener('mousemove', onMove);
      window.addEventListener('mouseup', onUp);

      document.getElementById(`${containerId}-zin`).onclick = () => { view.k = Math.min(2.4, view.k * 1.18); draw(); };
      document.getElementById(`${containerId}-zout`).onclick = () => { view.k = Math.max(0.55, view.k / 1.18); draw(); };
      document.getElementById(`${containerId}-reset`).onclick = () => { view = { x: 0, y: 0, k: 1 }; selectedId = null; draw(); };
    }

    draw();
  }

  return { render, cleanup };
})();
