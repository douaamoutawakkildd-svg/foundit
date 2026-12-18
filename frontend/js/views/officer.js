// Security Office console (Building 9): lookup, custody, pickups, history, release with pickup code.
import { get, post } from '../api.js';
import {
  $, S, UI, dayLabel, esc, fmtWhen, go, icon, register, rerender, run, statusPill, T, thumb, timeline, toast,
} from '../ui.js';

function custodyStatus(f) {
  const c = f.case;
  if (f.status === 'resolved') return '<span class="pill ok">Collected</span>';
  if (f.custody === 'to_security') return '<span class="pill sun">Expected drop-off</span>';
  if (c && c.slot) return '<span class="pill sky">Pickup booked</span>';
  if (c) return '<span class="pill ok">Owner verified</span>';
  return '<span class="pill grey">Waiting for owner</span>';
}

function caseCard(c) {
  const f = c.item;
  let next;
  if (c.status === 'resolved') next = `<span class="pill ok">Already collected · ${fmtWhen(c.resolved_at)}</span>`;
  else if (f.custody !== 'at_security') next = `<div class="small"><b>Not here yet:</b> ${c.path === 'chat' ? 'the finder keeps the item and plans a handover in the private chat.' : 'the finder has not dropped it off yet.'}</div><button class="btn ghost sm" data-act="receive" data-arg="${f.ref}">${icon('package-plus')}The finder is here: receive drop-off</button>`;
  else next = `<button class="btn mint sm" data-act="release" data-arg="${c.id}">${icon('package-check')}Release item</button>`;
  return `<div class="card"><div class="row wrap" style="align-items:flex-start">${thumb(f.photo)}<div class="grow" style="min-width:200px"><div class="row wrap"><span class="pill">Pickup code ${esc(c.code)}</span>${statusPill(c.status)}</div><div style="font-weight:800;margin-top:6px">${esc(f.desc)}</div><div class="small muted">${f.ref} · Owner ${esc(c.owner_initial)} · ${c.slot ? `Pickup ${dayLabel(c.slot.day)}, ${esc(c.slot.label)}` : 'No pickup time booked'}${f.shelf ? ' · ' + esc(f.shelf) : ''}</div><div class="stack acts" style="margin-top:10px">${next}</div></div></div></div>`;
}

