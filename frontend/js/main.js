// Entry point: load the lists, restore the session, wire up events.
import { auth, get } from './api.js';
import { ACT, S, UI, back, go, home, pollNotifications, render, rerender } from './ui.js';
import './views/home.js';
import './views/lost.js';
import './views/claim.js';
import './views/case.js';
import './views/found.js';
import './views/officer.js';

/* generic actions */
Object.assign(ACT, {
  back, home,
  go: (v, el) => {
    const p = el.dataset.p;
    const params = { prove: { id: p }, cant: { id: p }, case: { id: p }, chat: { id: p } };
    go(v, p ? (params[v] || {}) : {});
  },
});

/* one click handler for the whole app: <button data-act="name" data-arg="..."> */
document.addEventListener('click', e => {
  if (e.target.closest('[data-stop]') && !e.target.closest('[data-act]')) return;
  const t = e.target.closest('[data-act]'); if (!t) return;
  if (t.classList.contains('scrim') && e.target !== t) return;
  const f = ACT[t.dataset.act]; if (!f) return;
  e.preventDefault(); f(t.dataset.arg, t, e);
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && UI.sheet) { UI.sheet = null; rerender(); } });

async function boot() {
  try { S.meta = await get('/meta'); }
  catch (e) { document.getElementById('app').innerHTML = `<div class="col"><div class="card warn">FoundIt cannot reach its server. Please refresh in a few seconds.</div></div>`; return; }
  if (auth.token) {
    try { S.me = await get('/auth/me'); } catch (e) { auth.token = null; }
  }
  if (S.me) await pollNotifications(true);
  UI.v = !S.me ? 'login' : S.me.role === 'officer' ? 'odash' : 'home';
  await render();
  setInterval(() => { if (!document.hidden) pollNotifications(); }, 12000);
}
boot();
