/* Premium layer: reveal motion, count-up, toasts, copy (+30s clipboard clear), drawer, vault, Ctrl+K palette */
(function () {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const post = (url, body) => fetch(url, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'X-CSRFToken': csrf(), 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {})
  });

  /* ---------- Toasts ---------- */
  let stack;
  function toast(msg, kind = 'ok', icon) {
    if (!stack) { stack = document.createElement('div'); stack.className = 'toast-stack'; document.body.appendChild(stack); }
    const el = document.createElement('div');
    el.className = 'toast-pop';
    const ic = icon || (kind === 'ok' ? 'check-circle-fill' : kind === 'err' ? 'x-circle-fill' : 'exclamation-triangle-fill');
    el.innerHTML = `<i class="bi bi-${ic} ${kind}"></i><span></span>`;
    el.lastChild.textContent = msg;
    stack.appendChild(el);
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }, 2600);
  }
  window.crmToast = toast;

  /* ---------- Staggered entrance ---------- */
  function reveal(root = document) {
    const els = $$('.stat-card, .crm-card, .infra-card, .radar-row, .page-header', root)
      .filter(e => !e.classList.contains('js-reveal'));
    if (reduce || !('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver((entries) => {
      let i = 0;
      entries.filter(e => e.isIntersecting).forEach(e => {
        e.target.style.setProperty('--d', (i++ * 55) + 'ms');
        e.target.classList.add('in');
        io.unobserve(e.target);
      });
    }, { threshold: 0.06 });
    els.forEach(e => { e.classList.add('js-reveal'); io.observe(e); });
  }

  /* ---------- Count-up numbers: <span data-count="12345.5" data-prefix="₹"> ---------- */
  function countUp(root = document) {
    $$('[data-count]', root).forEach(el => {
      const target = parseFloat(el.dataset.count);
      if (isNaN(target)) return;
      const prefix = el.dataset.prefix || '';
      const fmt = n => prefix + (n < 0 ? '-' : '') + Math.abs(Math.round(n)).toLocaleString('en-IN');
      if (reduce) { el.textContent = fmt(target); return; }
      const t0 = performance.now(), dur = 1100;
      (function tick(t) {
        const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 4);
        el.textContent = fmt(target * e);
        if (p < 1) requestAnimationFrame(tick);
      })(t0);
    });
  }

  /* ---------- Copy (+ secrets auto-clear after 30s) ---------- */
  let clearTimer = null;
  async function writeClip(text) {
    try { await navigator.clipboard.writeText(text); return true; }
    catch (e) {
      const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); let ok = false;
      try { ok = document.execCommand('copy'); } catch (_) {}
      ta.remove(); return ok;
    }
  }
  async function copyText(text, { secret = false, label = 'Copied' } = {}) {
    const ok = await writeClip(text);
    if (!ok) { toast('Copy failed — clipboard blocked', 'err'); return false; }
    toast(secret ? `${label} · clipboard clears in 30s` : label, 'ok', 'clipboard-check-fill');
    if (secret) {
      clearTimeout(clearTimer);
      const wipe = async () => { try { await navigator.clipboard.writeText(' '); toast('Clipboard cleared', 'warn', 'shield-check'); } catch (_) { /* tab not focused: retry on focus */
        window.addEventListener('focus', function once() { navigator.clipboard.writeText(' ').catch(() => {}); window.removeEventListener('focus', once); });
      } };
      clearTimer = setTimeout(wipe, 30000);
    }
    return true;
  }
  window.crmCopy = copyText;
  function flash(btn) { btn.classList.add('copied'); setTimeout(() => btn.classList.remove('copied'), 1400); }

  document.addEventListener('click', async (ev) => {
    const btn = ev.target.closest('[data-copy]');
    if (btn) {
      ev.preventDefault(); ev.stopPropagation();
      if (await copyText(btn.dataset.copy, { label: btn.dataset.label || 'Copied' })) flash(btn);
    }
  });

  /* ---------- Drawer ---------- */
  let drawer, backdrop;
  function ensureDrawer() {
    if (drawer) return;
    backdrop = document.createElement('div'); backdrop.className = 'drawer-backdrop';
    drawer = document.createElement('aside'); drawer.className = 'drawer'; drawer.setAttribute('role', 'dialog'); drawer.setAttribute('aria-modal', 'true');
    document.body.append(backdrop, drawer);
    backdrop.addEventListener('click', closeDrawer);
  }
  async function openDrawer(url) {
    ensureDrawer();
    drawer.innerHTML = '<div class="drawer-body text-center text-secondary pt-5"><div class="spinner-border spinner-border-sm"></div></div>';
    backdrop.classList.add('open'); drawer.classList.add('open'); document.body.style.overflow = 'hidden';
    try {
      const r = await fetch(url, { credentials: 'same-origin' });
      if (!r.ok) throw new Error(r.status);
      drawer.innerHTML = await r.text();
      bindDrawer();
    } catch (e) { drawer.innerHTML = '<div class="drawer-body text-danger">Could not load details.</div>'; }
  }
  function closeDrawer() {
    if (!drawer) return;
    drawer.classList.remove('open'); backdrop.classList.remove('open'); document.body.style.overflow = '';
    const u = new URL(location.href); if (u.searchParams.has('open')) { u.searchParams.delete('open'); history.replaceState({}, '', u); }
  }
  function bindDrawer() {
    $$('[data-close-drawer]', drawer).forEach(b => b.addEventListener('click', closeDrawer));
    // command add/delete forms post via fetch and refresh drawer in place (no page reload)
    $$('form[data-drawer-form]', drawer).forEach(f => f.addEventListener('submit', async (e) => {
      e.preventDefault();
      const r = await fetch(f.action, { method: 'POST', body: new FormData(f), credentials: 'same-origin', headers: { 'X-CSRFToken': csrf() } });
      if (r.ok) { drawer.innerHTML = await r.text(); bindDrawer(); toast('Saved'); }
    }));
    $$('[data-check-now]', drawer).forEach(b => b.addEventListener('click', async () => {
      b.disabled = true; b.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Checking';
      const r = await post(b.dataset.checkNow); const j = await r.json().catch(() => ({}));
      if (j.ok) { toast(j.status === 'up' ? `Up · ${j.ms} ms` : `Down: ${j.error}`, j.status === 'up' ? 'ok' : 'err'); openDrawer(b.dataset.reload); }
      else { toast(j.error || 'Check failed', 'err'); b.disabled = false; }
    }));
    bindVault(drawer);
  }
  window.crmOpenDrawer = openDrawer;
  document.addEventListener('click', (e) => {
    const c = e.target.closest('[data-drawer]');
    if (c && !e.target.closest('a,button,[data-copy]')) openDrawer(c.dataset.drawer);
    const l = e.target.closest('a[data-drawer]'); if (l) { e.preventDefault(); openDrawer(l.dataset.drawer); }
  });

  /* ---------- Vault: unlock + reveal + copy ---------- */
  let unlockModal;
  function askUnlock() {
    return new Promise((resolve) => {
      if (unlockModal) unlockModal.remove();
      unlockModal = document.createElement('div');
      unlockModal.className = 'palette-backdrop open';
      unlockModal.innerHTML = `
        <div class="palette-box p-4" style="max-width:380px">
          <h6 class="mb-1"><i class="bi bi-shield-lock-fill text-info me-2"></i>Unlock vault</h6>
          <p class="text-secondary small mb-3">Enter your Master PIN to reveal secrets for 5 minutes.</p>
          <input type="password" class="form-control mb-2" id="vPin" placeholder="Master PIN" autocomplete="off">
          <input type="text" inputmode="numeric" maxlength="6" class="form-control mb-2 d-none" id="vTotp" placeholder="6-digit authenticator code" autocomplete="one-time-code">
          <div class="small text-danger mb-2" id="vErr"></div>
          <div class="d-flex gap-2 justify-content-end"><button class="btn btn-sm btn-outline-secondary" id="vCancel">Cancel</button><button class="btn btn-sm btn-primary" id="vGo">Unlock</button></div>
        </div>`;
      document.body.appendChild(unlockModal);
      const pin = $('#vPin', unlockModal), totp = $('#vTotp', unlockModal), err = $('#vErr', unlockModal);
      fetch(window.CRM.vaultStatus, { credentials: 'same-origin' }).then(r => r.json()).then(s => {
        if (!s.has_pin) { err.textContent = 'No Master PIN yet — set one in Vault.'; }
        if (s.totp_required) totp.classList.remove('d-none');
      });
      pin.focus();
      const done = (v) => { unlockModal.remove(); unlockModal = null; resolve(v); };
      $('#vCancel', unlockModal).onclick = () => done(false);
      const go = async () => {
        const r = await post(window.CRM.vaultUnlock, { pin: pin.value, totp: totp.value });
        const j = await r.json().catch(() => ({}));
        if (j.ok) { toast('Vault unlocked (5 min)', 'ok', 'unlock-fill'); done(true); }
        else { err.textContent = j.message || 'Failed'; if (j.totp_required) totp.classList.remove('d-none'); pin.select(); }
      };
      $('#vGo', unlockModal).onclick = go;
      unlockModal.addEventListener('keydown', e => { if (e.key === 'Enter') go(); if (e.key === 'Escape') done(false); });
    });
  }
  async function fetchSecret(id) {
    let r = await post(`/infra/vault/credential/${id}/reveal/`);
    if (r.status === 403) {
      const j = await r.json().catch(() => ({}));
      if (j.locked) { if (!(await askUnlock())) return null; r = await post(`/infra/vault/credential/${id}/reveal/`); }
    }
    const j = await r.json().catch(() => ({}));
    return j.ok ? j : null;
  }
  function bindVault(root = document) {
    $$('[data-reveal]', root).forEach(btn => {
      if (btn._bound) return; btn._bound = true;
      btn.addEventListener('click', async (e) => {
        e.preventDefault(); e.stopPropagation();
        const out = document.getElementById(btn.dataset.target);
        if (out && out.dataset.shown === '1') { out.textContent = '••••••••••••'; out.dataset.shown = '0'; btn.innerHTML = '<i class="bi bi-eye"></i>'; return; }
        const j = await fetchSecret(btn.dataset.reveal);
        if (!j) { toast('Could not reveal', 'err'); return; }
        out.textContent = j.value; out.dataset.shown = '1'; btn.innerHTML = '<i class="bi bi-eye-slash"></i>';
        setTimeout(() => { if (out.dataset.shown === '1') { out.textContent = '••••••••••••'; out.dataset.shown = '0'; btn.innerHTML = '<i class="bi bi-eye"></i>'; } }, 20000);
      });
    });
    $$('[data-copy-secret]', root).forEach(btn => {
      if (btn._bound) return; btn._bound = true;
      btn.addEventListener('click', async (e) => {
        e.preventDefault(); e.stopPropagation();
        const j = await fetchSecret(btn.dataset.copySecret);
        if (!j) { toast('Could not copy', 'err'); return; }
        if (await copyText(j.value, { secret: true, label: 'Secret copied' })) { flash(btn); post(`/infra/vault/credential/${btn.dataset.copySecret}/copied/`); }
      });
    });
    $$('[data-vault-go]', root).forEach(a => {
      if (a._bound) return; a._bound = true;
      a.addEventListener('click', async (e) => {
        e.preventDefault();
        const st = await (await fetch(window.CRM.vaultStatus, { credentials: 'same-origin' })).json();
        if (!st.has_pin) { toast('Pehle Master PIN banao', 'warn'); return; }
        if (st.unlocked || await askUnlock()) location.href = a.href;
      });
    });
    $$('[data-vault-lock]', root).forEach(b => b.addEventListener('click', async () => { await post(window.CRM.vaultLock); toast('Vault locked', 'warn', 'lock-fill'); setTimeout(() => location.reload(), 400); }));
    $$('[data-vault-unlock]', root).forEach(b => b.addEventListener('click', async () => { if (await askUnlock()) location.reload(); }));
  }

  /* ---------- Command palette (Ctrl/Cmd + K) ---------- */
  let pal, palItems = null, palActive = 0, palFiltered = [];
  const icons = { page: 'compass', client: 'person-fill', infra: 'hdd-rack-fill', copy: 'clipboard', link: 'box-arrow-up-right' };
  function score(q, s) {
    q = q.toLowerCase(); s = s.toLowerCase();
    if (!q) return 1; if (s.includes(q)) return 100 - s.indexOf(q);
    let i = 0, hit = 0; for (const ch of s) { if (ch === q[i]) { i++; hit++; } if (i === q.length) return hit; } return 0;
  }
  async function openPalette() {
    if (!pal) {
      pal = document.createElement('div'); pal.className = 'palette-backdrop';
      pal.innerHTML = `<div class="palette-box"><input class="palette-input" placeholder="Search clients, servers, repos, commands…  (copy IP · restart · GitHub)" autocomplete="off"><div class="palette-list"></div><div class="palette-foot"><span><kbd>↑</kbd> <kbd>↓</kbd> navigate</span><span><kbd>Enter</kbd> run / copy</span><span><kbd>Esc</kbd> close</span></div></div>`;
      document.body.appendChild(pal);
      pal.addEventListener('mousedown', e => { if (e.target === pal) closePalette(); });
      $('.palette-input', pal).addEventListener('input', render);
      pal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closePalette();
        else if (e.key === 'ArrowDown') { e.preventDefault(); palActive = Math.min(palFiltered.length - 1, palActive + 1); paint(); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); palActive = Math.max(0, palActive - 1); paint(); }
        else if (e.key === 'Enter') { e.preventDefault(); run(palFiltered[palActive]); }
      });
    }
    pal.classList.add('open'); const inp = $('.palette-input', pal); inp.value = ''; inp.focus();
    if (!palItems) { try { palItems = (await (await fetch(window.CRM.palette, { credentials: 'same-origin' })).json()).items; } catch (e) { palItems = []; } }
    render();
  }
  function closePalette() { pal && pal.classList.remove('open'); }
  function render() {
    const q = $('.palette-input', pal).value.trim();
    palFiltered = (palItems || []).map(i => ({ i, s: Math.max(score(q, i.label), score(q, i.sub || '') * 0.6) }))
      .filter(x => x.s > 0).sort((a, b) => b.s - a.s).slice(0, 30).map(x => x.i);
    palActive = 0; paint();
  }
  function paint() {
    const list = $('.palette-list', pal);
    list.innerHTML = palFiltered.length ? '' : '<div class="p-4 text-center text-secondary">No results</div>';
    palFiltered.forEach((it, idx) => {
      const row = document.createElement('div'); row.className = 'palette-item' + (idx === palActive ? ' active' : '');
      row.innerHTML = `<div class="ic"><i class="bi bi-${icons[it.type] || 'dot'}"></i></div><div style="min-width:0"><div class="t"></div><div class="s"></div></div>`;
      row.querySelector('.t').textContent = it.label; row.querySelector('.s').textContent = it.sub || '';
      row.addEventListener('mousemove', () => { palActive = idx; $$('.palette-item', list).forEach((r, k) => r.classList.toggle('active', k === idx)); });
      row.addEventListener('click', () => run(it));
      list.appendChild(row);
      if (idx === palActive) row.scrollIntoView({ block: 'nearest' });
    });
  }
  async function run(it) {
    if (!it) return; closePalette();
    if (it.type === 'copy') { await copyText(it.copy, { label: 'Copied: ' + it.label.split(' · ')[0] }); }
    else if (it.type === 'link') window.open(it.url, '_blank', 'noopener');
    else if (it.type === 'infra' && location.pathname.startsWith('/infra/') && !location.pathname.includes('/vault')) { openDrawer(it.url.replace(/.*open=(\d+)/, '/infra/$1/drawer/')); }
    else location.href = it.url;
  }
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); pal && pal.classList.contains('open') ? closePalette() : openPalette(); }
    if (e.key === 'Escape') closeDrawer();
  });
  document.addEventListener('click', (e) => { if (e.target.closest('[data-open-palette]')) openPalette(); const m = e.target.closest('[data-dock-more]'); if (m) { const t = document.getElementById('sidebarToggle'); if (t) t.click(); } });

  /* ---------- Vault unlock countdown pill ---------- */
  function countdown() {
    const el = $('[data-vault-countdown]'); if (!el) return;
    let s = parseInt(el.dataset.vaultCountdown, 10);
    const t = setInterval(() => { s--; if (s <= 0) { clearInterval(t); location.reload(); return; } el.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }, 1000);
  }

  /* ---------- Chart defaults ---------- */
  window.crmChartDefaults = function () {
    if (!window.Chart) return;
    Chart.defaults.color = '#8b95ad'; Chart.defaults.borderColor = 'rgba(255,255,255,.07)';
    Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
    Chart.defaults.animation = { duration: 1200, easing: 'easeOutQuart' };
  };

  /* ---------- PWA ---------- */
  if ('serviceWorker' in navigator && location.protocol !== 'file:') {
    window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}));
  }

  document.addEventListener('DOMContentLoaded', () => {
    reveal(); countUp(); bindVault(); countdown(); window.crmChartDefaults();
    const open = new URLSearchParams(location.search).get('open');
    if (open && /^\d+$/.test(open)) openDrawer(`/infra/${open}/drawer/`);
  });
})();
