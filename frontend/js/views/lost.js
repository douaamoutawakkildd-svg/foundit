// Owner: "What did you lose?" filters -> results -> "Let AI help" -> "Notify me when it's found".
import { get, post, put } from '../api.js';
import {
  $, CAT, DAY, HOUR, MIN, S, T, UI, at, dayLabel, esc, fhead, fmtWhen, go, hexOf, icon, itemCard, now, privacy,
  register, rerender, run, sheet, sod, statusPill, timeline, toLocalInput, toast, tracker,
} from '../ui.js';

const WHEN = [['now', 'Just now'], ['today', 'Earlier today'], ['morning', 'This morning'], ['afternoon', 'This afternoon'],
  ['yesterday', 'Yesterday'], ['days', 'In the last few days'], ['unsure', 'Not sure'], ['range', 'Between … and …']];

function whenWindow(key) {
  const n = now(), d0 = sod(n);
  switch (key) {
    case 'now': return [n - 45 * MIN, n];
    case 'today': return [d0, n];
    case 'morning': return [at(d0, 6), at(d0, 12)];
    case 'afternoon': return [at(d0, 12), at(d0, 18)];
    case 'yesterday': return [sod(d0 - DAY / 2), d0];
    case 'days': return [n - 3 * DAY, n];
    case 'unsure': return [n - 7 * DAY, n];
  }
  return null;
}
function whenText(w) {
  if (!w) return '';
  if (w.key === 'range') return `Between ${fmtWhen(w.from)} and ${fmtWhen(w.to)}`;
  if (w.key === 'unsure') return 'Not sure (last 7 days)';
  return (WHEN.find(x => x[0] === w.key) || [0, 'Custom time'])[1];
}
const whereText = q => q.cats.length ? q.cats.map(c => CAT(c).name).join(', ') + (q.blds.length ? ` (${q.blds.join(', ')})` : '') : '';

export function newQuery() { return { type: null, colours: [], cats: [], blds: [], when: null, text: '', editRef: null }; }
function body(q) {
  return { type: q.type, colours: q.colours, cats: q.cats, blds: q.blds, text: q.text || '',
    when_from: q.when ? q.when.from : null, when_to: q.when ? q.when.to : null };
}
async function refresh() {
  const q = UI.q;
  const r = await run(() => post('/search', body(q)));
  UI.qres = r ? r.results : []; UI.qai = null;
}

/* ---------- result card (also used on the saved-search page) ---------- */
export function resultCard(r, { ai = false, lostRef = '' } = {}) {
  const ic = { ok: 'check', near: 'equal-approximately', no: 'minus' };
  return `<article class="rcard">
    <div class="photo-frame"><img src="${esc(r.photo)}" alt="Finder's photo of the ${esc(r.type_name)}" loading="lazy"><span class="pill tag" style="background:rgba(255,255,255,.92)">${icon('camera')}Finder's photo</span></div>
    <div class="body">
      <div class="row between" style="align-items:flex-start"><div><div style="font-weight:800;font-size:17px">${esc(r.desc)}</div><div class="small muted">${icon('map-pin', 'sm')} ${esc(r.area)} area</div></div><span class="small muted" style="font-weight:700;white-space:nowrap">${dayLabel(r.day)}</span></div>
      ${ai ? `<div class="row between"><span class="pill">${icon('sparkles')}AI guess</span><b style="color:var(--violet-d)">${r.score}% close</b></div><div class="aibar"><i style="width:${r.score}%"></i></div>${r.ai_reason ? `<div class="small muted">“${esc(r.ai_reason)}”</div>` : ''}` : ''}
      <div class="reasons">${r.reasons.map(x => `<div class="${x.level}">${icon(ic[x.level] || 'check')}<span>${esc(x.text)}</span></div>`).join('')}</div>
      <div class="btnrow"><button class="btn coral" data-act="claim" data-arg="${r.ref}|${ai ? 'ai' : lostRef ? 'alert' : 'filters'}|${lostRef}">${icon('hand')}This might be mine</button><button class="btn ghost" data-act="not-mine" data-arg="${r.ref}">Not mine</button></div>
    </div></article>`;
}

/* ---------- the filter page ---------- */
function check(done) { return `<span class="okc ${done ? '' : 'no'}">${icon('check')}</span>`; }

