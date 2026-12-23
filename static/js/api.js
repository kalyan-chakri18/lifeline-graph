/* REST API Client for LIFELINE GRAPH */
window.LG_API = (function () {
  const TOKEN_KEY = 'lifeline_graph_token';

  const REQUEST_TIMEOUT_MS = 15000;
  const inflightGets = new Map();

  function getToken() {
    try { return localStorage.getItem(TOKEN_KEY) || ''; } catch { return ''; }
  }
  function setToken(token) {
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token);
      else localStorage.removeItem(TOKEN_KEY);
    } catch {}
  }

  async function _fetchWithTimeout(url, init, timeoutMs = REQUEST_TIMEOUT_MS) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
      return await fetch(url, Object.assign({}, init, { signal: ctrl.signal }));
    } catch (err) {
      if (err && err.name === 'AbortError') {
        throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)}s. Please retry.`);
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }
  }

  async function request(path, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    // Deduplicate concurrent identical GET requests so UI never piles up duplicate calls
    const dedupeKey = method === 'GET' ? `${token}:${path}` : null;
    if (dedupeKey && inflightGets.has(dedupeKey)) {
      return inflightGets.get(dedupeKey);
    }

    const exec = async () => {
      let lastErr = null;
      const maxAttempts = method === 'GET' ? 2 : 1;
      for (let attempt = 0; attempt < maxAttempts; attempt++) {
        try {
          const res = await _fetchWithTimeout(path, {
            method,
            headers,
            body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
          });
          if (method === 'GET' && attempt === 0 && (res.status === 502 || res.status === 503 || res.status === 504)) {
            await new Promise((r) => setTimeout(r, 400));
            continue;
          }
          const contentType = res.headers.get('content-type') || '';
          const payload = contentType.includes('application/json') ? await res.json() : await res.text();
          if (!res.ok) {
            const msg = (payload && payload.error) ? payload.error : `Request failed (${res.status})`;
            throw new Error(msg);
          }
          return payload;
        } catch (err) {
          lastErr = err;
          if (method === 'GET' && attempt === 0 && !String(err.message || '').includes('timed out')) {
            await new Promise((r) => setTimeout(r, 400));
            continue;
          }
          throw err;
        }
      }
      throw lastErr;
    };

    const p = exec();
    if (dedupeKey) {
      inflightGets.set(dedupeKey, p);
      p.finally(() => inflightGets.delete(dedupeKey));
    }
    return p;
  }

  async function download(path, filename) {
    const headers = {};
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const res = await _fetchWithTimeout(path, { method: 'GET', headers }, 30000);
    if (!res.ok) {
      let msg = `Download failed (${res.status})`;
      try { const j = await res.json(); if (j && j.error) msg = j.error; } catch {}
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return {
    getToken,
    setToken,
    get: (p) => request(p),
    post: (p, body) => request(p, { method: 'POST', body }),
    put: (p, body) => request(p, { method: 'PUT', body }),
    patch: (p, body) => request(p, { method: 'PATCH', body }),
    del: (p) => request(p, { method: 'DELETE' }),
    download,
  };
})();
