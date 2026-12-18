// Owner: "Prove it's yours" — two quick questions (where + when), 2 attempts (FR-24 to FR-29).
import { get, post } from '../api.js';
import {
  $, DAY, S, UI, at, dayLabel, esc, fhead, go, icon, now, privacy, register, rerender, run, sheet, sod, toast, tracker,
} from '../ui.js';

const PARTS = [['morning', 'Morning', 6, 12, 'sunrise'], ['afternoon', 'Afternoon', 12, 18, 'sun'], ['evening', 'Evening', 18, 24, 'sunset'], ['night', 'Night', 0, 6, 'moon']];

function days() {
  const out = []; let d = sod(now());
  for (let i = 0; i < 7; i++) { out.push(d); d = sod(d - DAY / 2); }
  return out;
}

function placeSelect(value) {
  const groups = S.meta.cats.filter(c => c.id !== 'unknown').map(c => {
    const ps = S.meta.places.filter(p => p.cat === c.id);
    return ps.length ? `<optgroup label="${esc(c.name)}">${ps.map(p => `<option ${value === p.name ? 'selected' : ''}>${esc(p.name)}</option>`).join('')}</optgroup>` : '';
  }).join('');
  return `<select class="input" id="ans-place" data-ans="place"><option value="">Choose the exact place</option>${groups}</select>`;
}

async function vProve(p) {
  const c = await get('/claims/' + p.id);
  if (c.case_id) { setTimeout(() => go('case', { id: c.case_id }, { replace: true })); return ''; }
  if (c.status === 'locked') return vLocked();
  if (c.status !== 'pending') return `<div class="page">${fhead('')}<div class="card warn">This item is no longer available.</div><button class="btn block" data-act="home">Back to home</button></div>`;
  if (!UI.ans || UI.ans.claim !== c.id) UI.ans = { claim: c.id, place: '', day: null, part: null };
  const a = UI.ans, item = c.item;
  const failed = c.attempts.filter(x => !x.passed).length;
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${fhead('Prove it\'s yours', `<button class="link" data-act="why">Why?</button>`)}${tracker(1)}
  <div><h1>Prove it's yours</h1><p class="muted">Two quick questions only the real owner can answer. The exact place and time were never shown to anyone.</p></div>
  <div class="card flat"><div class="item"><div class="thumb">${item.photo ? `<img src="${esc(item.photo)}" alt="">` : ''}</div><div class="grow"><div style="font-weight:800">${esc(item.desc)}</div><div class="small muted">${esc(item.area)} area · ${dayLabel(item.day)}</div></div></div></div>
  <div class="row between"><span class="pill ${c.attempts_left === 1 ? 'hot' : ''}">Attempt ${c.max_attempts - c.attempts_left + 1} of ${c.max_attempts}</span><span class="small muted">${esc(item.ref)}</span></div>
  ${failed ? `<div class="card attempt-bad flat small">${icon('circle-x')} That doesn't match. You have ${c.attempts_left} attempt left. Think again about where you left it and when you last had it.</div>` : ''}
  <div class="card stack">
    <div class="row"><span class="qnum">1</span><b>Where exactly did you leave it?</b></div>
    ${placeSelect(a.place)}
  </div>
  <div class="card stack">
    <div class="row"><span class="qnum">2</span><b>When did you last have it?</b></div>
    <div class="chips">${days().map((d, i) => `<button class="chip ${a.day === d ? 'on' : ''}" data-act="ans-day" data-arg="${d}">${i < 2 ? dayLabel(d) : new Date(d).toLocaleDateString('en-US', { weekday: 'long' })}</button>`).join('')}</div>
    <div class="chips">${PARTS.map(x => `<button class="chip ${a.part === x[0] ? 'on' : ''}" data-act="ans-part" data-arg="${x[0]}">${icon(x[4])}${x[1]}</button>`).join('')}</div>
  </div>
  <button class="btn coral block" data-act="ans-submit" ${UI.checking ? 'disabled' : ''}>${icon('shield-check')}${UI.checking ? 'Checking…' : 'Check my answers'}</button>
  <div class="card warn flat small">For safety, you have 2 attempts. A wrong answer never shows the right one.</div>
  <button class="link" data-act="go" data-arg="cant" data-p="${c.id}">I can't remember</button>
  ${privacy('The finder cannot see your answers.')}
  </div>`;
}

function vCant(p) {
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('', `<button class="link" data-act="why">Help</button>`)}
  <div class="success"><div class="check" style="background:var(--sun-l)"><div style="background:var(--sun-d)">${icon('info')}</div></div><h1>Accurate information is important</h1>
  <p class="muted">Please give accurate information so we can make sure this is your item. A wrong answer uses one of your 2 attempts.</p></div>
  <div class="card tint-s flat small">Can't remember? Visit the Security Office in Building 9 with your student ID. They can check the item with you in person.</div>
  <button class="btn block" data-act="go" data-arg="prove" data-p="${p.id}">Back to the questions</button>
  <button class="btn ghost block" data-act="home">Exit</button></div>`;
}

function vLocked() {
  return `<div class="page ${UI.anim ? 'anim' : ''}"><div class="success" style="padding-top:30px"><div class="check bad"><div>${icon('lock')}</div></div><span class="pill grey">Check locked</span><h1>We couldn't confirm this item is yours</h1>
  <p class="muted">For your safety, please visit the Security Office in Building 9 with your student ID.</p></div>
  <div class="card flat small muted">The right answers are never revealed. The Security Office can check the item with you in person.</div>
  <button class="btn block" data-act="home">Return to home</button>${privacy()}</div>`;
}

register(
  { prove: vProve, cant: vCant, locked: vLocked },
  {
    why: () => sheet(`<h2>Why do we ask this?</h2><p>Anyone can say "that's mine" after seeing a photo. Search results only show the <b>area</b> and the <b>day</b>, so only the real owner knows the exact place and the time.</p><p class="muted small">We chose two quick questions instead of a long test because many items, like phones, have nothing special to describe. You have 2 attempts, and we never reveal the right answer.</p><button class="btn block" data-act="sheet-close">Got it</button>`),
    'ans-day': d => { UI.ans.day = +d; rerender(); },
    'ans-part': x => { UI.ans.part = x; rerender(); },
    'ans-submit': async () => {
      const a = UI.ans;
      a.place = $('#ans-place').value;
      if (!a.place) { toast('Choose the exact place.', 'info'); return; }
      if (a.day == null || !a.part) { toast('Choose a day and a part of the day.', 'info'); return; }
      const part = PARTS.find(x => x[0] === a.part);
      const from = at(a.day, part[2]), to = at(a.day, part[3] === 24 ? 23 : part[3], part[3] === 24 ? 59 : 0);
      UI.checking = true; rerender();
      const r = await run(() => post(`/claims/${a.claim}/answer`, { place: a.place, when_from: from, when_to: to }));
      UI.checking = false;
      if (!r) { rerender(); return; }
      if (r.passed) { UI.ans = null; toast('Ownership verified', 'shield-check'); go('case', { id: r.case_id, fresh: 1 }, { replace: true }); }
      else if (r.locked) { UI.ans = null; go('locked', {}, { replace: true }); }
      else { a.place = ''; a.day = null; a.part = null; rerender(); window.scrollTo(0, 0); }
    },
  },
);

document.addEventListener('change', e => { if (e.target.dataset && e.target.dataset.ans && UI.ans) UI.ans.place = e.target.value; });