async function vSearch() {
  if (!UI.q) UI.q = newQuery();
  if (!UI.qres) await refresh();
  const q = UI.q, n = UI.qres.length;
  const r = UI.range || { from: q.when && q.when.key === 'range' ? q.when.from : now() - 5 * HOUR, to: q.when && q.when.key === 'range' ? q.when.to : now() };
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${fhead(q.editRef ? 'Edit saved search ' + q.editRef : 'Find my item')}
  ${tracker(0)}
  <div><h1>What did you lose?</h1><p class="muted">Tap to filter. Results update instantly. No typing needed.</p></div>
  <section class="fsec"><div class="fsec-h">${check(q.type)}Item</div>
    <div class="tiles">${S.meta.types.map(t => `<button class="tile ${q.type === t.id ? 'on' : ''}" data-act="q-type" data-arg="${t.id}" aria-pressed="${q.type === t.id}">${icon(t.icon)}${esc(t.short)}</button>`).join('')}</div></section>
  <section class="fsec"><div class="fsec-h">${check(q.colours.length)}Colour</div>
    <div class="swatches">${S.meta.colours.map(c => `<button class="sw ${q.colours.includes(c.name) ? 'on' : ''}" data-act="q-colour" data-arg="${c.name}" aria-pressed="${q.colours.includes(c.name)}"><i style="background:${c.hex}"></i>${c.name}</button>`).join('')}</div>
    <div class="hint">Pick more than one if you're not sure.</div></section>
  <section class="fsec"><div class="fsec-h">${check(q.cats.length)}Where were you?</div>
    <div class="cats">${S.meta.cats.map(c => `<button class="cat ${q.cats.includes(c.id) ? 'on' : ''}" data-act="q-cat" data-arg="${c.id}" aria-pressed="${q.cats.includes(c.id)}"><span class="ic v">${icon(c.icon)}</span>${esc(c.name)}</button>`).join('')}</div>
    ${q.cats.includes('class') ? `<div class="hint">Which buildings? (optional)</div><div class="chips">${S.meta.buildings.map(b => `<button class="chip ${q.blds.includes(b) ? 'on' : ''}" data-act="q-bld" data-arg="${b}">${b}</button>`).join('')}</div>` : ''}</section>
  <section class="fsec"><div class="fsec-h">${check(q.when)}When?</div>
    <div class="chips">${WHEN.map(x => `<button class="chip ${(q.when && q.when.key === x[0]) || (x[0] === 'range' && UI.rangeOpen) ? 'on' : ''}" data-act="q-when" data-arg="${x[0]}">${icon(x[0] === 'range' ? 'calendar-range' : x[0] === 'unsure' ? 'circle-help' : 'clock')}${x[1]}</button>`).join('')}</div>
    ${UI.rangeOpen ? `<div class="card flat" style="padding:12px"><div class="row wrap"><div class="field grow"><label for="rf">From</label><input class="input" type="datetime-local" id="rf" value="${toLocalInput(r.from)}"></div><div class="field grow"><label for="rt">To</label><input class="input" type="datetime-local" id="rt" value="${toLocalInput(r.to)}"></div></div><button class="btn sm block" style="margin-top:10px" data-act="q-range">Use this time range</button></div>` : ''}</section>
  <button class="fab ${n ? '' : 'zero'}" data-act="see-results"><b>${n}</b>${n ? `exact fit${n > 1 ? 's' : ''} · see results` : 'no exact fit · see options'}${icon('arrow-down')}</button>
  ${privacy('Finders never see who is searching.')}
  </div>`;
}

/* ---------- results ---------- */
async function vResults() {
  if (!UI.q) { UI.q = newQuery(); }
  if (!UI.qres) await refresh();
  const q = UI.q, res = UI.qres, ai = UI.qai;
  const picked = [q.type && T(q.type).short, ...q.colours, ...q.cats.map(c => CAT(c).name), ...q.blds, q.when && whenText(q.when)].filter(Boolean);
  const engineLabel = ai ? (ai.engine === 'gemini' ? 'Gemini AI' : 'Free rules mode') : '';
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${fhead('Results')}${tracker(0)}
  <div class="picked"><span class="small muted">You picked:</span>${picked.length ? picked.map(p => `<span class="pill grey">${esc(p)}</span>`).join('') : '<span class="small muted">nothing yet</span>'}<button class="link small" data-act="back">Change</button></div>
  ${res.length ? `<h2>${res.length} item${res.length > 1 ? 's' : ''} fit${res.length > 1 ? '' : 's'} your filters</h2><div class="stack">${res.map(r => resultCard(r)).join('')}</div>`
    : `<div class="row between"><h2>Nothing fits yet</h2><span class="pill ok">${icon('filter')}Rules only · no AI</span></div>
       <div class="card flat"><div class="row" style="align-items:flex-start">${icon('search-x')}<div><b>No found item fits all your filters</b><div class="small muted">Try fewer filters, or let AI look for close matches.</div></div></div></div>`}
  ${ai ? `<div class="row between"><h2>Close matches</h2><span class="engine muted">${icon('sparkles')} ${engineLabel}</span></div>
     ${ai.results.length ? `<div class="stack">${ai.results.map(r => resultCard(r, { ai: true })).join('')}</div>` : `<div class="card flat small muted">AI found nothing close either. Save your search below and we'll tell you when it turns up.</div>`}`
    : `<div class="card tint-v flat"><div class="row" style="align-items:flex-start">${icon('sparkles')}<div class="grow"><b>${res.length ? 'Not here?' : 'Still can\'t find it?'}</b><div class="small muted">AI can look for items that are <i>close</i>: a similar colour, a nearby building, a day earlier or later.</div></div></div>
       <button class="btn block" style="margin-top:12px" data-act="ai-help" ${UI.aiBusy ? 'disabled' : ''}>${UI.aiBusy ? 'Looking…' : icon('sparkles') + 'Let AI help'}</button></div>`}
  <button class="lrow" data-act="notify-me" style="justify-content:center"><div class="ic s">${icon('bell-plus')}</div><div class="grow"><div class="t">${q.editRef ? 'Save changes to ' + q.editRef : 'Not here yet? Notify me when it\'s found'}</div><div class="s">We compare every new found item with your filters</div></div>${icon('chevron-right')}</button>
  ${privacy('Finders never see who is searching.')}
  </div>`;
}

