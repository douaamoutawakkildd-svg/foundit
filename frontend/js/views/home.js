// Sign in, home, "How FoundIt works", notifications, My reports, account menu.
import { auth, get, post } from '../api.js';
import {
  S, UI, ago, avatarCls, closeSheet, esc, fhead, go, home, icon, openLink, pollNotifications, privacy, register,
  rerender, run, sheet, signedOut, statusPill, T, thumb, toast,
} from '../ui.js';

function vLogin() {
  return `<div class="page ${UI.anim ? 'anim' : ''}" style="padding-top:12px">
  <div class="row"><div class="logo"><div class="logo-mark">${icon('map-pin-check')}</div><b>FoundIt</b></div><span class="spacer"></span><span class="pill ok">${icon('shield-check')}Private by design</span></div>
  <div class="card dark" style="padding:22px;overflow:hidden;position:relative">
    ${[...Array(9)].map((_, i) => `<span class="sparkle" style="left:${8 + i * 11}%;top:${10 + (i * 37) % 80}%;animation-delay:${i * .3}s"></span>`).join('')}
    <div class="row" style="justify-content:space-between;position:relative">
      <div class="card" style="padding:14px;text-align:center;border:0;width:30%;animation:bob 3s infinite">${icon('search')}<div class="small" style="font-weight:800;margin-top:6px">LOST</div></div>
      <div style="text-align:center;color:var(--sun)">${icon('sparkles')}<div class="small" style="font-weight:800;color:#fff">MATCHED</div></div>
      <div class="card" style="padding:14px;text-align:center;border:0;width:30%;animation:bob 3s infinite;animation-delay:-1.5s">${icon('camera')}<div class="small" style="font-weight:800;margin-top:6px">FOUND</div></div>
    </div>
  </div>
  <h1 style="font-size:36px">Lost and found, <span style="color:var(--coral-d)">without losing</span> your privacy.</h1>
  <p class="muted">Search in a few taps, report a found item with one photo, and get it back with a pickup code. For the AUI campus only, and always free.</p>
  <button class="btn block" data-act="signin">${icon('graduation-cap')}Continue with AUI account</button>
  <p class="small muted" style="text-align:center">The real app uses AUI single sign-on and never stores passwords. This version uses demo accounts.</p>
  ${privacy()}
  </div>`;
}

async function vHome() {
  const data = await get('/home');
  const u = S.me; const hr = new Date().getHours();
  const greet = hr < 12 ? 'Good morning' : hr < 18 ? 'Good afternoon' : 'Good evening';
  const mine = data.counts.lost + data.counts.found;
  const att = data.attention;
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  <div class="hello"><span class="muted" style="font-weight:700">${greet}, ${esc(u.first)}</span><h1>What happened today?</h1></div>
  <div class="hero-grid">
    <button class="hero lost" data-act="lost-start" aria-label="I lost something. Search found items with a few taps."><span class="ring"></span><span class="ring r2"></span><span class="big-ic">${icon('search')}</span><span class="go">${icon('arrow-right')}</span><strong>I lost<br>something</strong><span>Tap to filter · instant results</span></button>
    <button class="hero found" data-act="found-start" aria-label="I found something. Report it with a photo."><span class="ring"></span><span class="ring r2"></span><span class="big-ic">${icon('hand-heart')}</span><span class="go">${icon('arrow-right')}</span><strong>I found<br>something</strong><span>Snap a photo · AI does the rest</span></button>
  </div>
  ${att.length ? `<div class="stack"><div class="sec-title">Needs your attention</div>${att.map(a => `<button class="lrow" data-act="link" data-arg="${esc(a.view)}|${esc(a.param)}"><div class="ic ${a.cls}">${icon(a.icon)}</div><div class="grow"><div class="t">${esc(a.title)}</div><div class="s">${esc(a.sub)}</div></div>${a.pill ? `<span class="pill hot ${a.pill === 'New' ? 'pulse' : ''}">${esc(a.pill)}</span>` : icon('chevron-right')}</button>`).join('')}</div>` : ''}
  <div class="stack"><div class="sec-title">Your space</div>
    <button class="lrow" data-act="go" data-arg="reports"><div class="ic y">${icon('folder-open')}</div><div class="grow"><div class="t">My reports</div><div class="s">${mine ? mine + ' report' + (mine > 1 ? 's' : '') + ' · saved searches, found items, pickups' : 'Nothing yet. Your reports will show here.'}</div></div>${icon('chevron-right')}</button>
    <button class="lrow" data-act="go" data-arg="how"><div class="ic v">${icon('route')}</div><div class="grow"><div class="t">How FoundIt works</div><div class="s">4 steps · privacy explained</div></div>${icon('chevron-right')}</button>
  </div>
  <div class="card tint-m flat"><div class="row" style="align-items:flex-start">${icon('lock-keyhole')}<div><b>Nobody can browse lost items.</b><div class="small muted" style="color:#245a4b">You only see found items that fit your own filters, without the exact place or time. Names, phone numbers and emails are never shared.</div></div></div></div>
  ${privacy()}
  </div>`;
}

function vHow() {
  const st = [
    ['Report what you lost or found', 'Owners tap 4 filters: item, colour, place and time. Finders just take a photo, and AI fills in the details.', 'violet-d', 'mouse-pointer-click'],
    ['Matching', 'Simple rules compare item, colour, place and time. Only when nothing fits, AI looks for close matches.', 'coral-d', 'sparkles'],
    ['Prove it is yours', 'Two quick questions only the owner can answer: where exactly, and when. You get 2 attempts.', 'sky-d', 'shield-check'],
    ['Pickup code or private chat', 'Collect it at the Security Office in Building 9 with your code, or plan a handover with the finder in an anonymous chat.', 'mint-d', 'ticket'],
  ];
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('How FoundIt works')}
  <h1>Four steps. Zero phone numbers.</h1>
  <div class="how">${st.map((s, i) => `<div class="card row" style="align-items:flex-start"><div class="n" style="background:var(--${s[2]})">${i + 1}</div><div class="grow"><b>${s[0]}</b><div class="small muted">${s[1]}</div></div>${icon(s[3])}</div>`).join('')}</div>
  <div class="card dark"><div class="sec-title">Your privacy</div><ul class="small" style="margin:8px 0 0;padding-left:18px;display:grid;gap:6px"><li>No public list of lost or found items.</li><li>Search results show only the area and the day, never the exact place or time.</li><li>Your name, phone and email are never shown to other users. The Security Office sees only your initial.</li><li>The chat opens only after ownership is verified and closes 24 hours after the case is resolved.</li></ul></div>
  <button class="btn block" data-act="home">Got it</button></div>`;
}

