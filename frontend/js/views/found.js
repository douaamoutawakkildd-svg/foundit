// Finder: one photo -> AI fills in the details -> submit. Also used by the Security Office to log items.
import { api, get, post } from '../api.js';
import {
  $, S, UI, dayLabel, esc, fhead, fmtWhen, go, icon, itemCard, now, privacy, register, rerender, run, sheet,
  statusPill, timeline, toLocalInput, toast,
} from '../ui.js';

const SAMPLES = [['usb.jpg', 'USB drive'], ['phone.jpg', 'Pink phone'], ['earbuds.jpg', 'Earbuds'], ['key.jpg', 'Room key']];

function newFF(officer) {
  return { photo: null, ai: null, analyzing: false, type: '', colour: '', desc: '', place: officer ? 'Building 9 · Security Office' : '',
    foundAt: toLocalInput(now()), custody: '', touched: {} };
}

function vFound() {
  const officer = S.me.role === 'officer';
  if (!UI.ff) UI.ff = newFF(officer);
  const x = UI.ff, ai = x.ai;
  const aiOn = S.meta.ai === 'gemini';
  const photo = x.photo
    ? `<div class="photo-frame"><img src="${esc(x.photo.url)}" alt="Your photo of the found item">${x.analyzing ? '<div class="scan"></div>' : ''}${ai && !x.analyzing ? `<span class="pill tag" style="background:rgba(255,255,255,.92)">${icon('sparkles')}${ai.engine === 'gemini' ? 'AI · computer vision' : 'Colour from photo'}</span>` : ''}</div>
       <div class="row between small muted"><span>${x.photo.kb ? `Stored at ${x.photo.kb} KB` : ''}</span><button class="btn ghost sm" data-act="ff-retake">${icon('camera')}Retake</button></div>
       ${x.analyzing ? `<div class="row small" style="color:var(--violet-d);font-weight:700">${icon('scan-search')}${aiOn ? 'FoundIt AI is looking at your photo…' : 'Reading the colour of your photo…'}</div>` : ''}
       ${ai && ai.has_label ? `<div class="card warn flat small">${icon('triangle-alert')} We can see a label or text in this photo. Please retake it so only the general look shows. Labels could help someone make a false claim.</div>` : ''}`
    : `<label class="photo-drop" for="ffile">${icon('image-plus')}<b>Take or add a photo</b><span class="small muted">Any size, portrait or landscape. Show the general look, not labels or names.</span><input type="file" id="ffile" accept="image/*" capture="environment" data-photo="ff"></label>
       <div class="small muted">No item with you? Try a sample photo:</div>
       <div class="samples">${SAMPLES.map(s => `<button class="sample" data-act="ff-sample" data-arg="${s[0]}"><img src="/static/img/samples/${s[0]}" alt=""><span>${s[1]}</span></button>`).join('')}</div>`;
  const aiPill = (field) => ai && !x.analyzing && !x.touched[field] && ai[field]
    ? `<span class="pill ok" style="margin-left:6px">${icon('sparkles')}${ai.engine === 'gemini' ? (field === 'type' ? 'AI ' + ai.conf + '%' : 'From photo') : 'From photo'}</span>` : '';
  const typeHint = ai && !x.analyzing && !ai.type && !x.type ? `<span class="pill sun" style="margin-left:6px">${aiOn ? 'AI not sure · please pick' : 'Please pick'}</span>` : '';
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${officer ? '' : fhead('Report a found item', `<button class="link" data-act="why-found">Help</button>`)}
  <div><h1>${officer ? 'Log a found item' : 'Report a found item'}</h1><p class="muted">${officer ? 'Items logged here are already in Security Office custody.' : 'A photo and a few facts are enough. Don\'t include private markings.'}</p></div>
  <div class="field"><span class="lbl">Photo (required)</span>${photo}</div>
  <div class="field"><label for="ff-type">Item type ${aiPill('type')}${typeHint}</label><select class="input" id="ff-type" data-ff="type"><option value="">Choose a type</option>${S.meta.types.map(t => `<option value="${t.id}" ${x.type === t.id ? 'selected' : ''}>${esc(t.name)}</option>`).join('')}</select></div>
  <div class="field"><span class="lbl">Colour ${aiPill('colour')}</span><div class="swatches">${S.meta.colours.map(c => `<button class="sw ${x.colour === c.name ? 'on' : ''}" data-act="ff-colour" data-arg="${c.name}" aria-pressed="${x.colour === c.name}"><i style="background:${c.hex}"></i>${c.name}</button>`).join('')}</div><div class="hint">Wrong? Tap the right colour. You stay in control.</div></div>
  <div class="field"><label for="ff-desc">Short description</label><input class="input" id="ff-desc" data-ff="desc" maxlength="120" value="${esc(x.desc)}" placeholder="e.g. Black and red SanDisk USB drive"></div>
  <div class="row wrap" style="align-items:flex-start">
    <div class="field grow" style="min-width:200px"><label for="ff-place">Found at</label><select class="input" id="ff-place" data-ff="place"><option value="">Choose the place</option>${S.meta.places.map(p => `<option ${x.place === p.name ? 'selected' : ''}>${esc(p.name)}</option>`).join('')}</select></div>
    <div class="field grow" style="min-width:200px"><label for="ff-time">Date and time</label><input class="input" type="datetime-local" id="ff-time" data-ff="foundAt" value="${x.foundAt}" max="${toLocalInput(now())}"><div class="hint">Set to now. Change it if needed.</div></div>
  </div>
  ${officer ? '' : `<div class="field"><span class="lbl">What will you do with the item?</span>
    ${[['security', 'building-2', "I'll drop it at the Security Office (Building 9)"], ['keep', 'hand-heart', "I'll keep it safe until the owner is verified"]].map(o => `<button class="cat ${x.custody === o[0] ? 'on' : ''}" style="width:100%" data-act="ff-custody" data-arg="${o[0]}"><span class="ic v">${icon(o[1])}</span>${o[2]}</button>`).join('')}</div>`}
  <div class="card tint-m flat small">${icon('shield-check')} Keep the item secure. At handover, the owner shows a pickup code. Your name and contacts are never shared.</div>
  <button class="btn mint block" data-act="ff-submit" ${UI.ffBusy ? 'disabled' : ''}>${icon('send')}${officer ? 'Log item in custody' : 'Submit found-item report'}</button>
  ${privacy('Your name and contact details remain hidden.')}
  </div>`;
}

async function uploadPhoto(blob, name) {
  const x = UI.ff;
  x.analyzing = true; x.ai = null; x.photo = { url: URL.createObjectURL(blob) }; rerender();
  const form = new FormData(); form.append('file', blob, name || 'photo.jpg'); form.append('analyze', 'true');
  const r = await run(() => api('/photos', { method: 'POST', form }));
  if (UI.ff !== x) return;
  x.analyzing = false;
  if (!r) { x.photo = null; rerender(); return; }
  x.photo = { id: r.id, url: r.url, kb: r.kb }; x.ai = r.ai;
  if (r.ai.type && !x.touched.type) x.type = r.ai.type;
  if (r.ai.colour && !x.touched.colour) x.colour = r.ai.colour;
  if (r.ai.desc && !x.touched.desc && (r.ai.engine === 'gemini' || !x.desc)) x.desc = r.ai.engine === 'gemini' ? r.ai.desc : (x.type ? `${r.ai.colour} ${S.meta.types.find(t => t.id === x.type).short.toLowerCase()}` : r.ai.desc);
  rerender();
}

/* ---------- after submitting ---------- */
async function vFThanks(p) {
  const d = await get('/found/' + p.ref); const f = d.item;
  const sec = f.custody !== 'finder_keeps';
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  <div class="success"><div class="check"><div>${icon('check')}</div></div><span class="pill ok">Report #${f.ref} · Secure</span><h1>Thanks for reporting it</h1><p class="muted">We're comparing your report with lost items from ${esc(f.place)}.</p></div>
  ${d.owner_looking ? `<div class="card tint-v flat"><div class="row">${icon('sparkles')}<div><b>Someone is already looking for an item like this.</b><div class="small muted">We told them. You don't need to do anything yet.</div></div></div></div>` : ''}
  ${itemCard(f, `${esc(f.place)} · ${fmtWhen(f.found_at)}`)}
  <div class="card dark"><div class="sec-title">While we check</div><h3 style="margin:6px 0">${sec ? 'Drop it at the Security Office in Building 9' : `Keep it safe with you`}</h3><div class="small muted">${sec ? `Show reference <b style="color:#fff">${f.ref}</b> at the desk. ` : ''}Don't plug it in or share photos of labels. If matched, the owner proves where and when they lost it first.</div></div>
  <div class="card tint-s flat small">${icon('bell')} A match may take some time. We'll notify you in the app.</div>
  <button class="btn block" data-act="go" data-arg="honesty">Done</button>
  ${privacy('Your name and contact details remain hidden.')}</div>`;
}

function vHonesty() {
  return `<div class="page ${UI.anim ? 'anim' : ''}"><div class="success" style="padding-top:40px"><div class="check"><div>${icon('heart-handshake')}</div></div><h1>Thank you for your honesty</h1><p class="muted">You will get a notification when we find the owner, and when they get it back.</p></div>
  <button class="btn block" data-act="home">Back to welcome page</button>${privacy()}</div>`;
}

async function vFCase(p) {
  const d = await get('/found/' + p.ref); const f = d.item, c = d.case;
  let body;
  if (c && c.status === 'resolved') body = `<div class="success"><div class="check"><div>${icon('party-popper')}</div></div><span class="pill ok">Case resolved</span><h2>The owner got their item back</h2><p class="muted">Thank you for helping! You just made someone's day.</p></div><div class="card">${timeline(c.events)}</div>`;
  else if (c && c.path === 'chat') body = `<div class="card tint-m flat"><div class="row">${icon('circle-check')}<div><b>The owner proved it's theirs</b><div class="small muted">Plan the handover in the private chat. At handover, ask for their pickup code.</div></div></div></div>
    <button class="btn block" data-act="go" data-arg="chat" data-p="${c.id}">${icon('message-circle')}Open private chat</button>
    <button class="btn mint block" data-act="confirm-handover" data-arg="${c.id}">${icon('package-check')}Confirm handover with code</button>
    <button class="btn ghost block" data-act="to-security" data-arg="${f.ref}">${icon('building-2')}Drop it at the Security Office instead</button>`;
  else if (c) body = `<div class="card dark"><div class="sec-title">Owner found</div><h3 style="margin:6px 0">${f.custody === 'at_security' ? 'The item is safe at the Security Office' : 'Please drop it at the Security Office in Building 9'}</h3><div class="small muted">${f.custody === 'at_security' ? 'The owner will collect it with their pickup code.' : `Show reference <b style="color:#fff">${f.ref}</b> at the desk.`}</div></div>`;
  else if (d.owner_looking) body = `<div class="card tint-v flat"><div class="row">${icon('search-check')}<div><b>Possible owner found</b><div class="small muted">Someone is looking for an item like this. We're checking with them. You don't need to do anything yet.</div></div></div></div>`;
  else body = `<div class="card tint-s flat"><div class="row">${icon('scan-search')}<div><b>Waiting for the owner</b><div class="small muted">Owners who search with matching filters will see it. We'll notify you.</div></div></div></div>`;
  const keep = f.custody === 'finder_keeps' && !c && f.status === 'open' ? `<button class="btn ghost block" data-act="to-security" data-arg="${f.ref}">${icon('building-2')}I'll drop it at the Security Office</button>` : '';
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('Found report ' + f.ref)}
  <div class="photo-frame"><img src="${esc(f.photo)}" alt="Your photo"></div>
  <div class="row between"><div><b>${esc(f.desc)}</b><div class="small muted">${esc(f.place)} · ${fmtWhen(f.found_at)}</div></div>${statusPill(f.status)}</div>
  <div class="small muted">${f.custody === 'finder_keeps' ? 'You keep the item.' : f.custody === 'to_security' ? 'You will drop it at the Security Office.' : 'In Security Office custody.'}</div>
  ${body}${keep}${privacy('The owner sees you only as “Anonymous finder”.')}</div>`;
}

register(
  { found: vFound, olog: vFound, fthanks: vFThanks, honesty: vHonesty, fcase: vFCase },
  {
    'found-start': () => { UI.ff = null; go('found'); },
    'why-found': () => sheet(`<h2>Reporting a found item</h2><p>Take a clear photo of the general look. Avoid labels, names and screens. ${S.meta.ai === 'gemini' ? "FoundIt's AI fills in the item type, colour and description for you." : 'FoundIt reads the colour from your photo.'}</p><p class="muted small">You can correct anything. Owners only see the area and the day, never the exact place, the time or who you are.</p><button class="btn block" data-act="sheet-close">Got it</button>`),
    'ff-sample': async name => { const r = await fetch('/static/img/samples/' + name); uploadPhoto(await r.blob(), name); },
    'ff-retake': () => { Object.assign(UI.ff, { photo: null, ai: null }); rerender(); },
    'ff-colour': c => { UI.ff.colour = c; UI.ff.touched.colour = true; rerender(); },
    'ff-custody': v => { UI.ff.custody = v; rerender(); },
    'ff-submit': async () => {
      const x = UI.ff, officer = S.me.role === 'officer';
      const miss = !x.photo || !x.photo.id ? 'Add a photo first.' : x.analyzing ? 'Wait a second, the photo is still being read.'
        : x.ai && x.ai.has_label ? 'Please retake the photo without the label or text.' : !x.type ? 'Choose the item type.'
          : !x.colour ? 'Choose the colour.' : x.desc.trim().length < 2 ? 'Add a short description.' : !x.place ? 'Choose where you found it.'
            : !officer && !x.custody ? 'Choose what you will do with the item.' : '';
      if (miss) { toast(miss, 'info'); return; }
      UI.ffBusy = true; rerender();
      const f = await run(() => post('/found', {
        photo_id: x.photo.id, type: x.type, colour: x.colour, desc: x.desc.trim(), place: x.place,
        found_at: Math.min(Date.parse(x.foundAt) || now(), now()), custody: x.custody || 'security',
        ai_engine: x.ai ? x.ai.engine : '', ai_type: x.ai ? x.ai.type : '', ai_colour: x.ai ? x.ai.colour : '',
      }));
      UI.ffBusy = false;
      if (!f) { rerender(); return; }
      UI.ff = null;
      if (officer) { toast(`Logged ${f.ref} in custody (${f.shelf})`, 'package-check'); go('ocustody', {}, { replace: true }); }
      else { UI.stack = [{ v: 'home', p: {} }]; go('fthanks', { ref: f.ref }, { replace: true }); }
    },
    'to-security': async ref => { if (await run(() => post(`/found/${ref}/to-security`))) { toast(`Thanks! Show ${ref} at the Security Office desk.`, 'building-2'); rerender(); } },
  },
);

document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset && t.dataset.photo === 'ff' && t.files && t.files[0]) uploadPhoto(t.files[0], t.files[0].name);
});
document.addEventListener('input', e => {
  const t = e.target;
  if (t.dataset && t.dataset.ff && UI.ff) {
    UI.ff[t.dataset.ff] = t.value; UI.ff.touched[t.dataset.ff] = true;
    if (t.dataset.ff === 'type') rerender();   // hide the "please pick" hint
  }
});