function notifySheet() {
  const q = UI.q;
  const miss = !q.type ? 'Choose the item first.' : !q.when ? 'Tell us when you last had it.' : '';
  if (miss) { toast(miss, 'info'); go('search'); return; }
  sheet(`<h2>${q.editRef ? 'Save changes' : 'Notify me when it\'s found'}</h2>
  <p class="muted small">We'll check every new found item against your search and send you an in-app notification.</p>
  <div class="card flat small"><b>${esc(T(q.type).short)}</b>${q.colours.length ? ' · ' + esc(q.colours.join(', ')) : ''}<br>${esc(whereText(q) || 'Any place')}<br>${esc(whenText(q.when))}</div>
  <div class="field"><label for="q-text">Short public description (optional)</label><input class="input" id="q-text" maxlength="140" value="${esc(q.text)}" placeholder="e.g. black SanDisk USB drive"><div class="hint">Keep it general. Never write your name or private details.</div></div>
  <button class="btn block" data-act="notify-save">${icon('bell-plus')}${q.editRef ? 'Save changes' : 'Notify me'}</button>
  <button class="btn ghost block" data-act="sheet-close">Cancel</button>`);
}

/* ---------- a saved search (lost report) ---------- */
async function vLost(p) {
  const d = await get('/lost/' + encodeURIComponent(p.ref));
  const l = d.report, c = d.case;
  const qlike = { cats: l.cats, blds: l.blds };
  let main = '';
  if (c) main = `<div class="card"><div class="sec-title" style="margin-bottom:10px">Case timeline</div>${timeline(c.events)}</div>
      <button class="btn block" data-act="go-case" data-arg="${c.id}">${c.status === 'resolved' ? 'See the resolved case' : c.path === 'chat' ? 'Pickup code and private chat' : 'Pickup code and time'}</button>`;
  else if (l.status === 'active' && d.matches.length) main = `<h2>${d.matches.length} new match${d.matches.length > 1 ? 'es' : ''}</h2><div class="stack">${d.matches.map(r => resultCard(r, { lostRef: l.ref })).join('')}</div>`;
  else if (l.status === 'active') main = `<div class="card tint-s flat"><div class="row">${icon('radar')}<div><b>No match yet</b><div class="small muted">We compare every new found item with this search and notify you.</div></div></div></div>`;
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('Saved search ' + l.ref)}
  <div class="row between"><h2>${esc(T(l.type).short)}${l.colours.length ? ' · ' + esc(l.colours.join(', ')) : ''}</h2>${statusPill(l.status)}</div>
  <div class="card">
    ${l.desc ? `<div class="kv"><div class="okc">${icon('text')}</div><div><div class="k">Description</div>${esc(l.desc)}</div></div>` : ''}
    <div class="kv"><div class="okc">${icon('map-pin')}</div><div><div class="k">Where</div>${esc(whereText(qlike) || 'Any place')}</div></div>
    <div class="kv"><div class="okc">${icon('clock')}</div><div><div class="k">When</div>${esc(whenText({ key: l.when_key, from: l.when_from, to: l.when_to }))}</div></div>
  </div>
  ${main}
  ${l.status === 'active' ? `<button class="btn ghost block" data-act="edit-lost" data-arg="${l.ref}">${icon('pencil')}Edit search</button><button class="btn ghost block" data-act="close-lost" data-arg="${l.ref}">${icon('archive')}Close (I found it)</button>` : ''}
  ${privacy()}</div>`;
}

/* ---------- actions ---------- */
async function changed() { await refresh(); rerender(); }

register(
  { search: vSearch, results: vResults, lost: vLost },
  {
    'lost-start': () => { UI.q = newQuery(); UI.qres = null; UI.qai = null; UI.rangeOpen = false; go('search'); },
    'q-type': t => { UI.q.type = UI.q.type === t ? null : t; changed(); },
    'q-colour': c => { const a = UI.q.colours; UI.q.colours = a.includes(c) ? a.filter(x => x !== c) : a.concat(c); changed(); },
    'q-cat': c => {
      const q = UI.q;
      if (c === 'unknown') q.cats = q.cats.includes('unknown') ? [] : ['unknown'];
      else { q.cats = q.cats.filter(x => x !== 'unknown'); q.cats = q.cats.includes(c) ? q.cats.filter(x => x !== c) : q.cats.concat(c); }
      if (!q.cats.includes('class')) q.blds = [];
      changed();
    },
    'q-bld': b => { const a = UI.q.blds; UI.q.blds = a.includes(b) ? a.filter(x => x !== b) : a.concat(b); changed(); },
    'q-when': k => {
      if (k === 'range') { UI.rangeOpen = !UI.rangeOpen; rerender(); return; }
      UI.rangeOpen = false;
      if (UI.q.when && UI.q.when.key === k) UI.q.when = null;
      else { const w = whenWindow(k); UI.q.when = { key: k, from: w[0], to: w[1] }; }
      changed();
    },
    'q-range': () => {
      const f = Date.parse($('#rf').value), t = Date.parse($('#rt').value);
      if (!f || !t || t <= f) { toast('Choose a start time before the end time.', 'info'); return; }
      UI.q.when = { key: 'range', from: f, to: t }; UI.rangeOpen = false; changed();
    },
    'see-results': () => go('results'),
    'ai-help': async () => {
      UI.aiBusy = true; rerender();
      const r = await run(() => post('/search/ai', body(UI.q)));
      UI.aiBusy = false; if (r) UI.qai = r; rerender();
    },
    'notify-me': notifySheet,
    'notify-save': async () => {
      const q = UI.q; q.text = $('#q-text').value.trim();
      const payload = { ...body(q), type: q.type, when_key: q.when.key };
      const l = await run(() => q.editRef ? put('/lost/' + q.editRef, payload) : post('/lost', payload));
      if (!l) return;
      toast(q.editRef ? 'Search updated' : `Saved as ${l.ref}. We'll notify you.`, 'bell-plus');
      UI.q = null; UI.qres = null; UI.stack = [{ v: 'home', p: {} }];
      go('lost', { ref: l.ref }, { replace: true });
    },
    claim: async a => {
      const [ref, source, lostRef] = a.split('|');
      const c = await run(() => post('/claims', { found_ref: ref, source, lost_ref: lostRef || null }));
      if (!c) return;
      if (c.case_id) go('case', { id: c.case_id }); else if (c.status === 'locked') go('locked'); else go('prove', { id: c.id });
    },
    'not-mine': async ref => {
      if (!(await run(() => post('/not-mine', { found_ref: ref })))) return;
      toast('Okay. We will not show this item again.', 'eye-off');
      if (UI.qres) UI.qres = UI.qres.filter(r => r.ref !== ref);
      if (UI.qai) UI.qai.results = UI.qai.results.filter(r => r.ref !== ref);
      rerender();
    },
    'edit-lost': async ref => {
      const d = await run(() => get('/lost/' + ref)); if (!d) return; const l = d.report;
      UI.q = { type: l.type, colours: l.colours, cats: l.cats, blds: l.blds, text: l.desc,
        when: { key: l.when_key || 'range', from: l.when_from, to: l.when_to }, editRef: l.ref };
      UI.qres = null; UI.qai = null; go('search');
    },
    'close-lost': ref => sheet(`<h2>Close this search?</h2><p class="muted">Matching stops for this report. You can always search again.</p><button class="btn block" data-act="close-yes" data-arg="${ref}">${icon('circle-check')}Yes, close it</button><button class="btn ghost block" data-act="sheet-close">Cancel</button>`),
    'close-yes': async ref => { if (await run(() => post(`/lost/${ref}/close`))) { UI.sheet = null; toast('Search closed', 'archive'); go('reports', {}, { replace: true }); } },
    'go-case': id => go('case', { id }),
  },
);
export { whenText, itemCard };
