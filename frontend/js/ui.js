// App shell: state, navigation, rendering and small shared building blocks.
import { api, ApiError, auth, get } from './api.js';

export const S = { me: null, meta: null, unread: 0, lastNotif: null };
export const UI = { v: 'login', p: {}, stack: [], anim: true, sheet: null, seq: 0 };
export const VIEWS = {};   // name -> async (params) => html
export const ACT = {};     // data-act name -> handler(arg, element, event)
export const REFRESH = new Set(['home', 'case', 'fcase', 'notifs', 'lost', 'odash', 'opickups', 'ocustody']);

export function register(views, acts = {}) { Object.assign(VIEWS, views); Object.assign(ACT, acts); }

/* ---------- text and time helpers ---------- */
export const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const icon = (n, cls = '') => `<i data-lucide="${n}" class="${cls}"></i>`;
export const $ = s => document.querySelector(s);
export const MIN = 60000, HOUR = 3600000, DAY = 86400000;
export const now = () => Date.now();
export function sod(t) { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); }
export function at(dayStart, h, m = 0) { const d = new Date(dayStart); d.setHours(h, m, 0, 0); return d.getTime(); }
export function fmtTime(t) { return new Date(t).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); }
export function dayLabel(t) {
  const d = sod(t), n = sod(now());
  if (d === n) return 'Today'; if (d === sod(n - DAY / 2)) return 'Yesterday'; if (d === sod(n + DAY * 1.5)) return 'Tomorrow';
  return new Date(t).toLocaleDateString('en-US', { weekday: 'short', day: 'numeric', month: 'short' });
}
export const fmtWhen = t => dayLabel(t) + ', ' + fmtTime(t);
export function ago(t) { const s = Math.round((now() - t) / MIN); if (s < 1) return 'just now'; if (s < 60) return s + ' min ago'; const h = Math.round(s / 60); if (h < 24) return h + ' h ago'; return Math.round(h / 24) + ' d ago'; }
export function toLocalInput(t) { const d = new Date(t); const p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`; }

/* ---------- catalog helpers (lists come from GET /api/meta) ---------- */
export const T = id => (S.meta.types.find(t => t.id === id) || S.meta.types[S.meta.types.length - 1]);
export const tn = id => ({ usb: 'USB drive', id: 'ID card', audio: 'headphones', laptop: 'laptop', wallet: 'wallet', jewel: 'watch', other: 'item' })[id] || T(id).short.toLowerCase();
export const CAT = id => S.meta.cats.find(c => c.id === id) || { id, name: id, icon: 'map-pin' };
export const hexOf = name => (S.meta.colours.find(c => c.name === name) || { hex: '#ccc' }).hex;

/* ---------- navigation ---------- */
export function go(v, p = {}, opt = {}) {
  if (!opt.replace && UI.v !== v) UI.stack.push({ v: UI.v, p: UI.p });
  if (UI.stack.length > 40) UI.stack.shift();
  UI.v = v; UI.p = p; UI.anim = true; UI.sheet = null;
  render().then(() => { if (!opt.keepScroll) window.scrollTo(0, 0); });
}
export function back() {
  const b = UI.stack.pop();
  if (b && b.v !== 'login') { UI.v = b.v; UI.p = b.p; UI.anim = true; render(); window.scrollTo(0, 0); } else home();
}
export function home() {
  UI.stack = [];
  go(!S.me ? 'login' : S.me.role === 'officer' ? 'odash' : 'home', {}, { replace: true });
}
export function rerender() { UI.anim = false; return render(); }

/* ---------- feedback ---------- */
export function toast(text, ic = 'bell', link) {
  const box = $('#toasts'); if (!box) return;
  const el = document.createElement('div'); el.className = 'toast'; el.setAttribute('role', 'status');
  el.innerHTML = `${icon(ic)}<div class="grow" style="font-weight:600;font-size:14px">${esc(text)}</div>`;
  el.onclick = () => { el.remove(); if (link) openLink(link.view, link.param); };
  box.appendChild(el); window.lucide && lucide.createIcons();
  setTimeout(() => { el.style.transition = 'opacity .4s'; el.style.opacity = '0'; setTimeout(() => el.remove(), 400); }, 4600);
}
export function sheet(html) { UI.sheet = html; rerender(); }
export function closeSheet() { UI.sheet = null; rerender(); }

/** Run an async action; show API errors as a toast. Returns the result or undefined. */
export async function run(fn) {
  try { return await fn(); }
  catch (e) {
    if (e instanceof ApiError && e.status === 401) { signedOut(); return; }
    toast(e.message || 'Something went wrong.', 'triangle-alert');
  }
}
export function signedOut() { auth.token = null; S.me = null; UI.stack = []; go('login', {}, { replace: true }); }

/* links stored in notifications: view + param */
export function openLink(view, param) {
  const map = {
    lost: { v: 'lost', p: { ref: param } }, fcase: { v: 'fcase', p: { ref: param } }, case: { v: 'case', p: { id: param } },
    chat: { v: 'chat', p: { id: param } }, resolved: { v: 'case', p: { id: param } }, prove: { v: 'prove', p: { id: param } },
    opickups: { v: 'opickups', p: {} }, ocustody: { v: 'ocustody', p: {} },
  };
  const m = map[view]; if (m) go(m.v, m.p);
}

/* ---------- shared building blocks ---------- */
export const privacy = (t = 'Your identity and contact details stay private.') => `<div class="privacy">${icon('shield-check')}<span>${t}</span></div>`;
export function fhead(title, right = '') { return `<div class="fhead"><button class="back" data-act="back" aria-label="Back">${icon('arrow-left')}</button><div class="t">${title}</div>${right || '<div style="width:44px"></div>'}</div>`; }
export function tracker(i) { const s = ['Find', 'Check', 'Pick up']; return `<div class="tracker" aria-label="Progress: step ${i + 1} of 3">${s.map((x, k) => `<div class="st ${k < i ? 'done' : k === i ? 'now' : ''}"><div class="bar"><i></i></div>${x}</div>`).join('')}</div>`; }
export function thumb(src, big) { return `<div class="thumb ${big ? 'big' : ''}">${src ? `<img src="${esc(src)}" alt="Photo of the item" loading="lazy">` : icon('image')}</div>`; }
export function itemCard(o, sub) { return `<div class="card flat"><div class="item">${thumb(o.photo)}<div class="grow"><div style="font-weight:800">${esc(o.desc)}</div><div class="small muted">${sub}</div></div></div></div>`; }
export const statusPill = s => ({
  active: '<span class="pill sky">Searching</span>', open: '<span class="pill sky">Open</span>', verified: '<span class="pill ok">Verified</span>',
  awaiting: '<span class="pill sun">Pickup booked</span>', resolved: '<span class="pill ok">Resolved</span>', closed: '<span class="pill grey">Closed</span>',
  locked: '<span class="pill grey">Visit Security Office</span>', pending: '<span class="pill hot">Check pending</span>',
}[s] || `<span class="pill grey">${esc(s)}</span>`);
export function timeline(events) {
  const ev = events.slice().sort((a, b) => a.at - b.at);
  return `<div class="tl">${ev.map(e => `<div class="ev"><div class="okc">${icon('check')}</div><div><div class="t">${esc(e.text)}</div><div class="w">${fmtWhen(e.at)}</div></div></div>`).join('')}</div>`;
}
export const loading = () => `<div class="loading"><div class="spin" role="status" aria-label="Loading"></div></div>`;
export const avatarCls = id => ['karim', 'salma', 'amine', 'yasmine'].includes(id) ? 'av-' + id : 'av-salma';

/* ---------- rendering ---------- */
const OFF_NAV = [['odash', 'Dashboard', 'layout-dashboard'], ['olog', 'Log found item', 'package-plus'], ['ocustody', 'Items in custody', 'archive'], ['opickups', 'Pickups', 'calendar-clock'], ['ohistory', 'History', 'history']];

export async function render() {
  const seq = ++UI.seq;
  const u = S.me;
  if (!u && UI.v !== 'login') UI.v = 'login';
  if (u && u.role === 'officer' && !UI.v.startsWith('o')) UI.v = 'odash';
  if (u && u.role !== 'officer' && UI.v.startsWith('o')) UI.v = 'home';
  let view;
  try { view = await (VIEWS[UI.v] || VIEWS.home)(UI.p); }
  catch (e) {
    if (e instanceof ApiError && e.status === 401) { signedOut(); return; }
    view = `<div class="page">${fhead('')}<div class="card warn">${icon('triangle-alert')} ${esc(e.message || 'Something went wrong.')}</div><button class="btn block" data-act="home">Back to home</button></div>`;
  }
  if (seq !== UI.seq) return;   // a newer render started meanwhile
  let html;
  if (u && u.role === 'officer') {
    const sel = UI.v === 'orel' ? 'odash' : UI.v;
    html = `<div class="off"><nav class="side" aria-label="Security Office">
      <button class="logo" data-act="ogo" data-arg="odash"><div class="logo-mark">${icon('map-pin-check')}</div><span><b>FoundIt</b></span></button>
      ${OFF_NAV.map(n => `<button class="nav ${sel === n[0] ? 'on' : ''}" data-act="ogo" data-arg="${n[0]}">${icon(n[2])}<span>${n[1]}</span></button>`).join('')}
      <span class="spacer"></span>
      <button class="nav" data-act="menu">${icon('users')}<span>Switch account</span></button>
    </nav><main class="omain ${UI.anim ? 'anim' : ''}">${view}</main></div>`;
  } else if (u) {
    const isOverlay = view.startsWith('<div class="overlay"');
    html = isOverlay ? view : `<div class="col"><header class="topbar"><button class="logo" data-act="home" aria-label="FoundIt home"><div class="logo-mark">${icon('map-pin-check')}</div><b>FoundIt</b></button><span class="spacer"></span>
      <button class="iconbtn" id="bell" data-act="go" data-arg="notifs" aria-label="Notifications${S.unread ? ', ' + S.unread + ' unread' : ''}">${icon('bell')}${S.unread ? `<span class="dot">${S.unread}</span>` : ''}</button>
      <button class="avatar ${avatarCls(u.id)}" data-act="menu" aria-label="Account menu">${esc(u.initial)}</button></header>${view}</div>`;
  } else html = `<div class="col">${view}</div>`;
  if (UI.sheet) html += `<div class="scrim" data-act="sheet-close"><div class="sheet" role="dialog" aria-modal="true" data-stop>${UI.sheet}</div></div>`;
  $('#app').innerHTML = html;
  window.lucide && lucide.createIcons();
  UI.anim = false;
  document.dispatchEvent(new CustomEvent('rendered', { detail: UI.v }));
}

/* ---------- notifications: polled every 12 seconds ---------- */
export async function pollNotifications(first = false) {
  if (!S.me) return;
  let data;
  try { data = await get('/notifications'); } catch (e) { return; }
  const newest = data.items[0];
  const changed = data.unread !== S.unread || (newest && newest.id !== S.lastNotif);
  if (!first && newest && newest.id !== S.lastNotif && !newest.read) toast(newest.title, newest.icon, { view: newest.view, param: newest.param });
  S.unread = data.unread; S.lastNotif = newest ? newest.id : null;
  if (!first && changed && REFRESH.has(UI.v) && !UI.sheet) rerender();
  else {
    const bell = $('#bell');
    if (bell) { bell.innerHTML = icon('bell') + (S.unread ? `<span class="dot">${S.unread}</span>` : ''); window.lucide && lucide.createIcons(); }
  }
}

export { api };
