/* Floating Context-Aware AI Chatbot Widget for LIFELINE GRAPH */
window.LG_CHATBOT = (function () {
  let isOpen = false;
  let sending = false;
  let messages = [];

  function esc(s) {
    return String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatReply(text) {
    // Safe markdown subset AFTER escaping HTML
    let safe = esc(text);
    safe = safe.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    safe = safe.replace(/\*(.+?)\*/g, '<em>$1</em>');
    safe = safe.replace(/\n/g, '<br/>');
    return safe;
  }

  function ensureContainer() {
    let host = document.getElementById('lg-chatbot-root');
    if (!host) {
      host = document.createElement('div');
      host.id = 'lg-chatbot-root';
      document.body.appendChild(host);
    }
    return host;
  }

  function hide() {
    const host = document.getElementById('lg-chatbot-root');
    if (host) host.innerHTML = '';
    isOpen = false;
  }

  function resetMessages() {
    messages = [];
  }

  function mount(user) {
    if (!user) { hide(); return; }
    if (!messages.length) {
      const rolePrompts = user.role === 'supplier'
        ? ['Show my incoming enquiries', 'Find companies within 500 km', 'Show network stats']
        : ['Analyze my biggest risks', 'Find alternatives for Silicon Electrical Steel', 'Find suppliers within 500 km', 'Show network stats'];
      messages.push({
        sender: 'bot',
        text: `Hi **${user.full_name}**! I'm **LIFELINE AI**, your live supply-chain assistant.\nAsk me about risks, backup suppliers, distances, certifications, disruptions, or enquiries.`,
        actions: user.role === 'supplier'
          ? [{ label: 'View Overview', view: 'overview' }]
          : [{ label: 'Open AI Analyst', view: 'ai_analyst' }, { label: 'Find Alternative Suppliers', view: 'alternatives' }],
        suggestions: rolePrompts,
      });
    }
    render(user);
  }

  function render(user) {
    const host = ensureContainer();
    if (!user) { host.innerHTML = ''; return; }

    const lastBot = [...messages].reverse().find((m) => m.sender === 'bot');
    const suggestions = (lastBot && lastBot.suggestions) || [];

    const msgsHtml = messages.map((m) => `
      <div class="chat-msg ${m.sender === 'user' ? 'user' : 'bot'}">
        <div class="chat-bubble">${m.sender === 'bot' ? formatReply(m.text) : esc(m.text)}</div>
        ${(m.actions && m.actions.length) ? `
          <div class="chat-actions">
            ${m.actions.map((a) => `<button class="chat-action-btn" onclick="window.LG_APP.navigate('${esc(a.view)}')">${esc(a.label)} →</button>`).join('')}
          </div>` : ''}
      </div>
    `).join('') + (sending ? `<div class="chat-msg bot"><div class="chat-bubble chat-typing"><span></span><span></span><span></span></div></div>` : '');

    host.innerHTML = `
      ${isOpen ? `
        <div class="chat-drawer" role="dialog" aria-label="LIFELINE AI Assistant">
          <div class="chat-header">
            <div style="display:flex;align-items:center;gap:10px;">
              <div class="chat-avatar">${LG_ICONS('sparkles', 16)}</div>
              <div>
                <div style="font-weight:700;font-size:13.5px;color:#fff;">LIFELINE AI Assistant</div>
                <div style="font-size:10.5px;color:#93c5fd;">Live Registry · ${esc(user.role.toUpperCase())} Scope</div>
              </div>
            </div>
            <div style="display:flex;gap:4px;">
              <button class="chat-icon-btn" title="Clear chat" onclick="window.LG_CHATBOT.clear()">${LG_ICONS('refresh', 14)}</button>
              <button class="chat-icon-btn" title="Close" onclick="window.LG_CHATBOT.toggle()">${LG_ICONS('x', 16)}</button>
            </div>
          </div>
          <div class="chat-body" id="lg-chat-body">${msgsHtml}</div>
          ${suggestions.length ? `
            <div class="chat-chips">
              ${suggestions.map((s) => `<button class="chat-chip" onclick="window.LG_CHATBOT.sendQuick('${esc(s)}')">${esc(s)}</button>`).join('')}
            </div>` : ''}
          <form class="chat-input-row" onsubmit="window.LG_CHATBOT.submit(event)">
            <input id="lg-chat-input" class="input" type="text" placeholder="Ask about risks, suppliers, distance, ISO…" autocomplete="off" ${sending ? 'disabled' : ''} />
            <button class="btn btn-primary btn-sm" type="submit" ${sending ? 'disabled' : ''}>${LG_ICONS('send', 14)}</button>
          </form>
        </div>
      ` : ''}
      <button class="chat-fab" onclick="window.LG_CHATBOT.toggle()" aria-label="Open LIFELINE AI Assistant">
        ${isOpen ? LG_ICONS('x', 20) : LG_ICONS('sparkles', 20)}
        ${!isOpen ? '<span>AI Assistant</span>' : ''}
      </button>
    `;

    if (isOpen) {
      const body = document.getElementById('lg-chat-body');
      if (body) body.scrollTop = body.scrollHeight;
      const inp = document.getElementById('lg-chat-input');
      if (inp && !sending) setTimeout(() => inp.focus(), 40);
    }
  }

  let currentUser = null;
  function setUserAndMount(user) {
    if (!currentUser || !user || currentUser.id !== user.id) {
      messages = [];
    }
    currentUser = user;
    mount(user);
  }

  function toggle() {
    isOpen = !isOpen;
    render(currentUser);
  }

  function clear() {
    messages = [];
    mount(currentUser);
  }

  async function sendText(text) {
    const clean = String(text || '').trim();
    if (!clean || sending || !currentUser) return;
    messages.push({ sender: 'user', text: clean });
    sending = true;
    render(currentUser);
    try {
      const res = await LG_API.post('/api/ai/chat', { message: clean });
      messages.push({
        sender: 'bot',
        text: res.reply || 'Done.',
        actions: res.actions || [],
        suggestions: res.suggestions || [],
      });
    } catch (e) {
      messages.push({ sender: 'bot', text: `Sorry, I couldn't reach the assistant: ${e.message}` });
    } finally {
      sending = false;
      render(currentUser);
    }
  }

  function submit(ev) {
    ev.preventDefault();
    const inp = document.getElementById('lg-chat-input');
    if (inp) {
      const val = inp.value;
      inp.value = '';
      sendText(val);
    }
  }

  function sendQuick(text) {
    sendText(text);
  }

  return { setUserAndMount, hide, resetMessages, toggle, clear, submit, sendQuick };
})();