async function vNotifs() {
  const data = await get('/notifications');
  const list = data.items;
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('Notifications', list.some(n => !n.read) ? `<button class="link" data-act="read-all">Mark all read</button>` : '')}
  ${list.length ? list.map(n => `<button class="lrow" data-act="notif" data-arg="${n.id}|${esc(n.view)}|${esc(n.param)}" style="${n.read ? '' : 'border-color:#CDBDF8;background:#FBF8FF'}"><div class="ic ${n.read ? 'v' : 'c'}">${icon(n.icon || 'bell')}</div><div class="grow"><div class="t">${esc(n.title)}</div><div class="s">${esc(n.body)}</div><div class="s" style="margin-top:2px">${ago(n.at)}</div></div>${n.read ? '' : '<span class="pill hot">New</span>'}</button>`).join('')
    : `<div class="card flat" style="text-align:center"><div class="ic v" style="margin:0 auto 8px">${icon('bell')}</div><b>You're all caught up</b><p class="small muted">Matches, verifications and pickups will show here.</p></div>`}
  </div>`;
}

async function vReports() {
  const tab = UI.tab || 'lost';
  const [lost, found] = await Promise.all([get('/lost/mine'), get('/found/mine')]);
  const list = tab === 'lost' ? lost : found;
  const row = r => tab === 'lost'
    ? `<button class="lrow" data-act="open-lost" data-arg="${r.ref}"><div class="ic c">${icon(T(r.type).icon)}</div><div class="grow"><div class="t">${esc(T(r.type).short)}${r.colours.length ? ' · ' + esc(r.colours.join(', ')) : ''}</div><div class="s">${r.ref} · updated ${ago(r.updated)}${r.matches ? ` · <b style="color:var(--coral-d)">${r.matches} match${r.matches > 1 ? 'es' : ''}</b>` : ''}</div></div>${statusPill(r.status)}</button>`
    : `<button class="lrow" data-act="open-found" data-arg="${r.ref}"><div class="thumb" style="width:48px;height:48px">${r.photo ? `<img src="${r.photo}" alt="">` : ''}</div><div class="grow"><div class="t">${esc(r.desc)}</div><div class="s">${r.ref} · ${ago(r.created)}</div></div>${statusPill(r.status)}</button>`;
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('My reports')}
  <div class="tabs" role="tablist">${[['lost', 'Saved searches (' + lost.length + ')'], ['found', 'Found (' + found.length + ')']].map(t => `<button role="tab" aria-selected="${tab === t[0]}" class="${tab === t[0] ? 'on' : ''}" data-act="tab" data-arg="${t[0]}">${t[1]}</button>`).join('')}</div>
  ${list.length ? list.map(row).join('')
    : `<div class="card flat" style="text-align:center"><div class="ic ${tab === 'lost' ? 'c' : 'm'}" style="margin:0 auto 8px">${icon(tab === 'lost' ? 'search' : 'hand-heart')}</div><b>${tab === 'lost' ? 'No saved searches yet' : 'No found reports yet'}</b><p class="small muted">${tab === 'lost' ? 'When your filters find nothing, tap "Notify me when it\'s found".' : 'When you report a found item, it shows here with its status.'}</p><button class="btn sm" style="margin-top:10px" data-act="${tab === 'lost' ? 'lost-start' : 'found-start'}">${tab === 'lost' ? 'I lost something' : 'I found something'}</button></div>`}
  ${privacy()}</div>`;
}

