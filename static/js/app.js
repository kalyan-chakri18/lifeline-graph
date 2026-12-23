/* Main Application Controller, Router, Modals & RBAC for LIFELINE GRAPH */
window.LG_APP = (function () {
  // Consolidated 5-section enterprise navigation preserving all contextual views
  const NAV_ITEMS = [
    { id: 'overview', label: 'Executive Overview', icon: 'layout', roles: ['admin', 'company', 'supplier'], section: '1. Executive Overview' },
    { id: 'graph', label: 'Network Explorer', icon: 'network', roles: ['admin', 'company', 'supplier'], section: '2. Network Intelligence' },
    { id: 'dependency_explorer', label: 'Dependency Explorer', icon: 'layers', roles: ['admin', 'company', 'supplier'], section: '2. Network Intelligence' },
    { id: 'map', label: 'Geographical Map', icon: 'map', roles: ['admin', 'company', 'supplier'], section: '2. Network Intelligence' },
    { id: 'simulator', label: 'Blast-Radius Simulator', icon: 'zap', roles: ['admin', 'company'], section: '3. Risk & Simulation' },
    { id: 'vulnerability', label: 'Vulnerability Engine', icon: 'activity', roles: ['admin', 'company'], section: '3. Risk & Simulation' },
    { id: 'criticality', label: 'Criticality Analysis', icon: 'bar-chart', roles: ['admin', 'company'], section: '3. Risk & Simulation' },
    { id: 'ai_analyst', label: 'AI Analyst', icon: 'shield-alert', roles: ['admin', 'company'], section: '3. Risk & Simulation' },
    { id: 'disruptions', label: 'Recovery Command Center', icon: 'alert-triangle', roles: ['admin', 'company', 'supplier'], section: '4. Supplier Recovery', badgeKey: 'disruptions' },
    { id: 'alternatives', label: 'Find Alternatives', icon: 'sparkles', roles: ['admin', 'company'], section: '4. Supplier Recovery' },
    { id: 'recovery_passports', label: 'Recovery Passports', icon: 'shield-check', roles: ['admin', 'company', 'supplier'], section: '4. Supplier Recovery' },
    { id: 'capacity_exchange', label: 'Capacity Exchange', icon: 'inbox', roles: ['admin', 'company', 'supplier'], section: '4. Supplier Recovery' },
    { id: 'suppliers', label: 'Suppliers Directory', icon: 'factory', roles: ['admin', 'company', 'supplier'], section: '4. Supplier Recovery' },
    { id: 'companies', label: 'Organizations', icon: 'building', roles: ['admin', 'company', 'supplier'], section: '4. Supplier Recovery' },
    { id: 'reports', label: 'Reports & Data Quality', icon: 'file-text', roles: ['admin', 'company'], section: '5. Reports & Governance' },
    { id: 'settings', label: 'Governance & Settings', icon: 'settings', roles: ['admin', 'company', 'supplier'], section: '5. Reports & Governance' },
  ];

  const state = {
    user: null,
    view: 'landing',
    sidebarOpen: false,
    sidebarCollapsed: false,
    cache: {
      overview: null,
      companies: [],
      suppliers: [],
      companyDetail: null,
      mySupplier: null,
      myEnquiries: [],
      myOpportunities: [],
      matchResult: null,
      disruptions: [],
      disruptionReport: null,
      criticality: null,
      vulnerability: null,
      graphData: null,
      mapData: null,
      auditLogs: [],
      duplicates: [],
      relationships: [],
      aiAnalyst: null,
      dependencyIntel: null,
      simulations: [],
      scenarioTypes: null,
      latestSimulation: null,
      passports: [],
      capacityOffers: [],
      commandCenter: null,
      adminUsers: [],
      blastRadius: null,
      dataQuality: null,
      graphMetrics: null,
    },
    depType: 'supplier',
    depId: '',
    aiAnalystCompanyId: '',
    companyFilters: { q: '', industry: '', verification_status: '', max_distance_km: '' },
    supplierFilters: { q: '', category: '', operational_status: '', certification: '', max_lead_time: '', max_distance_km: '' },
    matchForm: { company_id: 'COMP-001', material_name: 'EV-Grade Silicon Electrical Steel', failed_supplier_id: 'SUP-001', required_qty: 120, max_distance_km: '' },
    compareIds: [],
    graphCompanyId: '',
    graphShowAlts: true,
    mapCompanyId: '',
    mapRadius: '',
    mapCluster: false,
  };

  function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function toast(msg, type = 'info') {
    const c = document.getElementById('toast-container');
    if (!c) return;
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${msg}</span>`;
    c.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 220); }, 4200);
  }

  function openModal(title, bodyHtml, footerHtml = '', wide = false) {
    const mr = document.getElementById('modal-root');
    mr.innerHTML = `
      <div class="modal-backdrop" onclick="if(event.target===this) window.LG_APP.closeModal()">
        <div class="modal ${wide ? 'wide' : ''}">
          <div class="modal-header">
            <h3>${title}</h3>
            <button class="btn btn-ghost btn-sm" onclick="window.LG_APP.closeModal()">${LG_ICONS('x', 18)}</button>
          </div>
          <div class="modal-body">${bodyHtml}</div>
          ${footerHtml ? `<div class="modal-footer">${footerHtml}</div>` : ''}
        </div>
      </div>
    `;
  }
  function closeModal() { document.getElementById('modal-root').innerHTML = ''; }

  /* ---------------- BOOT & AUTH ---------------- */
  async function boot() {
    if (LG_API.getToken()) {
      try {
        const res = await LG_API.get('/api/auth/me');
        if (res.user) {
          state.user = res.user;
          state.view = 'overview';
          await loadViewData('overview');
        }
      } catch {
        LG_API.setToken('');
      }
    }
    render();
  }

  async function logout() {
    try { await LG_API.post('/api/auth/logout', {}); } catch {}
    LG_API.setToken('');
    state.user = null;
    state.view = 'landing';
    if (window.LG_CHATBOT) { LG_CHATBOT.resetMessages(); LG_CHATBOT.hide(); }
    render();
  }

  function _syncSidebarDom() {
    const sb = document.querySelector('.sidebar');
    const bd = document.querySelector('.sidebar-backdrop');
    if (window.innerWidth <= 860) {
      document.body.classList.remove('sidebar-collapsed');
      if (sb) sb.classList.toggle('open', !!state.sidebarOpen);
      if (bd) bd.classList.toggle('show', !!state.sidebarOpen);
    } else {
      state.sidebarOpen = false;
      if (sb) sb.classList.remove('open');
      if (bd) bd.classList.remove('show');
      document.body.classList.toggle('sidebar-collapsed', !!state.sidebarCollapsed);
    }
  }

  function toggleSidebar() {
    if (window.innerWidth <= 860) {
      state.sidebarOpen = !state.sidebarOpen;
    } else {
      state.sidebarCollapsed = !state.sidebarCollapsed;
    }
    _syncSidebarDom();
  }

  function closeSidebar() {
    state.sidebarOpen = false;
    _syncSidebarDom();
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && state.sidebarOpen) closeSidebar();
  });
  window.addEventListener('resize', () => {
    if (state.user) _syncSidebarDom();
  });

  async function navigate(viewId) {
    state.sidebarOpen = false;
    _syncSidebarDom();
    if (window.LG_GRAPH && viewId !== 'graph') LG_GRAPH.cleanup();
    if (viewId === 'landing') { state.view = 'landing'; render(); return; }
    if (!state.user) { openAuthModal('login'); return; }
    state.view = viewId;
    render();
    try {
      await loadViewData(viewId);
      render();
      afterRender(viewId);
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  async function loadViewData(viewId) {
    const ov = await LG_API.get('/api/overview');
    state.cache.overview = ov;

    if (viewId === 'overview') {
      if (state.user.role === 'company') {
        const cid = state.user.entity_id || 'COMP-001';
        state.cache.companyDetail = await LG_API.get(`/api/companies/${cid}`);
      } else if (state.user.role === 'supplier') {
        const sid = state.user.entity_id || 'SUP-006';
        const sd = await LG_API.get(`/api/suppliers/${sid}`);
        state.cache.mySupplier = sd.supplier;
        state.cache.myEnquiries = (await LG_API.get(`/api/enquiries?supplier_id=${sid}`)).enquiries;
        state.cache.myOpportunities = (await LG_API.get(`/api/opportunities?supplier_id=${sid}`)).opportunities;
      }
    } else if (viewId === 'companies') {
      const f = Object.assign({}, state.companyFilters);
      if (f.max_distance_km && state.user?.entity_id) {
        try {
          if (state.user.role === 'supplier') {
            const sup = state.cache.mySupplier || (await LG_API.get(`/api/suppliers/${state.user.entity_id}`)).supplier;
            if (sup) { f.lat = sup.latitude; f.lon = sup.longitude; }
          } else {
            f.lat = 18.5204; f.lon = 73.8567;
          }
        } catch {}
      } else if (f.max_distance_km) { f.lat = 18.5204; f.lon = 73.8567; }
      const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
      state.cache.companies = (await LG_API.get(`/api/companies${qs ? '?' + qs : ''}`)).companies;
    } else if (viewId === 'suppliers') {
      const f = Object.assign({}, state.supplierFilters);
      if (f.max_distance_km && state.user?.entity_id && state.user.role === 'company') {
        try {
          const comp = state.cache.companyDetail?.company || (await LG_API.get(`/api/companies/${state.user.entity_id}`)).company;
          if (comp) { f.lat = comp.latitude; f.lon = comp.longitude; }
        } catch {}
      } else if (f.max_distance_km) { f.lat = 18.5204; f.lon = 73.8567; }
      const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
      state.cache.suppliers = (await LG_API.get(`/api/suppliers${qs ? '?' + qs : ''}`)).suppliers;
    } else if (viewId === 'ai_analyst') {
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      const cid = state.user.role === 'company' ? state.user.entity_id : (state.aiAnalystCompanyId || 'COMP-001');
      state.cache.aiAnalyst = await LG_API.get(`/api/ai/analyst${cid ? `?company_id=${cid}` : ''}`);
    } else if (viewId === 'alternatives') {
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
      if (state.user.role === 'company' && state.user.entity_id) {
        state.matchForm.company_id = state.user.entity_id;
      }
      if (!state.cache.matchResult) {
        state.cache.matchResult = await LG_API.post('/api/match', state.matchForm);
      }
    } else if (viewId === 'dependency_explorer') {
      state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      if (!state.depId) state.depId = state.cache.suppliers[0]?.id || 'SUP-001';
      if (state.user.role === 'supplier') state.depType = 'supplier';
      state.cache.dependencyIntel = await LG_API.get(`/api/dependencies/${state.depType}/${state.depId}`);
    } else if (viewId === 'simulator') {
      state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      const sr = await LG_API.get('/api/simulations');
      state.cache.simulations = sr.simulations || [];
      state.cache.scenarioTypes = sr.scenario_types || null;
    } else if (viewId === 'recovery_passports') {
      state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
      state.cache.passports = (await LG_API.get('/api/recovery-passports')).passports || [];
    } else if (viewId === 'capacity_exchange') {
      state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
      state.cache.capacityOffers = (await LG_API.get('/api/capacity-exchange')).offers || [];
    } else if (viewId === 'disruptions') {
      state.cache.disruptions = (await LG_API.get('/api/disruptions')).disruptions;
      if (!state.cache.disruptions.length) {
        state.cache.disruptionReport = null;
        state.cache.commandCenter = null;
      } else {
        if (!state.cache.disruptionReport || !state.cache.disruptions.some((d) => d.id === state.cache.disruptionReport.disruption.id)) {
          state.cache.disruptionReport = await LG_API.get(`/api/disruptions/${state.cache.disruptions[0].id}/report`);
        }
        if (state.user.role !== 'supplier' && state.cache.disruptionReport?.disruption?.id) {
          state.cache.commandCenter = await LG_API.get(`/api/disruptions/${state.cache.disruptionReport.disruption.id}/command-center`);
        } else {
          state.cache.commandCenter = null;
        }
      }
    } else if (viewId === 'criticality') {
      state.cache.criticality = await LG_API.get('/api/analytics/criticality');
    } else if (viewId === 'vulnerability') {
      state.cache.vulnerability = await LG_API.get('/api/analytics/vulnerability');
    } else if (viewId === 'graph') {
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      const q = `show_alternatives=${state.graphShowAlts}${state.graphCompanyId ? `&company_id=${state.graphCompanyId}` : ''}`;
      state.cache.graphData = await LG_API.get(`/api/graph?${q}`);
      try { state.cache.graphMetrics = await LG_API.get('/api/analytics/graph-metrics'); } catch { state.cache.graphMetrics = null; }
    } else if (viewId === 'map') {
      state.cache.companies = (await LG_API.get('/api/companies')).companies;
      state.cache.mapData = await LG_API.get('/api/map-data');
    } else if (viewId === 'reports') {
      if (state.user.role === 'admin') {
        state.cache.auditLogs = (await LG_API.get('/api/audit-logs?limit=60')).logs;
      } else {
        state.cache.auditLogs = [];
      }
      if (state.user.role !== 'supplier') {
        try { state.cache.dataQuality = await LG_API.get('/api/governance/data-quality'); } catch { state.cache.dataQuality = null; }
      }
    } else if (viewId === 'settings') {
      if (state.user.role === 'admin') {
        state.cache.duplicates = (await LG_API.get('/api/admin/duplicates')).duplicates;
        state.cache.relationships = (await LG_API.get('/api/relationships')).relationships;
        state.cache.companies = (await LG_API.get('/api/companies')).companies;
        state.cache.suppliers = (await LG_API.get('/api/suppliers')).suppliers;
        state.cache.adminUsers = (await LG_API.get('/api/admin/users')).users || [];
      }
      if (state.user.role === 'supplier') {
        state.cache.mySupplier = (await LG_API.get(`/api/suppliers/${state.user.entity_id || 'SUP-006'}`)).supplier;
      }
    }
  }

  function afterRender(viewId) {
    if (viewId === 'map' && state.cache.mapData) {
      const focusComp = state.mapCompanyId ? state.cache.mapData.companies.find((c) => c.id === state.mapCompanyId) : null;
      const disIds = (state.cache.mapData.disruptions || []).map((d) => d.supplier_id);
      const altIds = state.cache.disruptionReport ? state.cache.disruptionReport.alternatives.slice(0, 3).map((a) => a.supplier_id) : [];
      const altScores = {};
      if (state.cache.disruptionReport) state.cache.disruptionReport.alternatives.forEach((a) => { altScores[a.supplier_id] = a.match_score; });
      LG_MAP.render('geo-map-canvas', state.cache.mapData, {
        focusCompany: focusComp,
        radiusKm: state.mapRadius || null,
        cluster: state.mapCluster,
        disruptedSupplierIds: disIds,
        alternativeIds: altIds,
        alternativeScores: altScores,
        materialName: state.cache.disruptionReport?.affected_material || '',
        disruptionId: state.cache.disruptionReport?.disruption?.id || '',
      });
    }
    if (viewId === 'graph' && state.cache.graphData) {
      LG_GRAPH.render('network-graph-canvas', state.cache.graphData, async (node, inspId) => {
        const box = document.getElementById(inspId);
        if (!box) return;
        box.innerHTML = `<div class="graph-inspector"><div class="text-sm text-muted">Loading node details…</div></div>`;
        if (node.type === 'supplier') {
          const d = await LG_API.get(`/api/suppliers/${node.id}`);
          box.innerHTML = `
            <div class="graph-inspector">
              <div class="row-between"><span class="badge badge-slate">SUPPLIER</span><button class="btn btn-ghost btn-sm" onclick="document.getElementById('${inspId}').innerHTML=''">${LG_ICONS('x', 13)}</button></div>
              <h4 style="margin:6px 0 2px;">${esc(d.supplier.name)}</h4>
              <div class="text-xs text-muted">${esc(d.supplier.location)} · ${LG_VIEWS.statusBadge(d.supplier.operational_status)}</div>
              <div style="margin:10px 0;padding:8px;background:#f8fafc;border-radius:8px;font-size:12px;">
                <div><strong>Criticality:</strong> ${d.criticality.criticality_score}/100 (${esc(d.criticality.level)})</div>
                <div><strong>Degree / Betweenness:</strong> ${node.degree_centrality != null ? node.degree_centrality.toFixed(3) : '—'} / ${node.betweenness_centrality != null ? node.betweenness_centrality.toFixed(3) : '—'}</div>
                <div><strong>Harmonic Closeness:</strong> ${node.harmonic_closeness != null ? node.harmonic_closeness.toFixed(3) : '—'} ${node.is_critical_bridge ? '<span class="badge badge-red" style="margin-left:4px;">BRIDGE</span>' : ''}</div>
                <div><strong>Capacity:</strong> ${d.supplier.monthly_supply_capacity ?? 'Unavailable'} ${esc(d.supplier.capacity_unit)}</div>
                <div><strong>Lead Time:</strong> ${d.supplier.lead_time_days ?? 'Unavailable'} days</div>
                ${node.centrality_explanation ? `<div class="text-xs text-muted" style="margin-top:4px;">${esc(node.centrality_explanation)}</div>` : ''}
              </div>
              <div class="text-xs font-semibold" style="margin-bottom:4px;">Top Alternatives:</div>
              ${d.alternatives.slice(0, 3).map((a) => `<div class="text-xs" style="padding:3px 0;border-bottom:1px solid #f1f5f9;">${esc(a.name)} · <strong style="color:#059669;">${a.match_score}%</strong> (${a.distance_km} km)</div>`).join('') || '<div class="text-xs text-muted">None available</div>'}
              <button class="btn btn-primary btn-sm" style="width:100%;margin-top:10px;" onclick="window.LG_APP.openSupplierDetail('${node.id}')">Full Profile</button>
            </div>
          `;
        } else {
          const d = await LG_API.get(`/api/companies/${node.id}`);
          box.innerHTML = `
            <div class="graph-inspector">
              <div class="row-between"><span class="badge badge-navy">COMPANY</span><button class="btn btn-ghost btn-sm" onclick="document.getElementById('${inspId}').innerHTML=''">${LG_ICONS('x', 13)}</button></div>
              <h4 style="margin:6px 0 2px;">${esc(d.company.name)}</h4>
              <div class="text-xs text-muted">${esc(d.company.industry)} · ${esc(d.company.location)}</div>
              <div style="margin:10px 0;padding:8px;background:#f8fafc;border-radius:8px;font-size:12px;">
                <div><strong>Vulnerability Index:</strong> ${d.vulnerability.vulnerability_score}/100</div>
                <div><strong>Suppliers:</strong> ${d.relationships.length} linked</div>
              </div>
              <button class="btn btn-primary btn-sm" style="width:100%;" onclick="window.LG_APP.openCompanyDetail('${node.id}')">Full Profile</button>
            </div>
          `;
        }
      });
    }
    if (viewId === 'disruptions' && state.cache.disruptionReport) {
      const rep = state.cache.disruptionReport;
      const altScores = {};
      rep.alternatives.forEach((a) => { altScores[a.supplier_id] = a.match_score; });
      const activeAlts = rep.alternatives.filter((a) => a.supplier.operational_status === 'active').slice(0, 4);
      LG_MAP.render('disruption-map', {
        companies: [rep.affected_company],
        suppliers: [rep.failed_supplier, ...rep.alternatives.map((a) => a.supplier)],
        relationships: [{ company_id: rep.affected_company.id, supplier_id: rep.failed_supplier.id, material_name: rep.affected_material, status: 'disrupted' }],
      }, {
        focusCompany: rep.affected_company,
        onlyFocusCompany: true,
        disruptedSupplierIds: [rep.failed_supplier.id],
        alternativeIds: activeAlts.map((a) => a.supplier_id),
        alternativeScores: altScores,
        materialName: rep.affected_material,
        disruptionId: rep.disruption.id,
      });
    }
  }

  /* ---------------- RENDER SHELL ---------------- */
  function render() {
    const root = document.getElementById('root');
    if (state.view === 'landing' || !state.user) {
      root.innerHTML = LG_VIEWS.landing();
      if (window.LG_CHATBOT) LG_CHATBOT.hide();
      return;
    }

    const ovStats = state.cache.overview?.stats || {};
    const visibleNav = NAV_ITEMS.filter((n) => n.roles.includes(state.user.role));
    let lastSec = '';
    const navHtml = visibleNav.map((n) => {
      const sec = n.section !== lastSec ? `<div class="nav-section-label">${n.section}</div>` : '';
      lastSec = n.section;
      const badge = n.badgeKey === 'disruptions' && ovStats.active_disruptions > 0 ? `<span class="nav-badge">${ovStats.active_disruptions}</span>` : '';
      return `${sec}<button class="nav-item ${state.view === n.id ? 'active' : ''}" onclick="window.LG_APP.navigate('${n.id}')">${LG_ICONS(n.icon, 16)} <span>${n.label}</span>${badge}</button>`;
    }).join('');

    const currentItem = NAV_ITEMS.find((n) => n.id === state.view) || NAV_ITEMS[0];
    const roleTitle = state.user.role === 'admin' ? 'Administrator Portal' : state.user.role === 'supplier' ? 'Supplier Portal' : 'Company Portal';

    let viewHtml = '';
    try {
      if (state.view === 'overview') viewHtml = LG_VIEWS.overview(state.cache, state.user);
      else if (state.view === 'companies') viewHtml = LG_VIEWS.companies(state.cache, state.user, state.companyFilters);
      else if (state.view === 'suppliers') viewHtml = LG_VIEWS.suppliers(state.cache, state.user, state.supplierFilters);
      else if (state.view === 'alternatives') viewHtml = LG_VIEWS.alternatives(state.cache, state);
      else if (state.view === 'disruptions') viewHtml = LG_VIEWS.disruptions(state.cache, state);
      else if (state.view === 'criticality') viewHtml = LG_VIEWS.criticality(state.cache);
      else if (state.view === 'vulnerability') viewHtml = LG_VIEWS.vulnerability(state.cache);
      else if (state.view === 'graph') viewHtml = LG_VIEWS.graph(state.cache, state);
      else if (state.view === 'map') viewHtml = LG_VIEWS.map(state.cache, state);
      else if (state.view === 'reports') viewHtml = LG_VIEWS.reports(state.cache, state.user);
      else if (state.view === 'ai_analyst') viewHtml = LG_VIEWS.aiAnalyst(state.cache, state.user);
      else if (state.view === 'dependency_explorer') viewHtml = LG_ENTERPRISE.dependencyExplorer(state.cache, state.user, state);
      else if (state.view === 'simulator') viewHtml = LG_ENTERPRISE.simulator(state.cache, state.user);
      else if (state.view === 'recovery_passports') viewHtml = LG_ENTERPRISE.recoveryPassports(state.cache, state.user);
      else if (state.view === 'capacity_exchange') viewHtml = LG_ENTERPRISE.capacityExchange(state.cache, state.user);
      else if (state.view === 'settings') viewHtml = LG_VIEWS.settings(state.cache, state.user);
    } catch (e) {
      viewHtml = `<div class="alert alert-red">Render error: ${esc(e.message)}</div>`;
    }

    const bottomNavItems = state.user.role === 'supplier'
      ? [
          { id: 'overview', label: 'Home', icon: 'layout' },
          { id: 'companies', label: 'Companies', icon: 'building' },
          { id: 'suppliers', label: 'Suppliers', icon: 'factory' },
          { id: 'map', label: 'Map', icon: 'map' },
        ]
      : [
          { id: 'overview', label: 'Home', icon: 'layout' },
          { id: 'suppliers', label: 'Suppliers', icon: 'factory' },
          { id: 'alternatives', label: 'Match', icon: 'sparkles' },
          { id: 'ai_analyst', label: 'AI Analyst', icon: 'shield-check' },
        ];
    const bottomNavHtml = `
      <nav class="mobile-bottom-nav" aria-label="Mobile quick navigation">
        ${bottomNavItems.map((b) => `<button class="${state.view === b.id ? 'active' : ''}" onclick="window.LG_APP.navigate('${b.id}')">${LG_ICONS(b.icon, 18)}<span>${b.label}</span></button>`).join('')}
        <button onclick="window.LG_APP.toggleSidebar()">${LG_ICONS('menu', 18)}<span>Menu</span></button>
      </nav>
    `;

    root.innerHTML = `
      <div class="app-shell">
        <div class="sidebar-backdrop ${state.sidebarOpen ? 'show' : ''}" onclick="window.LG_APP.closeSidebar()"></div>
        <aside class="sidebar ${state.sidebarOpen ? 'open' : ''}">
          <div class="sidebar-brand" onclick="window.LG_APP.navigate('landing')" style="cursor:pointer;">
            <div class="brand-logo" style="width:34px;height:34px;">${LG_ICONS('network', 18)}</div>
            <div style="font-weight:800;color:#fff;font-size:15px;letter-spacing:0.03em;">LIFELINE GRAPH<span class="brand-sub" style="font-size:9px;">Resilience Network</span></div>
            <button type="button" class="sidebar-close-btn" aria-label="Close navigation menu" onclick="event.stopPropagation(); window.LG_APP.closeSidebar()">${LG_ICONS('x', 16)}</button>
          </div>
          <div class="sidebar-role-pill">
            <div class="role-label">${roleTitle}</div>
            <div class="role-name" title="${esc(state.user.full_name)}">${esc(state.user.full_name)}</div>
          </div>
          <nav class="sidebar-nav">${navHtml}</nav>
          <div class="sidebar-footer">
            <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;">Authenticated Session</div>
            <div style="font-size:11.5px;color:#cbd5e1;">Role locked to <strong style="color:#fff;text-transform:uppercase;">${esc(state.user.role)}</strong></div>
            <button class="nav-item" style="padding:6px 10px;font-size:12px;" onclick="window.LG_APP.logout()">${LG_ICONS('logout', 14)} Sign Out Securely</button>
          </div>
        </aside>

        <div class="main-area">
          <header class="topbar">
            <div class="topbar-left">
              <button type="button" class="btn btn-outline btn-sm mobile-menu-btn" aria-label="Toggle navigation menu" title="Open / toggle navigation menu" onclick="window.LG_APP.toggleSidebar()">${LG_ICONS('menu', 16)}</button>
              <div>
                <div class="text-xs text-muted" style="letter-spacing:0.04em;text-transform:uppercase;">${esc(currentItem.section)} / <span style="color:var(--accent);">${esc(currentItem.label)}</span></div>
                <div class="topbar-title">${currentItem.label}</div>
              </div>
            </div>
            <div class="topbar-right">
              <form onsubmit="window.LG_APP.globalSearch(event)" style="display:flex;align-items:center;gap:6px;">
                <input class="input" id="global-search-input" type="search" placeholder="Search supplier or material…" style="width:190px;padding:5px 10px;font-size:12px;" />
              </form>
              <button class="btn btn-danger btn-sm" onclick="window.LG_APP.simulateFlagshipDisruption()">${LG_ICONS('zap', 14)} Simulate Failure</button>
              <button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('ai_analyst')">${LG_ICONS('shield-check', 14)} AI Analyst</button>
              <button class="btn btn-outline btn-sm" onclick="window.LG_APP.navigate('alternatives')">${LG_ICONS('sparkles', 14)} Alternatives</button>
            </div>
          </header>
          <div class="demo-banner">
            <span>${LG_ICONS('info', 13)} <strong>Sample Demonstration Data:</strong> Preloaded companies, suppliers, certifications, and scores are synthetic demo records — not verified external entities.</span>
            <span class="mono" style="color:#1d4ed8;font-weight:700;">SEE THE RISK · FIND THE ALTERNATIVE</span>
          </div>
          <main class="page-content">${viewHtml}</main>
        </div>
        ${bottomNavHtml}
      </div>
    `;
    if (window.LG_CHATBOT) {
      if (state.view === 'landing' || !state.user) LG_CHATBOT.hide();
      else LG_CHATBOT.setUserAndMount(state.user);
    }
  }

  /* ---------------- ACTIONS ---------------- */
  async function changeAiAnalystCompany(cid) {
    state.aiAnalystCompanyId = cid;
    try {
      state.cache.aiAnalyst = await LG_API.get(`/api/ai/analyst?company_id=${encodeURIComponent(cid)}`);
      render();
    } catch (e) { toast(e.message, 'error'); }
  }
  async function simulateFlagshipDisruption() {
    try {
      const res = await LG_API.post('/api/disruptions', {
        company_id: 'COMP-001',
        supplier_id: 'SUP-001',
        affected_materials: ['EV-Grade Silicon Electrical Steel'],
        severity: 'critical',
        estimated_duration_days: 28,
        reason: 'Simulated furnace outage & port congestion at Helios Alloy Forgings (Mumbai).',
      });
      state.cache.disruptionReport = res.report;
      state.compareIds = [];
      toast('Disruption simulated for Helios Alloy Forgings! Impact analyzed & alternatives ranked.', 'warning');
      await navigate('disruptions');
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  async function resetDemoScenario() {
    try {
      await LG_API.post('/api/disruptions/reset-demo', {});
      state.cache.disruptionReport = null;
      state.cache.disruptions = [];
      toast('Demo scenario reset to healthy baseline.', 'success');
      await navigate('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function loadDisruptionReport(did) {
    try {
      state.cache.disruptionReport = await LG_API.get(`/api/disruptions/${did}/report`);
      if (state.user.role !== 'supplier') {
        state.cache.commandCenter = await LG_API.get(`/api/disruptions/${did}/command-center`);
      }
      render();
      afterRender('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function resolveDisruption(did, altId) {
    try {
      await LG_API.post(`/api/disruptions/${did}/status`, { status: 'resolved', selected_alternative_id: altId || null });
      toast('Disruption marked resolved and recovery supply link activated!', 'success');
      state.cache.disruptionReport = await LG_API.get(`/api/disruptions/${did}/report`);
      state.cache.disruptions = (await LG_API.get('/api/disruptions')).disruptions;
      render();
      afterRender('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function findAltsFor(companyId, failedSupplierId, materialName, qty) {
    state.matchForm = { company_id: companyId, failed_supplier_id: failedSupplierId, material_name: materialName, required_qty: qty || 100, max_distance_km: '' };
    state.cache.matchResult = null;
    await navigate('alternatives');
  }

  async function runMatch() {
    state.matchForm = {
      company_id: document.getElementById('mf-company').value,
      material_name: document.getElementById('mf-material').value,
      failed_supplier_id: document.getElementById('mf-failed').value,
      required_qty: Number(document.getElementById('mf-qty').value) || 100,
      max_distance_km: document.getElementById('mf-dist').value || '',
    };
    try {
      state.cache.matchResult = await LG_API.post('/api/match', state.matchForm);
      state.compareIds = [];
      render();
      toast(`Found ${state.cache.matchResult.matches.length} compatible alternative supplier(s).`, 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  function toggleCompare(sid) {
    const idx = state.compareIds.indexOf(sid);
    if (idx >= 0) state.compareIds.splice(idx, 1);
    else if (state.compareIds.length < 4) state.compareIds.push(sid);
    else toast('Compare up to 4 suppliers side by side.', 'warning');
    render();
    if (state.view === 'disruptions') afterRender('disruptions');
  }

  function openCompareModal() {
    const pool = (state.view === 'disruptions' && state.cache.disruptionReport)
      ? state.cache.disruptionReport.alternatives
      : (state.cache.matchResult?.matches || []);
    const items = pool.filter((m) => state.compareIds.includes(m.supplier_id));
    openModal('Side-by-Side Supplier Comparison', LG_MATCHING.renderComparisonTable(items), `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Close</button>`, true);
  }

  /* ---------------- FILTERS ---------------- */
  async function applyCompanyFilters() {
    state.companyFilters = {
      q: document.getElementById('cf-q').value,
      industry: document.getElementById('cf-industry').value,
      verification_status: document.getElementById('cf-ver').value,
      max_distance_km: document.getElementById('cf-dist')?.value || '',
    };
    await loadViewData('companies'); render();
  }
  async function applySupplierFilters() {
    state.supplierFilters = {
      q: document.getElementById('sf-q').value,
      category: document.getElementById('sf-cat').value,
      operational_status: document.getElementById('sf-status').value,
      certification: document.getElementById('sf-cert').value,
      max_lead_time: document.getElementById('sf-lt').value,
      max_distance_km: document.getElementById('sf-dist')?.value || '',
    };
    await loadViewData('suppliers'); render();
  }
  async function updateGraphFilter() {
    state.graphCompanyId = document.getElementById('gf-company').value;
    state.graphShowAlts = document.getElementById('gf-alts').checked;
    await loadViewData('graph'); render(); afterRender('graph');
  }
  async function updateMapFilter() {
    state.mapCompanyId = document.getElementById('map-company').value;
    state.mapRadius = document.getElementById('map-radius').value;
    state.mapCluster = Boolean(document.getElementById('map-cluster')?.checked);
    afterRender('map');
  }
  function resetMapFilter() { state.mapCompanyId = ''; state.mapRadius = ''; state.mapCluster = false; render(); afterRender('map'); }

  /* ---------------- DETAIL MODALS ---------------- */
  async function openSupplierDetail(sid) {
    try {
      const d = await LG_API.get(`/api/suppliers/${sid}`);
      let evList = [];
      try { evList = (await LG_API.get(`/api/suppliers/${sid}/evidence`)).evidence || []; } catch {}
      const s = d.supplier;
      const c = d.criticality;
      const evHtml = `
        <div style="margin-top:8px;">
          <h4 style="font-size:13px;margin-bottom:6px;">Evidence & Verification Provenance (${evList.length})</h4>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Claim</th><th>Source</th><th>Status</th><th>Reviewer / Expiry</th>${state.user?.role === 'admin' ? '<th>Action</th>' : ''}</tr></thead>
            <tbody>
              ${evList.length ? evList.map((ev) => `<tr>
                <td class="text-xs"><strong>${esc(ev.claim_type.replace(/_/g, ' '))}:</strong> ${esc(ev.claim_text)}</td>
                <td class="text-xs text-muted">${esc(ev.source)}</td>
                <td>${window.LG_ENTERPRISE ? LG_ENTERPRISE.passportStatusBadge(ev.verification_status) : LG_VIEWS.statusBadge(ev.verification_status)}</td>
                <td class="text-xs text-muted">${esc(ev.verified_by || 'Unverified')}${ev.expiry_date ? `<br/>Exp: ${esc(ev.expiry_date)}` : ''}</td>
                ${state.user?.role === 'admin' ? `<td><button class="btn btn-success btn-sm" onclick="window.LG_APP.verifyEvidence('${esc(ev.id)}','verified','${esc(sid)}')">Verify</button> <button class="btn btn-danger btn-sm" onclick="window.LG_APP.verifyEvidence('${esc(ev.id)}','rejected','${esc(sid)}')">Reject</button></td>` : ''}
              </tr>`).join('') : `<tr><td colspan="${state.user?.role === 'admin' ? 5 : 4}" class="text-xs text-muted" style="padding:10px;">No evidence records attached yet.</td></tr>`}
            </tbody>
          </table></div>
        </div>
      `;
      const body = `
        <div class="stack" style="gap:14px;">
          <div class="row-between">
            <div>
              <div class="text-xs mono text-muted">${esc(s.supplier_code)} ${s.is_demo ? '· SAMPLE DEMO RECORD' : ''}</div>
              <h2 style="margin-top:2px;">${esc(s.name)}</h2>
              <div class="text-sm text-muted">${esc(s.industry)} · ${esc(s.location)}, ${esc(s.country)}</div>
            </div>
            <div class="row">${LG_VIEWS.statusBadge(s.operational_status)} ${LG_VIEWS.statusBadge(s.verification_status)}</div>
          </div>
          <p class="text-sm" style="margin:0;">${esc(s.description)}</p>
          <div class="grid-4">
            <div class="kpi"><div><div class="kpi-label">Criticality</div><div class="kpi-value" style="font-size:20px;">${c.criticality_score}</div><div class="kpi-sub">${esc(c.level)}</div></div></div>
            <div class="kpi"><div><div class="kpi-label">Spare Capacity</div><div class="kpi-value" style="font-size:20px;">${s.monthly_supply_capacity ?? 'N/A'}</div><div class="kpi-sub">${esc(s.capacity_unit)}</div></div></div>
            <div class="kpi"><div><div class="kpi-label">Inventory</div><div class="kpi-value" style="font-size:20px;">${s.available_inventory ?? 'N/A'}</div><div class="kpi-sub">Immediate stock</div></div></div>
            <div class="kpi"><div><div class="kpi-label">Lead Time</div><div class="kpi-value" style="font-size:20px;">${s.lead_time_days != null ? s.lead_time_days + 'd' : 'N/A'}</div><div class="kpi-sub">Reliability: ${s.reliability_score != null ? s.reliability_score + '%' : 'Unavailable'}</div></div></div>
          </div>
          <div><strong>Products:</strong> ${(s.products || []).map((p) => `<span class="badge badge-blue" style="margin:2px;">${esc(p)}</span>`).join(' ')}</div>
          <div><strong>Certifications:</strong> ${(s.certifications || []).length ? (s.certifications || []).map((x) => `<span class="badge badge-green" style="margin:2px;">${esc(x)}</span>`).join(' ') : '<em class="text-muted">Unavailable</em>'}</div>
          <div><strong>Technical Specifications:</strong> ${Object.entries(s.specifications || {}).map(([k, v]) => `<span class="badge badge-slate" style="margin:2px;">${esc(k)}: ${esc(v)}</span>`).join(' ') || '<em class="text-muted">Unavailable</em>'}</div>
          <div><strong>Dependent Companies (${d.relationships.length}):</strong> ${d.relationships.map((r) => `<span class="badge badge-navy" style="margin:2px;">${esc(r.company_name)} · ${r.dependency_pct}%</span>`).join(' ') || '<span class="text-muted text-sm">None linked yet</span>'}</div>
          <div class="text-xs text-muted">Contact: ${esc(s.contact_name)} · ${esc(s.contact_email)} · ${esc(s.contact_phone)}</div>
          ${evHtml}
        </div>
      `;
      openModal('Supplier Intelligence Profile', body, `
        <button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Close</button>
        ${state.user?.role !== 'supplier' ? `<button class="btn btn-primary" onclick="window.LG_APP.closeModal(); window.LG_APP.createPassport('${s.id}', '${esc(s.products[0] || '')}', '', '')">Open Recovery Passport</button>` : ''}
        <button class="btn btn-success" onclick="window.LG_APP.openEnquiryModal('${s.id}', '${esc(s.products[0] || '')}', '', 0, 100)">${LG_ICONS('send', 14)} Send Supply Enquiry</button>
      `, true);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function openCompanyDetail(cid) {
    try {
      const d = await LG_API.get(`/api/companies/${cid}`);
      const c = d.company;
      const body = `
        <div class="stack" style="gap:14px;">
          <div class="row-between">
            <div><div class="text-xs mono text-muted">${esc(c.company_code)} ${c.is_demo ? '· SAMPLE DEMO RECORD' : ''}</div><h2>${esc(c.name)}</h2><div class="text-sm text-muted">${esc(c.industry)} · ${esc(c.location)}</div></div>
            ${LG_VIEWS.statusBadge(c.verification_status)}
          </div>
          <p class="text-sm" style="margin:0;">${esc(c.description)}</p>
          <div class="alert alert-amber"><strong>Production Dependency:</strong> ${esc(c.production_dependency)}</div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>Supplier</th><th>Material</th><th>Volume</th><th>Dependency</th><th>Status</th></tr></thead>
            <tbody>${d.relationships.map((r) => `<tr><td><strong>${esc(r.supplier_name)}</strong></td><td>${esc(r.material_name)}</td><td>${r.supply_quantity_monthly} ${esc(r.unit)}</td><td>${r.dependency_pct}%</td><td>${LG_VIEWS.statusBadge(r.supplier_status)}</td></tr>`).join('')}</tbody>
          </table></div>
        </div>
      `;
      openModal('Company Profile & Dependencies', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Close</button>`, true);
    } catch (e) { toast(e.message, 'error'); }
  }

  /* ---------------- ENQUIRY & RESPONSE WORKFLOW ---------------- */
  function openEnquiryModal(supplierId, materialName, disruptionId, matchScore, qty = 100) {
    const body = `
      <form id="enq-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitEnquiry(event, '${supplierId}', '${disruptionId || ''}', ${matchScore || 0})">
        <div class="grid-2">
          <div class="field"><label>Material / Component</label><input class="input" name="material_name" value="${esc(materialName)}" required /></div>
          <div class="field"><label>Required Quantity</label><input class="input" type="number" name="required_quantity" value="${esc(qty)}" required /></div>
          <div class="field"><label>Unit</label><input class="input" name="unit" value="tons/mo" /></div>
          <div class="field"><label>Target Lead Time (days)</label><input class="input" type="number" name="target_lead_time_days" value="10" /></div>
        </div>
        <div class="field"><label>Procurement Enquiry Message</label><textarea class="textarea" name="message" required>Urgent replacement supply enquiry via LIFELINE GRAPH. Please confirm spare capacity, spec compatibility, and earliest dispatch date.</textarea></div>
      </form>
    `;
    openModal('Send Replacement Supply Enquiry', body, `
      <button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button>
      <button class="btn btn-success" type="submit" form="enq-form">${LG_ICONS('send', 14)} Send Enquiry</button>
    `);
  }

  async function submitEnquiry(ev, supplierId, disruptionId, matchScore) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/enquiries', {
        supplier_id: supplierId,
        disruption_id: disruptionId || null,
        company_id: state.user?.entity_id || 'COMP-001',
        material_name: fd.get('material_name'),
        required_quantity: Number(fd.get('required_quantity')),
        unit: fd.get('unit'),
        target_lead_time_days: Number(fd.get('target_lead_time_days')),
        message: fd.get('message'),
        match_score: matchScore || null,
      });
      closeModal();
      toast('Supply enquiry sent! Switch to the Supplier Portal to review & accept it.', 'success');
      if (disruptionId) await loadDisruptionReport(disruptionId);
      else { await loadViewData(state.view); render(); }
    } catch (e) { toast(e.message, 'error'); }
  }

  function openRespondModal(enqId) {
    const enq = (state.cache.myEnquiries || []).find((e) => e.id === enqId);
    if (!enq) return;
    const body = `
      <div class="stack" style="gap:12px;">
        <div class="alert alert-blue"><div><strong>${esc(enq.company_name)}</strong> requests <strong>${enq.required_quantity} ${esc(enq.unit)}</strong> of <strong>${esc(enq.material_name)}</strong> (target: ${enq.target_lead_time_days}d).<div class="text-xs" style="margin-top:4px;">${esc(enq.message)}</div></div></div>
        <form id="resp-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitEnquiryResponse(event, '${enqId}')">
          <div class="grid-3">
            <div class="field"><label>Response Action</label>
              <select class="select" name="status">
                <option value="accepted">Accept & Reserve Capacity</option>
                <option value="quoted">Send Quote / Allocation</option>
                <option value="active_supply">Confirm Active Supply (Resolve)</option>
                <option value="declined">Decline Request</option>
              </select>
            </div>
            <div class="field"><label>Quoted Lead Time (days)</label><input class="input" type="number" name="quoted_lead_time_days" value="6" /></div>
            <div class="field"><label>Allocated Capacity</label><input class="input" type="number" name="quoted_capacity" value="${enq.required_quantity}" /></div>
          </div>
          <div class="field"><label>Response Message</label><textarea class="textarea" name="supplier_response" required>Confirmed immediate emergency allocation from our Pune annealing line. Ready to dispatch within 6 days.</textarea></div>
        </form>
      </div>
    `;
    openModal('Respond to Company Supply Enquiry', body, `
      <button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button>
      <button class="btn btn-success" type="submit" form="resp-form">Submit Response</button>
    `);
  }

  async function submitEnquiryResponse(ev, enqId) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post(`/api/enquiries/${enqId}/respond`, {
        status: fd.get('status'),
        quoted_lead_time_days: Number(fd.get('quoted_lead_time_days')),
        quoted_capacity: Number(fd.get('quoted_capacity')),
        supplier_response: fd.get('supplier_response'),
      });
      closeModal();
      toast('Response sent! Company recovery tracker updated automatically.', 'success');
      await loadViewData('overview');
      render();
    } catch (e) { toast(e.message, 'error'); }
  }

  /* ---------------- REPORT DISRUPTION MODAL ---------------- */
  async function openReportDisruptionModal() {
    const companies = (await LG_API.get('/api/companies')).companies;
    const suppliers = (await LG_API.get('/api/suppliers')).suppliers;
    const body = `
      <form id="dis-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitDisruption(event)">
        <div class="grid-2">
          <div class="field"><label>Affected Company</label><select class="select" name="company_id">${companies.map((c) => `<option value="${c.id}" ${c.id === (state.user?.entity_id || 'COMP-001') ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select></div>
          <div class="field"><label>Unavailable / Failed Supplier</label><select class="select" name="supplier_id">${suppliers.map((s) => `<option value="${s.id}">${esc(s.name)} (${esc(s.material_category)})</option>`).join('')}</select></div>
          <div class="field"><label>Severity</label><select class="select" name="severity"><option value="critical">Critical</option><option value="high">High</option><option value="medium">Medium</option></select></div>
          <div class="field"><label>Est. Outage (days)</label><input class="input" type="number" name="estimated_duration_days" value="21" /></div>
        </div>
        <div class="field"><label>Disruption Cause / Notes</label><textarea class="textarea" name="reason" required>Supplier reported unplanned production shutdown and logistics halt.</textarea></div>
      </form>
    `;
    openModal('Report Supplier Disruption', body, `
      <button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button>
      <button class="btn btn-danger" type="submit" form="dis-form">Report & Analyze Impact</button>
    `);
  }

  async function submitDisruption(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      const res = await LG_API.post('/api/disruptions', {
        company_id: fd.get('company_id'),
        supplier_id: fd.get('supplier_id'),
        severity: fd.get('severity'),
        estimated_duration_days: Number(fd.get('estimated_duration_days')),
        reason: fd.get('reason'),
      });
      closeModal();
      state.cache.disruptionReport = res.report;
      toast('Disruption analyzed! Ranked alternative suppliers are ready.', 'warning');
      await navigate('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }

  /* ---------------- ADMIN FORMS (CREATE / EDIT / RELATIONSHIPS / IMPORT) ---------------- */
  function openCompanyFormModal() {
    const body = `
      <form id="comp-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitCompany(event)">
        <div class="field"><label>Company Name *</label><input class="input" name="name" required /></div>
        <div class="field"><label>Company ID / Code</label><input class="input" name="company_code" placeholder="CMP-NEW-01" /></div>
        <div class="field"><label>Industry</label><input class="input" name="industry" value="Automotive & EV" /></div>
        <div class="field"><label>Location</label><input class="input" name="location" value="Pune, India" /></div>
        <div class="field"><label>Country</label><input class="input" name="country" value="India" /></div>
        <div class="field"><label>Contact Name</label><input class="input" name="contact_name" placeholder="Procurement Lead" /></div>
        <div class="field"><label>Contact Email</label><input class="input" type="email" name="contact_email" placeholder="procurement@company.demo" /></div>
        <div class="field"><label>Contact Phone</label><input class="input" name="contact_phone" placeholder="+91 20 0000 0000" /></div>
        <div class="field"><label>Latitude</label><input class="input" type="number" step="any" name="latitude" value="18.5204" /></div>
        <div class="field"><label>Longitude</label><input class="input" type="number" step="any" name="longitude" value="73.8567" /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Business Description</label><input class="input" name="description" placeholder="Core manufacturing lines and output..." /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Required Raw Materials (comma separated)</label><input class="input" name="required_materials" placeholder="EV-Grade Silicon Electrical Steel, Copper Wire" /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Required Components (comma separated)</label><input class="input" name="required_components" placeholder="SiC Power Modules, Precision Hybrid Bearings" /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Production Dependency Notes</label><textarea class="textarea" name="production_dependency"></textarea></div>
      </form>
    `;
    openModal('Register New Company', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="comp-form">Register Company</button>`, true);
  }
  async function submitCompany(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/companies', Object.fromEntries(fd.entries()));
      closeModal(); toast('Company registered successfully.', 'success');
      await loadViewData('companies'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function openEditCompanyModal(cid) {
    try {
      const { company: c } = await LG_API.get(`/api/companies/${cid}`);
      const body = `
        <form id="edit-comp-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitEditCompany(event, '${esc(c.id)}')">
          <div class="field"><label>Company Name *</label><input class="input" name="name" value="${esc(c.name)}" required /></div>
          <div class="field"><label>Industry</label><input class="input" name="industry" value="${esc(c.industry)}" /></div>
          <div class="field"><label>Location</label><input class="input" name="location" value="${esc(c.location)}" /></div>
          <div class="field"><label>Country</label><input class="input" name="country" value="${esc(c.country || 'India')}" /></div>
          <div class="field"><label>Latitude</label><input class="input" type="number" step="any" name="latitude" value="${esc(c.latitude)}" /></div>
          <div class="field"><label>Longitude</label><input class="input" type="number" step="any" name="longitude" value="${esc(c.longitude)}" /></div>
          <div class="field"><label>Contact Name</label><input class="input" name="contact_name" value="${esc(c.contact_name || '')}" /></div>
          <div class="field"><label>Contact Email</label><input class="input" type="email" name="contact_email" value="${esc(c.contact_email || '')}" /></div>
          <div class="field" style="grid-column:1 / -1;"><label>Required Raw Materials (comma separated)</label><input class="input" name="required_materials" value="${esc((c.required_materials || []).join(', '))}" /></div>
          <div class="field" style="grid-column:1 / -1;"><label>Required Components (comma separated)</label><input class="input" name="required_components" value="${esc((c.required_components || []).join(', '))}" /></div>
          <div class="field" style="grid-column:1 / -1;"><label>Production Dependency</label><textarea class="textarea" name="production_dependency">${esc(c.production_dependency || '')}</textarea></div>
          <div class="field"><label>Verification Status</label><select class="select" name="verification_status"><option value="verified" ${c.verification_status === 'verified' ? 'selected' : ''}>Verified</option><option value="pending" ${c.verification_status === 'pending' ? 'selected' : ''}>Pending</option><option value="rejected" ${c.verification_status === 'rejected' ? 'selected' : ''}>Rejected</option></select></div>
        </form>
      `;
      openModal(`Edit Company — ${esc(c.name)}`, body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="edit-comp-form">Save Changes</button>`, true);
    } catch (e) { toast(e.message, 'error'); }
  }
  async function submitEditCompany(ev, cid) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.put(`/api/companies/${cid}`, Object.fromEntries(fd.entries()));
      closeModal(); toast('Company record updated.', 'success');
      await loadViewData('companies'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openSupplierFormModal() {
    const body = `
      <form id="sup-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitSupplier(event)">
        <div class="field"><label>Supplier Name *</label><input class="input" name="name" required /></div>
        <div class="field"><label>Supplier Code</label><input class="input" name="supplier_code" placeholder="SUP-NEW-01" /></div>
        <div class="field"><label>Material Category</label><input class="input" name="material_category" value="Electrical Steel" /></div>
        <div class="field"><label>Industry</label><input class="input" name="industry" value="Specialty Metallurgy" /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Products Supplied (comma separated) *</label><input class="input" name="products" placeholder="EV-Grade Silicon Electrical Steel, M19 Lamination Steel" required /></div>
        <div class="field"><label>Total Production Capacity</label><input class="input" type="number" name="production_capacity" value="500" /></div>
        <div class="field"><label>Monthly Spare Capacity</label><input class="input" type="number" name="monthly_supply_capacity" value="200" /></div>
        <div class="field"><label>Available Inventory</label><input class="input" type="number" name="available_inventory" value="90" /></div>
        <div class="field"><label>Lead Time (days)</label><input class="input" type="number" name="lead_time_days" value="8" /></div>
        <div class="field"><label>Delivery Radius (km)</label><input class="input" type="number" name="delivery_radius_km" value="1200" /></div>
        <div class="field"><label>Certifications (comma separated)</label><input class="input" name="certifications" value="ISO 9001, IATF 16949" /></div>
        <div class="field"><label>Location</label><input class="input" name="location" value="Pune, India" /></div>
        <div class="field"><label>Country</label><input class="input" name="country" value="India" /></div>
        <div class="field"><label>Latitude</label><input class="input" type="number" step="any" name="latitude" value="18.60" /></div>
        <div class="field"><label>Longitude</label><input class="input" type="number" step="any" name="longitude" value="73.81" /></div>
        <div class="field"><label>Contact Name</label><input class="input" name="contact_name" /></div>
        <div class="field"><label>Contact Email</label><input class="input" type="email" name="contact_email" /></div>
        <div class="field" style="grid-column:1 / -1;"><label>Technical Specifications (JSON)</label><input class="input mono" name="specifications" placeholder='{"grade":"M19","thickness":"0.27mm"}' /></div>
      </form>
    `;
    openModal('Register New Supplier', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="sup-form">Register Supplier</button>`, true);
  }
  async function submitSupplier(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/suppliers', Object.fromEntries(fd.entries()));
      closeModal(); toast('Supplier registered successfully.', 'success');
      await loadViewData('suppliers'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function openEditSupplierModal(sid) {
    try {
      const { supplier: s } = await LG_API.get(`/api/suppliers/${sid}`);
      const body = `
        <form id="edit-sup-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitEditSupplier(event, '${esc(s.id)}')">
          <div class="field"><label>Supplier Name *</label><input class="input" name="name" value="${esc(s.name)}" required /></div>
          <div class="field"><label>Material Category</label><input class="input" name="material_category" value="${esc(s.material_category)}" /></div>
          <div class="field"><label>Operational Status</label><select class="select" name="operational_status"><option value="active" ${s.operational_status === 'active' ? 'selected' : ''}>Active</option><option value="limited" ${s.operational_status === 'limited' ? 'selected' : ''}>Limited</option><option value="disrupted" ${s.operational_status === 'disrupted' ? 'selected' : ''}>Disrupted</option><option value="inactive" ${s.operational_status === 'inactive' ? 'selected' : ''}>Inactive</option></select></div>
          <div class="field"><label>Verification Status</label><select class="select" name="verification_status"><option value="verified" ${s.verification_status === 'verified' ? 'selected' : ''}>Verified</option><option value="pending" ${s.verification_status === 'pending' ? 'selected' : ''}>Pending</option><option value="rejected" ${s.verification_status === 'rejected' ? 'selected' : ''}>Rejected</option></select></div>
          <div class="field" style="grid-column:1 / -1;"><label>Products Supplied (comma separated)</label><input class="input" name="products" value="${esc((s.products || []).join(', '))}" /></div>
          <div class="field"><label>Monthly Spare Capacity</label><input class="input" type="number" name="monthly_supply_capacity" value="${esc(s.monthly_supply_capacity ?? '')}" /></div>
          <div class="field"><label>Available Inventory</label><input class="input" type="number" name="available_inventory" value="${esc(s.available_inventory ?? '')}" /></div>
          <div class="field"><label>Lead Time (days)</label><input class="input" type="number" name="lead_time_days" value="${esc(s.lead_time_days ?? '')}" /></div>
          <div class="field"><label>Delivery Radius (km)</label><input class="input" type="number" name="delivery_radius_km" value="${esc(s.delivery_radius_km ?? '')}" /></div>
          <div class="field"><label>Location</label><input class="input" name="location" value="${esc(s.location)}" /></div>
          <div class="field"><label>Certifications (comma separated)</label><input class="input" name="certifications" value="${esc((s.certifications || []).join(', '))}" /></div>
          <div class="field" style="grid-column:1 / -1;"><label>Technical Specifications (JSON)</label><textarea class="textarea mono" name="specifications" style="min-height:66px;">${esc(JSON.stringify(s.specifications || {}))}</textarea></div>
        </form>
      `;
      openModal(`Edit Supplier — ${esc(s.name)}`, body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="edit-sup-form">Save Changes</button>`, true);
    } catch (e) { toast(e.message, 'error'); }
  }
  async function submitEditSupplier(ev, sid) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.put(`/api/suppliers/${sid}`, Object.fromEntries(fd.entries()));
      closeModal(); toast('Supplier record updated.', 'success');
      await loadViewData('suppliers'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openRelationshipFormModal() {
    const companies = state.cache.companies || [];
    const suppliers = state.cache.suppliers || [];
    const body = `
      <form id="rel-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitRelationship(event)">
        <div class="field"><label>Company *</label><select class="select" name="company_id">${companies.map((c) => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></div>
        <div class="field"><label>Supplier *</label><select class="select" name="supplier_id">${suppliers.map((s) => `<option value="${esc(s.id)}">${esc(s.name)} (${esc(s.material_category)})</option>`).join('')}</select></div>
        <div class="field" style="grid-column:1 / -1;"><label>Material / Component Supplied *</label><input class="input" name="material_name" required placeholder="e.g. EV-Grade Silicon Electrical Steel" /></div>
        <div class="field"><label>Monthly Quantity</label><input class="input" type="number" name="supply_quantity_monthly" value="80" /></div>
        <div class="field"><label>Unit</label><input class="input" name="unit" value="tons/mo" /></div>
        <div class="field"><label>Dependency Share (%)</label><input class="input" type="number" min="1" max="100" name="dependency_pct" value="100" /></div>
        <div class="field"><label>Essentiality</label><select class="select" name="essentiality"><option value="critical">Critical</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></div>
      </form>
    `;
    openModal('Create Company–Supplier Relationship', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="rel-form">Create Relationship</button>`);
  }
  async function submitRelationship(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/relationships', Object.fromEntries(fd.entries()));
      closeModal(); toast('Relationship created.', 'success');
      await loadViewData('settings'); render();
    } catch (e) { toast(e.message, 'error'); }
  }
  async function deleteRelationship(rid) {
    if (!confirm('Remove this company–supplier relationship?')) return;
    try {
      await LG_API.del(`/api/relationships/${rid}`);
      toast('Relationship removed.', 'success');
      await loadViewData('settings'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openImportModal() {
    const sample = JSON.stringify([{ name: "Sahyadri Precision Alloys", material_category: "Electrical Steel", products: ["EV-Grade Silicon Electrical Steel"], location: "Aurangabad, India", country: "India", latitude: 19.8762, longitude: 75.3433, monthly_supply_capacity: 150, available_inventory: 60, lead_time_days: 9, certifications: ["ISO 9001"] }], null, 2);
    const body = `
      <div class="stack" style="gap:10px;">
        <div class="field"><label>Import Format</label><select class="select" id="import-format"><option value="json">JSON Array</option><option value="csv">CSV (header row required)</option></select></div>
        <div class="field"><label>Structured Supplier Payload</label><textarea class="textarea mono" id="import-json" style="min-height:200px;">${esc(sample)}</textarea></div>
      </div>
    `;
    openModal('Import Structured Supplier Data (JSON / CSV)', body,
      `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" onclick="window.LG_APP.submitImport()">Import Records</button>`);
  }
  async function submitImport() {
    try {
      const fmt = document.getElementById('import-format')?.value || 'json';
      const raw = document.getElementById('import-json').value;
      const payload = fmt === 'csv' ? { csv_text: raw } : { records: JSON.parse(raw) };
      const res = await LG_API.post('/api/admin/import/suppliers', payload);
      closeModal(); toast(`Imported ${res.imported} supplier record(s) (pending verification).`, 'success');
      await loadViewData('suppliers'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function verifyEntity(etype, id, status) {
    try {
      await LG_API.post(`/api/admin/verify/${etype}/${id}`, { status });
      toast(`Marked ${etype} as ${status}.`, 'success');
      await loadViewData(state.view); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteEntity(etype, id, name) {
    if (!confirm(`Delete ${etype} "${name}"? This action is logged.`)) return;
    try {
      await LG_API.del(`/api/${etype === 'company' ? 'companies' : 'suppliers'}/${id}`);
      toast(`Deleted ${etype} ${name}.`, 'success');
      await loadViewData(state.view); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function saveMySupplierProfile(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.put(`/api/suppliers/${state.user.entity_id || 'SUP-006'}`, Object.fromEntries(fd.entries()));
      toast('Supplier profile & live capacity updated!', 'success');
      await loadViewData('settings'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openWeightsModal() {
    const body = `
      <p class="text-sm text-muted" style="margin-top:0;">LIFELINE GRAPH ranks alternative suppliers using an explainable weighted scoring engine — never product name similarity alone. Missing fields are excluded from the denominator and flagged as <em>Unavailable</em>.</p>
      <table class="data-table">
        <thead><tr><th>Factor</th><th>Weight</th><th>Evaluation Rule</th></tr></thead>
        <tbody>
          <tr><td><strong>Product & Material Similarity</strong></td><td>25%</td><td>Exact, substring, token, and industrial synonym overlap</td></tr>
          <tr><td><strong>Technical Specifications</strong></td><td>20%</td><td>Grade, thickness, voltage, tolerance, and standard match</td></tr>
          <tr><td><strong>Production Capacity Coverage</strong></td><td>15%</td><td>Monthly spare capacity vs affected demand</td></tr>
          <tr><td><strong>Available Inventory Buffer</strong></td><td>10%</td><td>Immediate stock months-of-cover</td></tr>
          <tr><td><strong>Geographical Proximity</strong></td><td>12%</td><td>Great-circle Haversine distance & stated delivery radius</td></tr>
          <tr><td><strong>Delivery Lead Time</strong></td><td>8%</td><td>Shorter recovery turnaround prioritized</td></tr>
          <tr><td><strong>Certifications</strong></td><td>5%</td><td>Overlap with required ISO / IATF / AS9100 / ISO 13485 certs</td></tr>
          <tr><td><strong>Status & Reliability</strong></td><td>5%</td><td>Inactive/disrupted suppliers strictly penalized</td></tr>
        </tbody>
      </table>
    `;
    openModal('Alternative Supplier Matching Methodology', body, `<button class="btn btn-primary" onclick="window.LG_APP.closeModal()">Got It</button>`);
  }

  /* ---------------- AUTH MODAL (LOGIN, FORGOT PASSWORD, RESET, REGISTER) ---------------- */
  let lastAuthEmail = '';
  try { lastAuthEmail = localStorage.getItem('lg_last_email') || ''; } catch {}
  let resetState = { email: '', message: '', devCode: '' };

  function setAuthAlert(msg, type = 'red', extraHtml = '') {
    const box = document.getElementById('auth-inline-alert');
    if (!box) return;
    if (!msg) { box.innerHTML = ''; return; }
    box.innerHTML = `<div class="alert alert-${type} text-xs" style="padding:9px 12px;margin-bottom:4px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;"><span>${msg}</span>${extraHtml}</div>`;
  }

  function togglePwVisibility(inputId, btn) {
    const inp = document.getElementById(inputId);
    if (!inp) return;
    const isPw = inp.type === 'password';
    inp.type = isPw ? 'text' : 'password';
    if (btn) btn.textContent = isPw ? 'Hide' : 'Show';
  }

  function openAuthModal(tab = 'login', expectedRole = '') {
    const roleLabel = expectedRole ? ` — ${expectedRole.charAt(0).toUpperCase() + expectedRole.slice(1)} Portal` : '';
    const title = tab === 'login' ? `Sign In to LIFELINE GRAPH${roleLabel}`
      : tab === 'forgot' ? 'Reset Your Password'
      : 'Register Your Organization';
    const body = `
      <div class="tabs" style="margin:-20px -22px 16px;">
        <button class="tab ${tab === 'login' ? 'active' : ''}" onclick="window.LG_APP.openAuthModal('login', '${esc(expectedRole)}')">Sign In</button>
        <button class="tab ${tab === 'forgot' ? 'active' : ''}" onclick="window.LG_APP.openAuthModal('forgot', '${esc(expectedRole)}')">Forgot Password</button>
        <button class="tab ${tab === 'register' ? 'active' : ''}" onclick="window.LG_APP.openAuthModal('register')">Register</button>
      </div>
      <div id="auth-inline-alert"></div>
      ${tab === 'login' ? `
        <form id="login-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitLogin(event, '${esc(expectedRole)}')">
          <div class="field"><label>Account Email</label><input class="input" type="email" name="email" value="${esc(lastAuthEmail)}" placeholder="you@organization.com" required autocomplete="username" /></div>
          <div class="field">
            <div class="row-between" style="margin-bottom:4px;">
              <label style="margin:0;">Password</label>
              <button type="button" class="btn btn-ghost btn-sm" style="padding:0 4px;font-size:11px;color:var(--accent);" onclick="window.LG_APP.openAuthModal('forgot', '${esc(expectedRole)}')">Forgot password?</button>
            </div>
            <div style="display:flex;gap:6px;">
              <input class="input" id="login-pw" type="password" name="password" placeholder="Enter your password" required autocomplete="current-password" style="flex:1;" />
              <button type="button" class="btn btn-outline btn-sm" onclick="window.LG_APP.togglePwVisibility('login-pw', this)">Show</button>
            </div>
          </div>
          ${expectedRole ? `<div class="alert alert-blue text-xs" style="padding:9px 12px;"><span>Portal scope: <strong>${esc(expectedRole.toUpperCase())}</strong> accounts only.</span></div>` : `<div class="alert alert-blue text-xs" style="padding:9px 12px;"><span>Enter your registered email and password. Sessions are PBKDF2-SHA256 authenticated and role-isolated.</span></div>`}
          <button class="btn btn-primary" type="submit">Sign In${roleLabel}</button>
          <details style="margin-top:4px;border:1px solid var(--border-subtle);border-radius:8px;padding:8px 10px;background:rgba(15,23,42,0.55);">
            <summary class="text-xs" style="cursor:pointer;font-weight:700;color:var(--accent);">Sample Evaluation Accounts (Click to view emails)</summary>
            <div class="stack" style="gap:6px;margin-top:8px;">
              ${[
                ['admin', 'admin@lifelinegraph.demo', 'Admin Portal'],
                ['company', 'apex@lifelinegraph.demo', 'Company · Apex Motors'],
                ['company', 'meridian@lifelinegraph.demo', 'Company · Meridian Aero'],
                ['supplier', 'bharat@lifelinegraph.demo', 'Supplier · Bharat ElectroSteel'],
                ['supplier', 'helios@lifelinegraph.demo', 'Supplier · Helios Alloys'],
              ].map(([rl, em, lbl]) => `
                <div class="row-between" style="font-size:11.5px;gap:8px;padding:4px 6px;border-radius:6px;background:rgba(30,41,59,0.55);">
                  <div><strong style="color:#E2E8F0;">${lbl}</strong><div class="mono text-muted" style="font-size:10.5px;">${em}</div></div>
                  <button type="button" class="btn btn-outline btn-sm" style="padding:3px 8px;font-size:10.5px;" onclick="window.LG_APP.fillLoginEmail('${em}','${rl}')">Fill Email</button>
                </div>
              `).join('')}
              <div class="text-xs text-muted">Passwords are not stored in frontend code. Refer to your evaluation sheet, GitHub README, or Render Environment settings.</div>
            </div>
          </details>
        </form>
      ` : tab === 'forgot' ? `
        <div class="stack" style="gap:14px;">
          <form class="stack" style="gap:10px;" onsubmit="window.LG_APP.submitForgotPassword(event)">
            <div class="field"><label>Step 1 — Account Email</label><input class="input" type="email" name="email" value="${esc(resetState.email || lastAuthEmail)}" placeholder="you@organization.com" required autocomplete="username" /></div>
            <button class="btn btn-outline" type="submit">Request One-Time Reset Code</button>
          </form>
          ${resetState.message ? `
            <div class="alert alert-blue text-xs" style="padding:10px 12px;">
              <div>${esc(resetState.message)}${resetState.devCode ? `<div style="margin-top:6px;"><strong>Local Preview Code:</strong> <code class="inline-code" style="font-size:13px;color:#34D399;user-select:all;">${esc(resetState.devCode)}</code></div>` : ''}</div>
            </div>
          ` : ''}
          <form class="stack" style="gap:10px;padding-top:10px;border-top:1px solid var(--border-subtle);" onsubmit="window.LG_APP.submitResetPassword(event)">
            <input type="hidden" name="email" value="${esc(resetState.email || lastAuthEmail)}" />
            <div class="field"><label>Step 2 — Reset Code (15 min expiry)</label><input class="input mono" name="token" value="${esc(resetState.devCode || '')}" placeholder="e.g. A1B2-C3D4" required /></div>
            <div class="field">
              <label>New Password (min 8 chars)</label>
              <div style="display:flex;gap:6px;">
                <input class="input" id="reset-pw" type="password" name="new_password" minlength="8" placeholder="Create a strong password" required autocomplete="new-password" style="flex:1;" />
                <button type="button" class="btn btn-outline btn-sm" onclick="window.LG_APP.togglePwVisibility('reset-pw', this)">Show</button>
              </div>
            </div>
            <button class="btn btn-success" type="submit">Reset Password &amp; Revoke Old Sessions</button>
          </form>
        </div>
      ` : `
        <form id="reg-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitRegister(event)">
          <div class="field"><label>Account Type</label><select class="select" name="role"><option value="company">Manufacturing Company</option><option value="supplier">Supplier</option></select></div>
          <div class="field"><label>Full Name *</label><input class="input" name="full_name" required /></div>
          <div class="field"><label>Organization Name *</label><input class="input" name="org_name" required /></div>
          <div class="field"><label>Industry</label><input class="input" name="industry" value="Manufacturing" /></div>
          <div class="field"><label>Email *</label><input class="input" type="email" name="email" required autocomplete="username" /></div>
          <div class="field">
            <label>Password (min 8 chars) *</label>
            <div style="display:flex;gap:6px;">
              <input class="input" id="reg-pw" type="password" name="password" minlength="8" required autocomplete="new-password" style="flex:1;" />
              <button type="button" class="btn btn-outline btn-sm" onclick="window.LG_APP.togglePwVisibility('reg-pw', this)">Show</button>
            </div>
          </div>
          <div class="field"><label>Location</label><input class="input" name="location" value="Pune, India" /></div>
          <div class="field"><label>Materials / Products</label><input class="input" name="required_materials" placeholder="Comma separated" /></div>
          <button class="btn btn-success" type="submit" style="grid-column:1 / -1;">Create Account &amp; Enter Portal</button>
        </form>
      `}
    `;
    openModal(title, body);
  }

  async function submitLogin(ev, expectedRole = '') {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const email = String(fd.get('email') || '').trim().toLowerCase();
    const password = String(fd.get('password') || '');
    setAuthAlert('');
    try {
      const payload = { email, password };
      if (expectedRole) payload.expected_role = expectedRole;
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        const switchBtn = data.actual_role
          ? `<button type="button" class="btn btn-outline btn-sm" onclick="window.LG_APP.openAuthModal('login', '${esc(data.actual_role)}')">Open ${esc(data.actual_role.charAt(0).toUpperCase() + data.actual_role.slice(1))} Sign In</button>`
          : '';
        setAuthAlert(esc(data.error || 'Sign-in failed.'), 'red', switchBtn);
        return;
      }
      lastAuthEmail = email;
      try { localStorage.setItem('lg_last_email', email); } catch {}
      LG_API.setToken(data.token);
      state.user = data.user;
      closeModal();
      state.view = 'overview';
      state.cache.disruptionReport = null;
      await loadViewData('overview');
      render();
      toast(`Welcome back, ${data.user.full_name}`, 'success');
    } catch (e) { setAuthAlert(esc(e.message), 'red'); }
  }

  async function submitForgotPassword(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const email = String(fd.get('email') || '').trim().toLowerCase();
    setAuthAlert('');
    try {
      const res = await LG_API.post('/api/auth/forgot-password', { email });
      resetState = { email, message: res.message, devCode: res.dev_preview_code || '' };
      lastAuthEmail = email;
      openAuthModal('forgot');
    } catch (e) { setAuthAlert(esc(e.message), 'red'); }
  }

  async function submitResetPassword(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const email = String(fd.get('email') || resetState.email || lastAuthEmail).trim().toLowerCase();
    const token = String(fd.get('token') || '').trim();
    const new_password = String(fd.get('new_password') || '');
    setAuthAlert('');
    try {
      const res = await LG_API.post('/api/auth/reset-password', { email, token, new_password });
      resetState = { email: '', message: '', devCode: '' };
      lastAuthEmail = email;
      openAuthModal('login');
      setAuthAlert(esc(res.message || 'Password reset complete! Please sign in.'), 'green');
    } catch (e) { setAuthAlert(esc(e.message), 'red'); }
  }

  function openAdminResetPwModal(uid, email) {
    const body = `
      <form id="admin-rst-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitAdminResetPw(event, '${esc(uid)}')">
        <div class="alert alert-amber text-xs"><span>Resetting password for <strong>${esc(email)}</strong> will immediately revoke all active sessions for that account.</span></div>
        <div class="field">
          <label>New Temporary Password (min 8 chars)</label>
          <div style="display:flex;gap:6px;">
            <input class="input" id="admin-rst-pw" type="password" name="new_password" minlength="8" required style="flex:1;" />
            <button type="button" class="btn btn-outline btn-sm" onclick="window.LG_APP.togglePwVisibility('admin-rst-pw', this)">Show</button>
          </div>
        </div>
      </form>
    `;
    openModal('Admin Password Reset', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-danger" type="submit" form="admin-rst-form">Reset Password</button>`);
  }
  async function submitAdminResetPw(ev, uid) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      const res = await LG_API.post('/api/admin/reset-user-password', { user_id: uid, new_password: fd.get('new_password') });
      closeModal(); toast(res.message || 'Password reset.', 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function submitChangePassword(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      const res = await LG_API.post('/api/auth/change-password', {
        current_password: fd.get('current_password'),
        new_password: fd.get('new_password'),
      });
      ev.target.reset();
      toast(res.message || 'Password updated successfully.', 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function downloadExport(url, filename) {
    try {
      await LG_API.download(url, filename);
      toast(`Downloaded ${filename}`, 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function submitRegister(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const data = Object.fromEntries(fd.entries());
    data.products = data.required_materials;
    setAuthAlert('');
    try {
      const res = await LG_API.post('/api/auth/register', data);
      lastAuthEmail = String(data.email || '').trim().toLowerCase();
      try { localStorage.setItem('lg_last_email', lastAuthEmail); } catch {}
      LG_API.setToken(res.token);
      state.user = res.user;
      closeModal();
      state.view = 'overview';
      await loadViewData('overview');
      render();
      toast('Account registered! Organization is marked Pending Verification for admin review.', 'success');
    } catch (e) { setAuthAlert(esc(e.message), 'red'); }
  }

  /* ---------------- ENTERPRISE ACTIONS: DEPENDENCY, SIMULATOR, PASSPORT, EVIDENCE, CAPACITY, COMMAND CENTER ---------------- */
  async function changeDepTarget() {
    const tEl = document.getElementById('dep-type');
    const iEl = document.getElementById('dep-id');
    const nextType = tEl ? tEl.value : 'supplier';
    if (nextType !== state.depType) {
      state.depType = nextType;
      state.depId = nextType === 'company' ? (state.user.role === 'company' ? state.user.entity_id : (state.cache.companies[0]?.id || 'COMP-001')) : (state.cache.suppliers[0]?.id || 'SUP-001');
    } else if (iEl) {
      state.depId = iEl.value;
    }
    try {
      state.cache.dependencyIntel = await LG_API.get(`/api/dependencies/${state.depType}/${state.depId}`);
      render();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function submitSimulation(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      const res = await LG_API.post('/api/simulations/run', Object.fromEntries(fd.entries()));
      state.cache.latestSimulation = res;
      state.cache.simulations = (await LG_API.get('/api/simulations')).simulations || [];
      render();
      toast('Hypothetical disruption simulation completed and saved.', 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function promoteSimulation(simId) {
    try {
      const res = await LG_API.post(`/api/simulations/${simId}/promote`, {});
      toast(`Promoted to active Disruption Case ${res.disruption_id} with Recovery Checklist.`, 'success');
      await navigate('disruptions');
      await loadDisruptionReport(res.disruption_id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function createPassport(candSid, materialName, failedSid, disId) {
    try {
      await LG_API.post('/api/recovery-passports', {
        candidate_supplier_id: candSid,
        material_name: materialName,
        failed_supplier_id: failedSid || null,
        disruption_id: disId || null,
      });
      toast('Lifeline Recovery Passport created (status: candidate found).', 'success');
      await navigate('recovery_passports');
    } catch (e) { toast(e.message, 'error'); }
  }

  function openCreatePassportModal() {
    const sups = state.cache.suppliers || [];
    const body = `
      <form id="lrp-create-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitCreatePassport(event)">
        <div class="field"><label>Candidate Alternative Supplier *</label><select class="select" name="candidate_supplier_id">${sups.map((s) => `<option value="${esc(s.id)}">${esc(s.name)} (${esc(s.material_category)})</option>`).join('')}</select></div>
        <div class="field"><label>Material / Component *</label><input class="input" name="material_name" placeholder="e.g. EV-Grade Silicon Electrical Steel" required /></div>
        <div class="field"><label>Replacing Failed Supplier (optional)</label><select class="select" name="failed_supplier_id"><option value="">None / Dual-source qualification</option>${sups.map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('')}</select></div>
        <div class="field"><label>Qualification Rationale</label><textarea class="textarea" name="rationale" placeholder="Why this candidate is being evaluated..."></textarea></div>
      </form>
    `;
    openModal('New Lifeline Recovery Passport', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="lrp-create-form">Open Passport</button>`);
  }
  async function submitCreatePassport(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/recovery-passports', Object.fromEntries(fd.entries()));
      closeModal(); toast('Recovery Passport opened.', 'success');
      await loadViewData('recovery_passports'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openUpdatePassportModal(pid) {
    const p = (state.cache.passports || []).find((x) => x.id === pid);
    if (!p) return;
    const isSup = state.user.role === 'supplier';
    const opts = (val, choices) => choices.map(([k, l]) => `<option value="${k}" ${val === k ? 'selected' : ''}>${l}</option>`).join('');
    const body = `
      <form id="lrp-upd-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitUpdatePassport(event, '${esc(pid)}')">
        ${!isSup ? `<div class="field" style="grid-column:1/-1;"><label>Overall Status</label><select class="select" name="overall_status">${opts(p.overall_status, [['candidate_found','Candidate found'],['technical_fit_pending','Technical fit pending'],['technical_fit_confirmed','Technical fit confirmed'],['documentation_pending','Documentation pending'],['capacity_unverified','Capacity unverified'],['capacity_confirmed','Capacity confirmed'],['commercial_review_pending','Commercial review pending'],['buyer_approved','Buyer approved'],['not_suitable','Not suitable']])}</select></div>` : ''}
        ${!isSup ? `<div class="field"><label>Technical Spec</label><select class="select" name="tech_spec_status">${opts(p.tech_spec_status, [['technical_fit_pending','Pending'],['technical_fit_confirmed','Confirmed'],['not_suitable','Failed']])}</select></div>` : ''}
        ${!isSup ? `<div class="field"><label>Certifications</label><select class="select" name="certification_status">${opts(p.certification_status, [['documentation_pending','Pending'],['verified','Verified'],['not_suitable','Missing']])}</select></div>` : ''}
        <div class="field"><label>Available Capacity Gate</label><select class="select" name="available_capacity_status">${opts(p.available_capacity_status, [['capacity_unverified','Unverified'],['capacity_confirmed','Confirmed'],['not_suitable','Insufficient']])}</select></div>
        <div class="field"><label>Confirmed Capacity (${esc(p.unit)})</label><input class="input" type="number" name="confirmed_capacity" value="${esc(p.confirmed_capacity ?? '')}" /></div>
        <div class="field"><label>Quoted Lead Time (days)</label><input class="input" type="number" name="quoted_lead_time_days" value="${esc(p.quoted_lead_time_days ?? '')}" /></div>
        <div class="field"><label>MOQ</label><input class="input" type="number" name="moq_value" value="${esc(p.moq_value ?? '')}" /></div>
        ${!isSup ? `<div class="field"><label>Commercial Gate</label><select class="select" name="commercial_status">${opts(p.commercial_status, [['commercial_review_pending','Review pending'],['verified','Approved'],['not_suitable','Rejected']])}</select></div>` : ''}
        ${!isSup ? `<div class="field"><label>Buyer Approval</label><select class="select" name="buyer_approval_status">${opts(p.buyer_approval_status, [['pending','Pending'],['buyer_approved','Approved'],['not_suitable','Rejected']])}</select></div>` : ''}
        <div class="field" style="grid-column:1/-1;"><label>Commercial Terms</label><input class="input" name="commercial_terms" value="${esc(p.commercial_terms || '')}" placeholder="Unit price, payment terms, Incoterms..." /></div>
        ${!isSup ? `<div class="field" style="grid-column:1/-1;"><label>Assessment Rationale</label><textarea class="textarea" name="rationale">${esc(p.rationale || '')}</textarea></div>` : ''}
      </form>
    `;
    openModal(`Update Recovery Passport — ${esc(p.candidate_supplier_name)}`, body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="lrp-upd-form">Save Evaluation</button>`, true);
  }
  async function submitUpdatePassport(ev, pid) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.put(`/api/recovery-passports/${pid}`, Object.fromEntries(fd.entries()));
      closeModal(); toast('Recovery Passport updated & logged.', 'success');
      await loadViewData('recovery_passports'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openPublishCapacityModal() {
    const sups = state.cache.suppliers || [];
    const body = `
      <form id="cap-form" class="grid-2" style="gap:12px;" onsubmit="window.LG_APP.submitPublishCapacity(event)">
        ${state.user.role === 'admin' ? `<div class="field" style="grid-column:1/-1;"><label>Supplier</label><select class="select" name="supplier_id">${sups.map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('')}</select></div>` : ''}
        <div class="field" style="grid-column:1/-1;"><label>Component / Material *</label><input class="input" name="component_name" required placeholder="e.g. EV-Grade Silicon Electrical Steel" /></div>
        <div class="field"><label>Stated Available Capacity</label><input class="input" type="number" name="stated_capacity" required /></div>
        <div class="field"><label>Unit</label><input class="input" name="unit" value="tons/mo" /></div>
        <div class="field"><label>MOQ</label><input class="input" type="number" name="moq" value="20" /></div>
        <div class="field"><label>Lead Time (days)</label><input class="input" type="number" name="lead_time_days" value="10" /></div>
        <div class="field"><label>Visibility</label><select class="select" name="visibility"><option value="network">Authorized Network</option><option value="private">Private (Self/Admin only)</option></select></div>
        <div class="field"><label>Notes</label><input class="input" name="notes" placeholder="Line window / conditions" /></div>
      </form>
    `;
    openModal('Publish Capacity Offer (Marked Unverified)', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="cap-form">Publish Offer</button>`);
  }
  async function submitPublishCapacity(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post('/api/capacity-exchange', Object.fromEntries(fd.entries()));
      closeModal(); toast('Capacity offer published (unverified until buyer confirms).', 'success');
      await loadViewData('capacity_exchange'); render();
    } catch (e) { toast(e.message, 'error'); }
  }
  async function deleteCapacityOffer(oid) {
    if (!confirm('Remove this capacity offer?')) return;
    try {
      await LG_API.del(`/api/capacity-exchange/${oid}`);
      toast('Capacity offer removed.', 'success');
      await loadViewData('capacity_exchange'); render();
    } catch (e) { toast(e.message, 'error'); }
  }

  function openAddTaskModal(did) {
    const body = `
      <form id="task-form" class="stack" style="gap:12px;" onsubmit="window.LG_APP.submitAddTask(event, '${esc(did)}')">
        <div class="field"><label>Task Title *</label><input class="input" name="title" required placeholder="e.g. Confirm emergency freight slot" /></div>
        <div class="grid-2">
          <div class="field"><label>Owner</label><input class="input" name="owner_name" value="${esc(state.user.full_name)}" /></div>
          <div class="field"><label>Priority</label><select class="select" name="priority"><option value="critical">Critical</option><option value="high">High</option><option value="medium" selected>Medium</option><option value="low">Low</option></select></div>
        </div>
      </form>
    `;
    openModal('Add Recovery Action Task', body, `<button class="btn btn-outline" onclick="window.LG_APP.closeModal()">Cancel</button><button class="btn btn-primary" type="submit" form="task-form">Add Task</button>`);
  }
  async function submitAddTask(ev, did) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await LG_API.post(`/api/disruptions/${did}/tasks`, Object.fromEntries(fd.entries()));
      closeModal(); toast('Task added to Recovery Command Center.', 'success');
      state.cache.commandCenter = await LG_API.get(`/api/disruptions/${did}/command-center`);
      render(); afterRender('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }
  async function updateTaskStatus(tid, did, status) {
    try {
      await LG_API.put(`/api/tasks/${tid}`, { status });
      state.cache.commandCenter = await LG_API.get(`/api/disruptions/${did}/command-center`);
      render(); afterRender('disruptions');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function verifyEvidence(evId, status, sid) {
    try {
      await LG_API.put(`/api/evidence/${evId}`, { verification_status: status });
      toast(`Evidence marked ${status}.`, 'success');
      openSupplierDetail(sid);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function globalSearch(ev) {
    ev.preventDefault();
    const q = (document.getElementById('global-search-input')?.value || '').trim();
    if (!q) return;
    state.supplierFilters.q = q;
    await navigate('suppliers');
  }

  async function submitBlastRadius(ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const body = {
      scenario_type: fd.get('scenario_type') || 'single_supplier',
      target_supplier_id: fd.get('target_supplier_id') || '',
      target_supplier_ids: fd.get('target_supplier_ids')
        ? String(fd.get('target_supplier_ids')).split(',').map((s) => s.trim()).filter(Boolean)
        : (fd.get('target_supplier_id') ? [fd.get('target_supplier_id')] : []),
      geo_country: fd.get('geo_country') || '',
      target_material: fd.get('target_material') || '',
      lead_time_threshold_days: Number(fd.get('lead_time_threshold_days') || 18),
      severity_pct: Number(fd.get('severity_pct') || 100),
      delay_days: Number(fd.get('delay_days') || 21),
      save_run: true,
    };
    try {
      const res = await LG_API.post('/api/blast-radius/simulate', body);
      state.cache.blastRadius = res;
      const sr = await LG_API.get('/api/simulations');
      state.cache.simulations = sr.simulations || [];
      toast(`Blast-Radius complete: ${res.state_counts.affected} affected, ${res.state_counts.investigate} to investigate.`, 'warning');
      render();
    } catch (e) { toast(e.message, 'error'); }
  }

  document.addEventListener('DOMContentLoaded', boot);

  function fillLoginEmail(email, role) {
    lastAuthEmail = email;
    openAuthModal('login', role);
    setTimeout(() => {
      const pw = document.getElementById('login-pw');
      if (pw) pw.focus();
    }, 30);
  }

  return {
    navigate, logout,
    toggleSidebar, closeSidebar, fillLoginEmail,
    closeModal, openAuthModal, submitLogin, submitRegister,
    simulateFlagshipDisruption, resetDemoScenario, loadDisruptionReport, resolveDisruption,
    findAltsFor, runMatch, toggleCompare, clearCompare: () => { state.compareIds = []; render(); }, openCompareModal,
    applyCompanyFilters, applySupplierFilters, updateGraphFilter, updateMapFilter, resetMapFilter,
    openSupplierDetail, openCompanyDetail,
    openEnquiryModal, submitEnquiry, openRespondModal, submitEnquiryResponse,
    openReportDisruptionModal, submitDisruption,
    openCompanyFormModal, submitCompany, openEditCompanyModal, submitEditCompany,
    openSupplierFormModal, submitSupplier, openEditSupplierModal, submitEditSupplier,
    openRelationshipFormModal, submitRelationship, deleteRelationship,
    openImportModal, submitImport, verifyEntity, deleteEntity, saveMySupplierProfile, openWeightsModal,
    submitChangePassword, downloadExport, changeAiAnalystCompany,
    changeDepTarget, submitSimulation, promoteSimulation,
    createPassport, openCreatePassportModal, submitCreatePassport, openUpdatePassportModal, submitUpdatePassport,
    openPublishCapacityModal, submitPublishCapacity, deleteCapacityOffer,
    openAddTaskModal, submitAddTask, updateTaskStatus, verifyEvidence,
    globalSearch, submitBlastRadius,
    togglePwVisibility, submitForgotPassword, submitResetPassword, openAdminResetPwModal, submitAdminResetPw,
  };
})();