function lookupResult() {
  const r = UI.lookup && UI.lookup.res; if (!r) return '';
  if (r.error) return `<div class="card warn flat">${icon('circle-x')} ${esc(r.error)}</div>`;
  return r.hits.map(h => {
    if (h.kind === 'FI') return caseCard(h.case);
    if (h.kind === 'FF') {
      const f = h.item;
      let next;
      if (f.status === 'resolved') next = '<span class="pill ok">Returned to owner</span>';
      else if (f.custody === 'to_security') next = `<button class="btn sm" data-act="receive" data-arg="${f.ref}">${icon('package-plus')}Receive drop-off</button>`;
      else if (f.custody === 'finder_keeps') next = `<div class="small"><b>Not at the office:</b> the finder chose to keep it until the owner is verified.</div><button class="btn ghost sm" data-act="receive" data-arg="${f.ref}">${icon('package-plus')}The finder is here: receive drop-off</button>`;
      else next = `<div class="small">In custody${f.shelf ? ` · ${esc(f.shelf)}` : ''}.</div>${f.case && f.case.status !== 'resolved' ? `<button class="btn mint sm" data-act="release" data-arg="${f.case.id}">${icon('package-check')}Release item (needs the owner's code)</button>` : ''}`;
      return `<div class="card"><div class="row wrap" style="align-items:flex-start">${thumb(f.photo)}<div class="grow" style="min-width:200px"><div class="row wrap"><span class="pill sky">Found report ${f.ref}</span>${custodyStatus(f)}</div><div style="font-weight:800;margin-top:6px">${esc(f.desc)}</div><div class="small muted">${esc(f.place)} · ${fmtWhen(f.found_at)}</div><div class="stack acts" style="margin-top:10px">${next}</div></div></div></div>`;
    }
    const l = h.report;
    return `<div class="card"><div class="row wrap" style="align-items:flex-start"><div class="ic c">${icon(T(l.type).icon)}</div><div class="grow" style="min-width:200px"><div class="row wrap"><span class="pill hot">Saved search ${l.ref}</span>${statusPill(l.status)}</div><div style="font-weight:800;margin-top:6px">${esc(T(l.type).short)}${l.colours.length ? ' · ' + esc(l.colours.join(', ')) : ''}</div><div class="small muted">Owner ${esc(l.owner_initial)}. Lost reports stay with the owner; nothing is in custody for this code.</div></div></div></div>`;
  }).join('');
}

function pickupsTable(list) {
  return `<div class="tblwrap"><table><thead><tr><th>Item</th><th>Ref</th><th>Owner</th><th>Pickup slot</th><th>At office?</th><th></th></tr></thead><tbody>${list.map(c => {
    const f = c.item;
    return `<tr><td><div class="row">${thumb(f.photo)}<span>${esc(f.desc)}</span></div></td><td>${f.ref}<br><span class="small muted">code hidden</span></td><td>${esc(c.owner_initial)}</td><td>${c.slot ? `${dayLabel(c.slot.day)}<br><span class="small muted">${esc(c.slot.label)}</span>` : '<span class="pill grey">Not booked</span>'}</td><td>${f.custody === 'at_security' ? '<span class="pill ok">Yes</span>' : '<span class="pill sun">Expected</span>'}</td><td>${f.custody === 'at_security' ? `<button class="btn mint sm" data-act="release" data-arg="${c.id}">Release item</button>` : `<button class="btn sm" data-act="receive" data-arg="${f.ref}">Receive drop-off</button>`}</td></tr>`;
  }).join('')}</tbody></table></div>`;
}

async function vODash() {
  const [s, pick] = await Promise.all([get('/officer/stats'), get('/officer/pickups')]);
  UI.lookup = UI.lookup || { q: '', res: null };
  return `<div class="ohead"><div class="grow"><span class="muted" style="font-weight:700">Security Office · Building 9</span><h1>Hello, ${esc(S.me.label)}</h1></div><button class="btn mint" data-act="ogo" data-arg="olog">${icon('plus')}Log found item</button></div>
  <div class="card" style="border:2px solid #D9C8FB"><div class="sec-title" style="margin-bottom:8px">Look up a code</div>
    <form class="lookup" data-form="lookup"><input class="input" id="lk" value="${esc(UI.lookup.q)}" placeholder="FI-5814, FF-7313 or LF-2048" aria-label="Report or pickup code" autocomplete="off"><button class="btn">${icon('search')}Look up</button></form>
    <div class="hint" style="margin-top:6px">Any format works: “fi 5814”, “ff7313”, “LF-2048”.</div>
    <div class="stack" style="margin-top:12px">${lookupResult()}</div></div>
  <div class="stats"><div class="stat a"><b>${s.in_custody}</b><span>Items in custody</span></div><div class="stat b"><b>${s.pickups_today}</b><span>Pickups today</span></div><div class="stat c"><b>${s.awaiting_owner}</b><span>Awaiting owner</span></div><div class="stat d"><b>${s.returned_30d}</b><span>Returned (30 days)</span></div></div>
  <div class="stack"><h2>Upcoming pickups</h2>${pick.length ? pickupsTable(pick) : `<div class="card flat muted">No pickups yet. Verified owners book a time slot here.</div>`}</div>`;
}

async function vOCustody() {
  const list = await get('/officer/custody');
  return `<div class="ohead"><h1 class="grow">Items in custody</h1><button class="btn mint" data-act="ogo" data-arg="olog">${icon('plus')}Log found item</button></div>
  ${list.length ? `<div class="tblwrap"><table><thead><tr><th>Photo</th><th>Item</th><th>Ref</th><th>Found</th><th>Status</th><th>Shelf / box</th></tr></thead><tbody>${list.map(f => `<tr><td>${thumb(f.photo)}</td><td><b>${esc(T(f.type).short)}</b><br><span class="small muted">${esc(f.desc)}</span></td><td>${f.ref}</td><td>${esc(f.place)}<br><span class="small muted">${fmtWhen(f.found_at)}</span></td><td>${custodyStatus(f)}${f.custody === 'to_security' ? `<br><button class="btn sm" style="margin-top:6px" data-act="receive" data-arg="${f.ref}">Receive</button>` : ''}</td><td><input class="input" style="min-height:40px;min-width:130px" data-shelf="${f.ref}" value="${esc(f.shelf || '')}" placeholder="e.g. Shelf A · Box 3" aria-label="Shelf for ${f.ref}"></td></tr>`).join('')}</tbody></table></div>` : '<div class="card flat">No items in custody.</div>'}`;
}

async function vOPickups() {
  const list = await get('/officer/pickups');
  return `<div class="ohead"><h1 class="grow">Pickups</h1></div><p class="muted">Verified owners and their booked times. Release an item only with the owner's pickup code.</p>${list.length ? pickupsTable(list) : '<div class="card flat muted">No pickups waiting.</div>'}`;
}

async function vOHistory() {
  const list = await get('/officer/history');
  return `<div class="ohead"><h1 class="grow">History</h1></div>${list.map(c => { const f = c.item; return `<div class="card"><div class="row wrap" style="align-items:flex-start">${thumb(f.photo)}<div class="grow" style="min-width:220px"><div class="row wrap"><b>${esc(f.desc)}</b><span class="pill ok">Resolved</span></div><div class="small muted" style="margin-bottom:10px">${f.ref} · ${esc(c.code)} · Owner ${esc(c.owner_initial)} · ${esc(c.collected_at)}</div>${timeline(c.events)}</div></div></div>`; }).join('') || '<div class="card flat">No resolved cases yet.</div>'}`;
}

async function vORelease(p) {
  const c = await get('/cases/' + p.id); const f = c.item;
  if (c.status === 'resolved') return `<div class="card tint-m"><b>Already collected</b> ${fmtWhen(c.resolved_at)}.</div><button class="btn" data-act="ogo" data-arg="odash">Back to dashboard</button>`;
  if (f.custody !== 'at_security') return `<h1>Release item</h1><div class="card warn">This item has not been dropped at the Security Office yet.</div><button class="btn" data-act="receive" data-arg="${f.ref}">Receive drop-off (${f.ref})</button>`;
  return `<div class="ohead"><button class="back" data-act="ogo" data-arg="odash" aria-label="Back">${icon('arrow-left')}</button><h1 class="grow">Release item</h1></div>
  <div class="card stack" style="max-width:640px">
    <div class="row wrap" style="align-items:flex-start">${thumb(f.photo)}<div class="grow"><b>${esc(f.desc)}</b><div class="small muted">${f.ref} · ${esc(f.shelf || 'No shelf set')} · Owner ${esc(c.owner_initial)}</div></div></div>
    <div class="sec-title">Type the owner's pickup code</div>
    <form class="lookup" data-form="relcode" data-id="${c.id}"><input class="input" id="relcode" placeholder="FI-0000" aria-label="Pickup code" autocomplete="off"><button class="btn mint">${icon('package-check')}Check code and release</button></form>
    <div class="hint">The owner shows the code in their FoundIt app. They already proved ownership, so no ID or paperwork is needed.</div>
    <div class="small muted">${icon('eye-off')} You see only the owner's initial. Phone and email are never shown.</div>
  </div>`;
}

async function refreshLookup() {
  if (!UI.lookup || !UI.lookup.q) return;
  try { UI.lookup.res = await get('/officer/lookup?q=' + encodeURIComponent(UI.lookup.q)); }
  catch (e) { UI.lookup.res = { error: e.message }; }
}

register(
  { odash: vODash, ocustody: vOCustody, opickups: vOPickups, ohistory: vOHistory, orel: vORelease },
  {
    ogo: a => { if (a === 'olog') UI.ff = null; UI.stack = []; go(a, {}, { replace: true }); },
    receive: async ref => {
      const f = await run(() => post('/officer/receive/' + ref)); if (!f) return;
      toast(`Drop-off received: ${ref} · ${f.shelf}`, 'package-check'); await refreshLookup(); rerender();
    },
    release: id => go('orel', { id }),
  },
);

document.addEventListener('submit', async e => {
  const f = e.target, kind = f.dataset.form;
  if (kind === 'lookup') { e.preventDefault(); UI.lookup.q = $('#lk').value; await refreshLookup(); rerender(); }
  if (kind === 'relcode') {
    e.preventDefault();
    const r = await run(() => post('/officer/release/' + f.dataset.id, { code: $('#relcode').value }));
    if (!r) return;
    toast(`Released ${r.item.ref}. Owner and finder were notified.`, 'party-popper');
    window.confetti && confetti({ particleCount: 90, spread: 70, origin: { y: .3 } });
    await refreshLookup(); UI.stack = []; go('odash', {}, { replace: true });
  }
});
document.addEventListener('change', async e => {
  const t = e.target;
  if (t.dataset && t.dataset.shelf) { const r = await run(() => post('/officer/shelf/' + t.dataset.shelf, { shelf: t.value })); if (r) toast(`Shelf saved for ${r.ref}`, 'archive'); }
});