/* ---------- sheets ---------- */
async function signinSheet() {
  const users = await run(() => get('/auth/accounts')); if (!users) return;
  sheet(`<div class="row"><div class="logo-mark">${icon('graduation-cap')}</div><div><h2>AUI single sign-on</h2><div class="small muted">Demo: choose an account</div></div></div>
  ${users.map(x => `<button class="lrow" data-act="as" data-arg="${x.id}"><div class="avatar ${avatarCls(x.id)}" style="width:44px;height:44px">${esc(x.initial)}</div><div class="grow"><div class="t">${esc(x.label)}</div><div class="s">${esc(x.sub)}</div></div>${icon('chevron-right')}</button>`).join('')}
  <p class="small muted">Try it: Salma already found a USB drive. Sign in as Prof. Karim and search for a black USB drive lost in a classroom. Officer Amine runs the Security Office. Use two browser windows to chat between two accounts.</p>`);
}
async function menuSheet() {
  const u = S.me;
  const users = (await run(() => get('/auth/accounts'))) || [];
  sheet(`<div class="row"><div class="avatar ${avatarCls(u.id)}">${esc(u.initial)}</div><div><b>${esc(u.label)}</b><div class="small muted">${esc(u.sub)}</div></div></div>
  <div class="sec-title">Switch demo account</div>
  ${users.map(x => `<button class="lrow" data-act="as" data-arg="${x.id}" ${x.id === u.id ? 'style="border-color:var(--violet)"' : ''}><div class="avatar ${avatarCls(x.id)}" style="width:40px;height:40px">${esc(x.initial)}</div><div class="grow"><div class="t">${esc(x.label)}</div><div class="s">${esc(x.sub)}</div></div>${x.id === u.id ? '<span class="pill">You</span>' : icon('chevron-right')}</button>`).join('')}
  ${u.role === 'officer' ? '' : `<button class="lrow" data-act="go" data-arg="reports"><div class="ic y">${icon('folder-open')}</div><div class="grow t">My reports</div></button><button class="lrow" data-act="go" data-arg="how"><div class="ic v">${icon('route')}</div><div class="grow t">How FoundIt works</div></button>`}
  ${S.meta.demo ? `<button class="lrow" data-act="reset-ask"><div class="ic c">${icon('rotate-ccw')}</div><div class="grow"><div class="t">Reset demo data</div><div class="s">Back to the starting demo, for everyone</div></div></button>` : ''}
  <button class="btn ghost block" data-act="signout">${icon('log-out')}Sign out</button>`);
}

async function signInAs(id) {
  const r = await run(() => post('/auth/login', { user_id: id })); if (!r) return;
  auth.token = r.token; S.me = r.user; S.unread = 0; S.lastNotif = null;
  UI.sheet = null; UI.q = null; UI.ff = null; UI.tab = 'lost';
  await pollNotifications(true);
  home(); toast(`Signed in as ${r.user.label}`, 'user-check');
}

register(
  { login: vLogin, home: vHome, how: vHow, notifs: vNotifs, reports: vReports },
  {
    signin: signinSheet, menu: menuSheet, as: signInAs,
    signout: async () => { await run(() => post('/auth/logout')); UI.sheet = null; signedOut(); },
    'reset-ask': () => sheet(`<h2>Reset demo data?</h2><p class="muted">All reports, matches, chats and photos are removed for every account, and the starting demo comes back.</p><button class="btn coral block" data-act="reset">${icon('rotate-ccw')}Yes, reset</button><button class="btn ghost block" data-act="sheet-close">Cancel</button>`),
    reset: async () => {
      const id = S.me.id;
      if (!(await run(() => post('/demo/reset')))) return;
      UI.sheet = null; await signInAs(id); toast('Demo data reset', 'rotate-ccw');
    },
    link: a => { const [v, p] = a.split('|'); openLink(v, p); },
    notif: async a => { const [id, v, p] = a.split('|'); await run(() => post(`/notifications/${id}/read`)); S.unread = Math.max(0, S.unread - 1); if (v) openLink(v, p); else rerender(); },
    'read-all': async () => { await run(() => post('/notifications/read-all')); S.unread = 0; rerender(); },
    tab: t => { UI.tab = t; rerender(); },
    'open-lost': ref => go('lost', { ref }),
    'open-found': ref => go('fcase', { ref }),
    'sheet-close': closeSheet,
  },
);
